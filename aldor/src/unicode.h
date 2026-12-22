/*****************************************************************************
 *
 * unicode.h: UTF-8 source decoding and Unicode character declarations.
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
#ifndef ALDOR_UNICODE_H
#define ALDOR_UNICODE_H
#include <cstddef>
#include <cstdint>
#include <string>
#include <string_view>

namespace aldor::unicode {
// Failure leaves the cursor unchanged. NUL is a scalar; source validation rejects it.
bool decode(std::string_view, size_t &cursor, uint32_t &scalar) noexcept;
void append(std::string &, uint32_t scalar);
bool validate(std::string_view, size_t &bad) noexcept;
// First confusable Greek letter and its Latin counterpart, or zeroes if
// there is no such letter or another Greek letter disambiguates the token.
struct GreekLookalike {
        uint32_t scalar;
        char     latin;
};
GreekLookalike greekLookalike(std::string_view) noexcept;
// Byte length of one ordinary letter, including any admitted mark, or zero.
size_t   identifierAtom(std::string_view) noexcept;
uint32_t mathematicalMap(uint32_t) noexcept;
bool     ordinaryIdentifier(std::string_view) noexcept;
// On change, write the ordinary Aldor key; otherwise leave out untouched.
// Exceptional names and unchanged ordinary names allocate/copy nothing.
bool canonicalName(std::string_view, std::string &out);
}
#endif
