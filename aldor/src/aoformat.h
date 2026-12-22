/*****************************************************************************
 *
 * aoformat.h: AO section transport and archive format declarations.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Aldor version 29 section transport. Copyright (C) 2026 Stephen M. Watt.
// See legal/LICENSE. All integer fields are unsigned little endian.
#ifndef ALDOR_AOFORMAT_H
#define ALDOR_AOFORMAT_H
#include <algorithm>
#include <array>
#include <climits>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <zlib.h>
namespace ao29 {
constexpr std::uint64_t maximumSectionSize = 256ull * 1024 * 1024;
constexpr unsigned      maximumMinor = 8;
constexpr unsigned      sectionLimit = 16, entrySize = 32,
                        headerSize = 16 + sectionLimit * entrySize;
struct Section {
        unsigned      name = 0, codec = 0;
        std::uint64_t offset = 0, storedSize = 0, rawSize = 0;
        std::uint32_t checksum = 0;
};
// Minor 1 adds the DataType kind and the per-syme physical-carrier trailer in
// LIB_Type. Existing tags/section transport retain their encodings. Older
// readers reject these units before decoding types; ordinary units remain 29.0.
// Minor 2 adds compiler-private scalar cells. Minor 3 marks the new C/D
// entry/transfer operations. Earlier encodings remain unchanged; older
// storage-only readers must reject a new callable ABI before importing it.
// Minor 4 guards Unicode byte emission; minor 5 guards L1.1 identifier identity.
// The wire fields are unchanged. Old Unicode-name products require source rebuild.
// Minor 6 guards exported LANG1 macro syntax (infix provenance, TypeOf and
// typed pairs). Ordinary units retain their previous minimum minor version.
// Minor 7 uses header bytes 12..15 for an optional target representation
// requirement. Zero means no requirement; semantic validation owns its IDs.
// Minor 8 appends a byte per Syme after LIB_Type's complete carrier trailer:
// 0 retains the historical value protocol, 1 uses typed domain-value transport.
struct Directory {
        std::vector<Section> sections;
        unsigned             minor = 0, boxProfile = 0;
};
inline void
put(unsigned char *p, std::uint64_t n, unsigned bytes)
{
        for (unsigned i = 0; i < bytes; ++i) {
                p[i] = n & 255;
                n >>= 8;
        }
}
inline std::uint64_t
get(const unsigned char *p, unsigned bytes)
{
        std::uint64_t n = 0;
        for (unsigned i = 0; i < bytes; ++i)
                n |= std::uint64_t(p[i]) << (8 * i);
        return n;
}
inline bool
seek(FILE *f, std::uint64_t base, std::uint64_t offset)
{
        return base <= LONG_MAX && offset <= std::uint64_t(LONG_MAX) - base &&
               fseek(f, long(base + offset), SEEK_SET) == 0;
}
inline bool
writeDirectory(FILE *f, std::uint64_t base, const Directory &d)
{
        if (d.sections.size() > sectionLimit || d.minor > maximumMinor ||
            (d.boxProfile && d.minor < 7))
                return false;
        std::array<unsigned char, headerSize> h{};
        put(h.data(), 0422, 2);
        put(h.data() + 2, 29, 2);
        put(h.data() + 4, d.minor, 2);
        put(h.data() + 6, d.sections.size(), 2);
        put(h.data() + 8, headerSize, 4);
        put(h.data() + 12, d.boxProfile, 4);
        for (unsigned i = 0; i < d.sections.size(); ++i) {
                auto        p = h.data() + 16 + i * entrySize;
                const auto &s = d.sections[i];
                p[0] = s.name;
                p[1] = s.codec;
                put(p + 4, s.offset, 8);
                put(p + 12, s.storedSize, 8);
                put(p + 20, s.rawSize, 8);
                put(p + 28, s.checksum, 4);
        }
        return seek(f, base, 0) && fwrite(h.data(), 1, h.size(), f) == h.size();
}
inline bool
readDirectory(FILE *f, std::uint64_t base, std::uint64_t size, Directory &out)
{
        std::array<unsigned char, headerSize> h{};
        if (size < headerSize || !seek(f, base, 0) ||
            fread(h.data(), 1, h.size(), f) != h.size() ||
            get(h.data(), 2) != 0422 || get(h.data() + 2, 2) != 29 ||
            get(h.data() + 4, 2) > maximumMinor ||
            get(h.data() + 8, 4) != headerSize ||
            (get(h.data() + 4, 2) < 7 && get(h.data() + 12, 4) != 0))
                return false;
        auto count = get(h.data() + 6, 2);
        if (count > sectionLimit)
                return false;
        Directory d;
        d.minor = unsigned(get(h.data() + 4, 2));
        d.boxProfile = unsigned(get(h.data() + 12, 4));
        unsigned      names = 0;
        std::uint64_t next = headerSize;
        for (unsigned i = 0; i < count; ++i) {
                auto    p = h.data() + 16 + i * entrySize;
                Section s{p[0],           p[1],
                          get(p + 4, 8),  get(p + 12, 8),
                          get(p + 20, 8), std::uint32_t(get(p + 28, 4))};
                if (s.name >= sectionLimit || (names & (1u << s.name)) ||
                    s.codec > 1 || get(p + 2, 2) != 0 || s.offset != next ||
                    s.offset > size || s.storedSize > size - s.offset ||
                    s.rawSize > maximumSectionSize ||
                    s.storedSize > maximumSectionSize ||
                    (!s.codec && s.storedSize != s.rawSize) ||
                    (s.codec && (!s.storedSize || s.storedSize >= s.rawSize)))
                        return false;
                names |= 1u << s.name;
                next = s.offset + s.storedSize;
                d.sections.push_back(s);
        }
        for (unsigned i = 16 + unsigned(count) * entrySize; i < headerSize; ++i)
                if (h[i])
                        return false;
        out = std::move(d);
        return true;
}
struct Encoded {
        Section                    entry;
        std::vector<unsigned char> bytes;
};
inline Encoded
encode(const void *data, std::size_t size, bool compress = true)
{
        Encoded e;
        if (size > maximumSectionSize)
                return e;
        const auto *p = static_cast<const unsigned char *>(data);
        e.entry.rawSize = size;
        e.entry.checksum = crc32(0, p, uInt(size));
        if (compress && size) {
                uLongf n = compressBound(size);
                e.bytes.resize(n);
                if (compress2(e.bytes.data(), &n, p, size,
                              Z_DEFAULT_COMPRESSION) == Z_OK &&
                    n < size) {
                        e.bytes.resize(n);
                        e.entry.codec = 1;
                }
                else
                        e.bytes.clear();
        }
        if (!e.entry.codec && size)
                e.bytes.assign(p, p + size);
        e.entry.storedSize = e.bytes.size();
        return e;
}
inline bool
readSection(FILE *f, std::uint64_t base, const Section &s,
            std::vector<unsigned char> &out)
{
        out.clear();
        if (s.codec > 1 || s.rawSize > maximumSectionSize ||
            s.storedSize > maximumSectionSize ||
            (!s.codec && s.rawSize != s.storedSize) || !seek(f, base, s.offset))
                return false;
        // Grow only as real decoded bytes arrive; never allocate a declared size.
        std::array<unsigned char, 32768> in{}, decoded{};
        std::uint64_t                    remaining = s.storedSize;
        uLong                            crc = crc32(0, Z_NULL, 0);
        z_stream                         z{};
        if (s.codec && inflateInit(&z) != Z_OK)
                return false;
        bool ok = true, ended = false;
        while (remaining && ok && !ended) {
                auto n = std::size_t(
                        std::min<std::uint64_t>(remaining, in.size()));
                if (fread(in.data(), 1, n, f) != n) {
                        ok = false;
                        break;
                }
                remaining -= n;
                if (!s.codec) {
                        out.insert(out.end(), in.data(), in.data() + n);
                        crc = crc32(crc, in.data(), uInt(n));
                        continue;
                }
                z.next_in = in.data();
                z.avail_in = uInt(n);
                do {
                        z.next_out = decoded.data();
                        z.avail_out = decoded.size();
                        int  status = inflate(&z, Z_NO_FLUSH);
                        auto produced = decoded.size() - z.avail_out;
                        if (produced > s.rawSize - out.size()) {
                                ok = false;
                                break;
                        }
                        out.insert(out.end(), decoded.data(),
                                   decoded.data() + produced);
                        crc = crc32(crc, decoded.data(), uInt(produced));
                        if (status == Z_STREAM_END) {
                                ended = true;
                                if (z.avail_in || remaining)
                                        ok = false;
                                break;
                        }
                        // A full output buffer can exhaust this input chunk exactly.
                        // An empty-input drain then requests the next chunk without progress.
                        if (status == Z_BUF_ERROR && !z.avail_in && !produced)
                                break;
                        if (status != Z_OK) {
                                ok = false;
                                break;
                        }
                } while (z.avail_in || !z.avail_out);
        }
        if (s.codec)
                inflateEnd(&z);
        ok = ok && (!s.codec || ended) && out.size() == s.rawSize &&
             crc == s.checksum;
        if (!ok)
                out.clear();
        return ok;
}
}
#endif
