/*****************************************************************************
 *
 * unicode.cpp: UTF-8 source decoding and Unicode character helpers.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Unicode source helpers. Apache-2.0; Copyright (C) 2026 Stephen M. Watt.
#include "unicode.h"
#include <algorithm>
#include <stdexcept>

namespace aldor::unicode {
namespace {
struct Accent {
        uint16_t letter, mark, composed;
};
struct Alias {
        uint16_t source, target;
};
struct GreekRange {
        uint32_t first, last;
        char     latin;
};
#include "unicode_data.h"
constexpr uint16_t greekVariants[] = {0x3F5, 0x3D1, 0x3F0, 0x3D5, 0x3F1, 0x3D6};
template <size_t N>
bool
member(uint32_t c, const uint16_t (&set)[N]) noexcept
{
        return c >= set[0] && c <= set[N - 1] &&
               std::binary_search(set, set + N, c);
}
bool
accentBase(uint32_t c) noexcept
{
        if (c < 128)
                return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z');
        if ((c >= 0x391 && c <= 0x3A9 && c != 0x3A2) ||
            (c >= 0x3B1 && c <= 0x3C9))
                return true;
        for (uint32_t v : greekVariants)
                if (c == v)
                        return true;
        return member(c, extendedLatin);
}
uint32_t
composition(uint32_t a, uint32_t b) noexcept
{
        if (!member(b, diacritics))
                return 0;
        for (const auto &p : compositions)
                if (p.letter == a && p.mark == b)
                        return p.composed;
        return 0;
}
// Zero means inadmissible, otherwise the ordinary letter's Aldor mapping.
uint32_t
letterMap(uint32_t c) noexcept
{
        if (accentBase(c))
                return c;
        if (c >= 0xC0 && c <= 0x1FFF) {
                const auto *p = std::lower_bound(
                        std::begin(compositions), std::end(compositions), c,
                        [](const Accent &a, uint32_t k) {
                                return a.composed < k;
                        });
                if (p != std::end(compositions) && p->composed == c)
                        return c;
                if (c >= 0x1F00)
                        for (const auto &a : greekOxia)
                                if (a.source == c)
                                        return a.target;
        }
        switch (c) {
        // Unassigned slots whose actual alphabet members are letterlike symbols.
        case 0x1D455: // italic h
        case 0x1D49D:
        case 0x1D4A0:
        case 0x1D4A1:
        case 0x1D4A3: // script B E F H
        case 0x1D4A4:
        case 0x1D4A7:
        case 0x1D4A8:
        case 0x1D4AD: // I L M R
        case 0x1D4BA:
        case 0x1D4BC:
        case 0x1D4C4: // e g o
        case 0x1D53A:
        case 0x1D53F:
        case 0x1D545:
        case 0x1D547: // double-struck C H N P
        case 0x1D548:
        case 0x1D549:
        case 0x1D551:
                return 0; // Q R Z
        case 0x210E:
                return 'h';
        case 0x2102:
        case 0x210D:
        case 0x2115:
        case 0x2119:
        case 0x211A:
        case 0x211D:
        case 0x2124: // double-struck holes
        case 0x210A:
        case 0x210B:
        case 0x2110:
        case 0x2112:
        case 0x211B:
        case 0x212C:
        case 0x212F:
        case 0x2130:
        case 0x2131:
        case 0x2133:
        case 0x2134:
                return c; // script holes; U+2113 is deliberately absent
        }
        if (c >= 0x1D400 && c <= 0x1D433)
                return c;                 // bold Latin
        if (c >= 0x1D434 && c <= 0x1D467) // italic Latin
                return c < 0x1D44E ? c - 0x1D434 + 'A' : c - 0x1D44E + 'a';
        if (c >= 0x1D468 && c <= 0x1D49B)
                return c - 0x68;              // bold italic -> bold
        if ((c >= 0x1D49C && c <= 0x1D4CF) || // script
            (c >= 0x1D538 && c <= 0x1D56B) || // double-struck
            (c >= 0x1D7CE && c <= 0x1D7E1))
                return c; // identifier digits
        if (c >= 0x1D6A8 && c <= 0x1D755) {
                // Adjacent 58-slot Greek alphabets: bold, italic, bold italic.
                uint32_t offset = (c - 0x1D6A8) % 58,
                         style = (c - 0x1D6A8) / 58;
                if (offset == 17 || offset == 25 || offset == 51)
                        return 0; // capital theta symbol, nabla, partial
                if (style == 0)
                        return c;
                if (style == 2)
                        return 0x1D6A8 + offset;
                return offset < 25   ? 0x391 + offset
                       : offset < 51 ? 0x3B1 + offset - 26
                                     : greekVariants[offset - 52];
        }
        return 0;
}
}

bool
decode(std::string_view s, size_t &cursor, uint32_t &c) noexcept
{
        if (cursor >= s.size())
                return false;
        size_t        i = cursor;
        unsigned char b = s[i++];
        if (b < 0x80) {
                c = b;
                cursor = i;
                return true;
        }
        unsigned n;
        uint32_t min;
        if (b >= 0xC2 && b <= 0xDF) {
                c = b & 31;
                n = 1;
                min = 0x80;
        }
        else if (b >= 0xE0 && b <= 0xEF) {
                c = b & 15;
                n = 2;
                min = 0x800;
        }
        else if (b >= 0xF0 && b <= 0xF4) {
                c = b & 7;
                n = 3;
                min = 0x10000;
        }
        else
                return false;
        if (n > s.size() - i)
                return false;
        while (n--) {
                b = s[i++];
                if ((b & 0xC0) != 0x80)
                        return false;
                c = (c << 6) | (b & 63);
        }
        if (c < min || c > 0x10FFFF || (c >= 0xD800 && c <= 0xDFFF))
                return false;
        cursor = i;
        return true;
}

void
append(std::string &s, uint32_t c)
{
        if (c > 0x10FFFF || (c >= 0xD800 && c <= 0xDFFF))
                throw std::invalid_argument("invalid Unicode scalar");
        if (c < 0x80)
                s += char(c);
        else if (c < 0x800) {
                s += char(0xC0 | (c >> 6));
                s += char(0x80 | (c & 63));
        }
        else if (c < 0x10000) {
                s += char(0xE0 | (c >> 12));
                s += char(0x80 | ((c >> 6) & 63));
                s += char(0x80 | (c & 63));
        }
        else {
                s += char(0xF0 | (c >> 18));
                s += char(0x80 | ((c >> 12) & 63));
                s += char(0x80 | ((c >> 6) & 63));
                s += char(0x80 | (c & 63));
        }
}

bool
validate(std::string_view s, size_t &bad) noexcept
{
        for (size_t i = 0; i < s.size();) {
                // Source ASCII needs no decoding, allocation, or table lookup.
                unsigned char b = s[i];
                if (b && b < 128) {
                        ++i;
                        continue;
                }
                bad = i;
                uint32_t c;
                if (!b || !decode(s, i, c))
                        return false;
        }
        return true;
}

GreekLookalike
greekLookalike(std::string_view s) noexcept
{
        GreekLookalike first{};
        for (size_t i = 0; i < s.size();) {
                if ((unsigned char) s[i] < 128) {
                        ++i;
                        continue;
                }
                uint32_t c;
                if (!decode(s, i, c))
                        return {};
                if (c < greekWarnings[0].first)
                        continue;
                const auto *p = std::lower_bound(
                        std::begin(greekWarnings), std::end(greekWarnings), c,
                        [](const GreekRange &r, uint32_t k) {
                                return r.last < k;
                        });
                if (p == std::end(greekWarnings) || c < p->first)
                        continue;
                if (!p->latin)
                        return {};
                if (!first.scalar)
                        first = {c, p->latin};
        }
        return first;
}

size_t
identifierAtom(std::string_view s) noexcept
{
        size_t   i = 0;
        uint32_t c;
        if (!decode(s, i, c))
                return 0;
        // Only an unmarked base can consume a mark. A composition is optional.
        if (!accentBase(c))
                return letterMap(c) ? i : 0;
        size_t   end = i;
        uint32_t mark;
        return decode(s, end, mark) && member(mark, diacritics) ? end : i;
}

uint32_t
mathematicalMap(uint32_t c) noexcept
{
        uint32_t mapped = letterMap(c);
        return mapped ? mapped : c;
}

bool
ordinaryIdentifier(std::string_view s) noexcept
{
        bool initial = true;
        for (size_t i = 0; i < s.size(); initial = false) {
                unsigned char c = s[i];
                if (c == '%' || c == '?' ||
                    (!initial && (c == '!' || (c >= '0' && c <= '9'))))
                        ++i;
                else {
                        size_t width = identifierAtom(s.substr(i));
                        if (!width)
                                return false;
                        i += width;
                }
        }
        return !initial;
}

bool
canonicalName(std::string_view s, std::string &out)
{
        if (std::all_of(s.begin(), s.end(),
                        [](unsigned char c) { return c < 128; }) ||
            !ordinaryIdentifier(s))
                return false;
        bool changed = false;
        for (size_t i = 0; i < s.size();) {
                size_t   begin = i;
                uint32_t c;
                decode(s, i, c); // ordinaryIdentifier has validated every atom
                uint32_t target = mathematicalMap(c);
                if (i < s.size() && (unsigned char) s[i] >= 128 &&
                    accentBase(c)) {
                        size_t   end = i;
                        uint32_t mark;
                        if (decode(s, end, mark)) {
                                uint32_t composed = composition(c, mark);
                                if (composed) {
                                        target = composed;
                                        i = end;
                                }
                        }
                }
                if (!changed && target == c)
                        continue;
                if (!changed) {
                        out.assign(s.substr(0, begin));
                        changed = true;
                }
                append(out, target);
        }
        return changed;
}
}
