// Mutate only optimization metadata, using the production AO section codec.
// Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "lib.h"
#include "aoformat.h"

int main(int argc, char **argv)
{
    if (argc != 4) return 2;
    FILE *input = fopen(argv[1], "rb"), *output = fopen(argv[2], "wb+");
    if (!input || !output) return 2;
    // ALDOAO file identification precedes the version-29 section directory.
    constexpr unsigned prefixSize = 8;
    unsigned char prefix[prefixSize];
    if (fseek(input, 0, SEEK_END)) return 2;
    auto length = ftell(input);
    ao29::Directory source, result;
    if (length < prefixSize ||
        !ao29::readDirectory(input, prefixSize, length - prefixSize, source) ||
        !ao29::seek(input, 0, 0) || fread(prefix, 1, prefixSize, input) != prefixSize ||
        fwrite(prefix, 1, prefixSize, output) != prefixSize) return 2;
    result.minor = source.minor;
    std::uint64_t next = ao29::headerSize;
    bool changed = false;
    for (const auto &section : source.sections) {
        std::vector<unsigned char> bytes;
        if (!ao29::readSection(input, prefixSize, section, bytes)) return 2;
        if (section.name == LIB_FoamSyme) {
            if (!strcmp(argv[3], "truncated")) bytes.push_back(0);
            else if (!strcmp(argv[3], "invalid-constant")) {
                auto hint = [&](UShort n) { bytes.push_back(HBYTE0(n)); bytes.push_back(HBYTE1(n)); };
                hint(MAX_HINT); hint(1); hint(0); hint(0);
            }
            else return 2;
            changed = true;
        }
        auto encoded = ao29::encode(bytes.data(), bytes.size(), section.codec != 0);
        auto entry = encoded.entry;
        entry.name = section.name;
        entry.offset = next;
        if (!ao29::seek(output, prefixSize, next) ||
            (!encoded.bytes.empty() &&
             fwrite(encoded.bytes.data(), 1, encoded.bytes.size(), output) != encoded.bytes.size())) return 2;
        next += encoded.bytes.size();
        result.sections.push_back(entry);
    }
    bool ok = changed && ao29::writeDirectory(output, prefixSize, result);
    fclose(input);
    if (fclose(output)) ok = false;
    return ok ? 0 : 2;
}
