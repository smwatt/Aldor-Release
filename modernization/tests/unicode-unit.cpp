// B46-L1 test adapter: drives the production helpers without compiler initialization.
#include "unicode.h"
#include <iostream>
#include <sstream>
#include <iomanip>
using namespace aldor::unicode;
int main(int argc, char **argv) {
    if (argc > 1 && std::string(argv[1]) == "--inventory") {
        for (uint32_t c = 1; c <= 0x10FFFF; ++c) {
            if (c >= 0xD800 && c <= 0xDFFF) continue;
            std::string s; append(s, c);
            if (identifierAtom(s) == s.size())
                std::cout << std::hex << c << ' ' << mathematicalMap(c) << '\n';
        }
        return 0;
    }
    if (argc > 1 && std::string(argv[1]) == "--scalars") {
        unsigned count = 0;
        for (uint32_t c = 0; c <= 0x10FFFF; ++c) {
            if (c >= 0xD800 && c <= 0xDFFF) continue;
            std::string s; append(s, c);
            size_t i = 0, bad = 0; uint32_t got;
            if (!decode(s, i, got) || got != c || i != s.size() || validate(s, bad) != (c != 0)) return 1;
            ++count;
        }
        std::cout << count << '\n'; return 0;
    }
    std::string line;
    while (std::getline(std::cin, line)) {
        std::string bytes;
        for (size_t i = 2; i + 1 < line.size(); i += 2)
            bytes += char(std::stoul(line.substr(i, 2), nullptr, 16));
        try {
            if (line[0] == 'v') {
                size_t bad = 0;
                if (validate(bytes, bad)) std::cout << "valid\n";
                else std::cout << "invalid:" << std::dec << bad << '\n';
            }
            else if (line[0] == 'a') std::cout << std::dec << identifierAtom(bytes) << '\n';
            else {
                if (line[0] == 'o') { std::cout << (ordinaryIdentifier(bytes) ? "ordinary" : "exceptional") << '\n'; continue; }
                std::string changed;
                std::string result = canonicalName(bytes, changed) ? changed : bytes;
                for (unsigned char b : result) std::cout << std::hex << std::setw(2) << std::setfill('0') << unsigned(b);
                std::cout << '\n';
            }
        }
        catch (const std::invalid_argument &) { std::cout << "invalid\n"; }
    }
}
