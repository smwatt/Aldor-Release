/*****************************************************************************
 *
 * foamc_core.h: Aldor FOAM primitive kernel -- adapted from the user-
 * supplied v4 shared-inlines package.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Aldor FOAM primitive kernel -- adapted from the user-supplied v4 shared-inlines package.
 * Copyright (C) 2026 Stephen M. Watt.  See legal/LICENSE.
 * C99 interface; also valid when included from C++20.
 * This file does not define FOAM opcode numbers, node tags, or representation tags.
 */
#ifndef ALDOR_FOAMC_CORE_H
#define ALDOR_FOAMC_CORE_H
#include <stdint.h>
#include "machineops.h"
#ifdef __cplusplus
extern "C" {
#endif

#include "foamc_types.h"
typedef FiBits128 foamc_bits128;
typedef enum {
        FOAMC_OK = 0,
        FOAMC_BAD_WIDTH,
        FOAMC_BAD_ARGUMENT,
        FOAMC_DIVIDE_BY_ZERO,
        FOAMC_OVERFLOW,
        FOAMC_NOT_INVERTIBLE,
        FOAMC_UNSUPPORTED,
        FOAMC_CONVERSION_ERROR
} foamc_status;
typedef enum {
        FOAMC_WRAP = 0,
        FOAMC_SATURATE = 1,
        FOAMC_CHECKED = 2
} foamc_arithmetic_mode;
typedef enum { FOAMC_UNSIGNED = 0, FOAMC_SIGNED = 1 } foamc_signedness;
typedef enum {
        FOAMC_ROUND_ZERO = 0,
        FOAMC_ROUND_NEAREST = 1,
        FOAMC_ROUND_UP = 2,
        FOAMC_ROUND_DOWN = 3
} foamc_rounding_mode;
typedef enum {
        FOAMC_CONVERT_IEEE = 0,
        FOAMC_CONVERT_SATURATE = 1
} foamc_conversion_policy;

typedef struct {
        foamc_bits128 value;
        unsigned
                overflow; /* available for CHECKED, never a FOAM result-layout assertion */
} foamc_arithmetic_result;
typedef struct {
        foamc_bits128 quotient, remainder;
} foamc_div_result;
typedef struct {
        uint64_t low, high;
} foamc_word_pair;
typedef struct {
        uint64_t quotient, remainder;
} foamc_word_step_result;
typedef struct {
        uint64_t low, high, remainder;
} foamc_word_div_result;

/* All functions accept widths {1,2,4,8,16,32,64,128}, unless noted.
 * Values in/out of this interface are normalized to their declared width.
 * Errors are explicit statuses: kernel never traps or allocates.
 * Caller maps error statuses to the final FOAM exception policy.
 */
void          foamc_require_status(foamc_status status);
const char   *foamc_status_message(foamc_status status);
int           foamc_valid_width(unsigned width);
foamc_bits128 foamc_make(uint64_t lo, uint64_t hi);
foamc_bits128 foamc_mask(unsigned width);
foamc_bits128 foamc_normalize(foamc_bits128 x, unsigned width);
int           foamc_equal(foamc_bits128 a, foamc_bits128 b);
int           foamc_compare(foamc_bits128 a, foamc_bits128 b, unsigned width,
                            foamc_signedness sign);
foamc_bits128 foamc_negate(foamc_bits128 x, unsigned width);
foamc_bits128 foamc_bit_not(foamc_bits128 a, unsigned width);
foamc_bits128 foamc_bit_and(foamc_bits128 a, foamc_bits128 b, unsigned width);
foamc_bits128 foamc_bit_or(foamc_bits128 a, foamc_bits128 b, unsigned width);
foamc_bits128 foamc_bit_xor(foamc_bits128 a, foamc_bits128 b, unsigned width);
foamc_bits128 foamc_shl(foamc_bits128 a, unsigned count, unsigned width);
foamc_bits128 foamc_shr(foamc_bits128 a, unsigned count, unsigned width);
foamc_bits128 foamc_sar(foamc_bits128 a, unsigned count, unsigned width);
foamc_bits128 foamc_rotl(foamc_bits128 a, unsigned count, unsigned width);
foamc_bits128 foamc_rotr(foamc_bits128 a, unsigned count, unsigned width);
foamc_bits128 foamc_bits_shl_count(foamc_bits128 a, uint64_t count,
                                   unsigned width);
foamc_bits128 foamc_bits_shr_count(foamc_bits128 a, uint64_t count,
                                   unsigned width);
foamc_bits128 foamc_bits_rotl_count(foamc_bits128 a, uint64_t count,
                                    unsigned width);
foamc_bits128 foamc_bits_rotr_count(foamc_bits128 a, uint64_t count,
                                    unsigned width);
foamc_bits128 foamc_integer_mul2n(foamc_bits128 a, uint64_t count,
                                  unsigned width);
foamc_bits128 foamc_integer_quo2n(foamc_bits128 a, uint64_t count,
                                  unsigned width, foamc_signedness sign);
foamc_bits128 foamc_reverse_bits(foamc_bits128 a, unsigned width);
foamc_status  foamc_reverse_bytes(foamc_bits128 a, unsigned width,
                                  foamc_bits128 *out);
foamc_bits128 foamc_compress(foamc_bits128 a, foamc_bits128 mask,
                             unsigned width);
foamc_bits128 foamc_expand(foamc_bits128 a, foamc_bits128 mask, unsigned width);
foamc_status  foamc_extract(foamc_bits128 x, unsigned width, unsigned start,
                            unsigned count, foamc_bits128 *out);
foamc_status  foamc_insert(foamc_bits128 x, foamc_bits128 src, unsigned width,
                           unsigned start, unsigned count, foamc_bits128 *out);
foamc_status  foamc_concat(foamc_bits128 high, foamc_bits128 low,
                           unsigned operand_width, foamc_bits128 *out);
unsigned      foamc_popcount(foamc_bits128 a, unsigned width);
unsigned      foamc_clz(foamc_bits128 a, unsigned width);
unsigned      foamc_ctz(foamc_bits128 a, unsigned width);

foamc_status foamc_integer_add(foamc_bits128 a, foamc_bits128 b, unsigned width,
                               foamc_signedness         sign,
                               foamc_arithmetic_mode    mode,
                               foamc_arithmetic_result *out);
foamc_status foamc_integer_sub(foamc_bits128 a, foamc_bits128 b, unsigned width,
                               foamc_signedness         sign,
                               foamc_arithmetic_mode    mode,
                               foamc_arithmetic_result *out);
foamc_status foamc_integer_neg(foamc_bits128 a, unsigned width,
                               foamc_signedness         sign,
                               foamc_arithmetic_mode    mode,
                               foamc_arithmetic_result *out);
foamc_status foamc_integer_abs(foamc_bits128 a, unsigned width,
                               foamc_signedness         sign,
                               foamc_arithmetic_mode    mode,
                               foamc_arithmetic_result *out);
foamc_status foamc_integer_mul(foamc_bits128 a, foamc_bits128 b, unsigned width,
                               foamc_signedness         sign,
                               foamc_arithmetic_mode    mode,
                               foamc_arithmetic_result *out);
foamc_status foamc_integer_div(foamc_bits128 a, foamc_bits128 b, unsigned width,
                               foamc_signedness sign, foamc_div_result *out);
foamc_status foamc_integer_mod(foamc_bits128 a, foamc_bits128 modulus,
                               unsigned width, foamc_signedness sign,
                               foamc_bits128 *out);
foamc_bits128 foamc_zero_extend(foamc_bits128 a, unsigned source_width,
                                unsigned destination_width);
foamc_bits128 foamc_sign_extend(foamc_bits128 a, unsigned source_width,
                                unsigned destination_width);
foamc_status foamc_integer_gcd(foamc_bits128 a, foamc_bits128 b, unsigned width,
                               foamc_signedness sign, foamc_bits128 *out);
foamc_status foamc_integer_length(foamc_bits128 a, unsigned width,
                                  foamc_signedness sign, unsigned *out);
foamc_status foamc_bits_mod_neg(foamc_bits128 a, foamc_bits128 m,
                                unsigned width, foamc_bits128 *out);
foamc_status foamc_bits_mod_add(foamc_bits128 a, foamc_bits128 b,
                                foamc_bits128 m, unsigned width,
                                foamc_bits128 *out);
foamc_status foamc_bits_mod_sub(foamc_bits128 a, foamc_bits128 b,
                                foamc_bits128 m, unsigned width,
                                foamc_bits128 *out);
foamc_status foamc_bits_mod_mul(foamc_bits128 a, foamc_bits128 b,
                                foamc_bits128 m, unsigned width,
                                foamc_bits128 *out);
foamc_status foamc_bits_mod_inv(foamc_bits128 a, foamc_bits128 m,
                                unsigned width, foamc_bits128 *out);
foamc_status foamc_bits_mod_div(foamc_bits128 a, foamc_bits128 b,
                                foamc_bits128 m, unsigned width,
                                foamc_bits128 *out);
foamc_status foamc_bits_mod_pow(foamc_bits128 a, foamc_bits128 e,
                                foamc_bits128 m, unsigned width,
                                foamc_bits128 *out);
foamc_status foamc_int_to_nat_sat(foamc_bits128 a, unsigned width,
                                  foamc_bits128 *out);
foamc_status foamc_nat_to_int_sat(foamc_bits128 a, unsigned width,
                                  foamc_bits128 *out);

/* All modular operations below use nonzero positive uint64_t moduli.
 * Signed and wider modular variants await their precise FOAM signatures. */
foamc_status foamc_mod_neg(uint64_t a, uint64_t m, uint64_t *out);
foamc_status foamc_mod_add(uint64_t a, uint64_t b, uint64_t m, uint64_t *out);
foamc_status foamc_mod_sub(uint64_t a, uint64_t b, uint64_t m, uint64_t *out);
foamc_status foamc_mod_mul(uint64_t a, uint64_t b, uint64_t m, uint64_t *out);
foamc_status foamc_mod_inv(uint64_t a, uint64_t m, uint64_t *out);
foamc_status foamc_mod_div(uint64_t a, uint64_t b, uint64_t m, uint64_t *out);
foamc_status foamc_mod_pow(uint64_t base, uint64_t exponent, uint64_t m,
                           uint64_t *out);

/* B41.7: expose the small Chain64 kernels to generated C without changing
 * their external ABI. Three full-width inputs permit carry/borrow 0,1,2;
 * cin/bin are not implicitly reduced to one bit. Unsigned arithmetic wraps. */
static inline foamc_word_pair
foamc_word_addstep_value(uint64_t a, uint64_t b, uint64_t cin)
{
        foamc_word_pair r;
        r.low = a + b;
        r.high = (r.low < a);
        {
                uint64_t old = r.low;
                r.low += cin;
                r.high += (r.low < old);
        }
        return r;
}
static inline foamc_word_pair
foamc_word_substep_value(uint64_t a, uint64_t b, uint64_t bin)
{
        foamc_word_pair r;
        r.low = a - b;
        r.high = (a < b);
        {
                uint64_t old = r.low;
                r.low -= bin;
                r.high += (old < bin);
        }
        return r;
}

/* B41.7a: generated C must see the full-width product, just as it sees
 * AddStep/SubStep. This is fixed Chain64 arithmetic, independent of Word.
 * Use an exact compiler integer when available; retain the four-half-product
 * C99 implementation on other targets. No signed arithmetic or overflow. */
static inline foamc_word_pair
foamc_word_mul_value(uint64_t a, uint64_t b)
{
        foamc_word_pair r;
        r.low = machine_mul64(a, b, &r.high);
        return r;
}
static inline foamc_word_pair
foamc_word_muladd_value(uint64_t a, uint64_t b, uint64_t c, uint64_t cin)
{
        foamc_word_pair r = foamc_word_mul_value(b, c);
        uint64_t        old = r.low;
        r.low += a;
        r.high += (r.low < old);
        old = r.low;
        r.low += cin;
        r.high += (r.low < old);
        return r;
}

/* Two-limb/one-limb arithmetic: exactly 64-bit words. */
foamc_word_pair foamc_word_addstep(uint64_t a, uint64_t b, uint64_t cin);
foamc_word_pair foamc_word_substep(uint64_t a, uint64_t b, uint64_t bin);
foamc_word_pair foamc_word_shift(uint64_t hi, uint64_t lo, unsigned count,
                                 int direction, int arithmetic);
foamc_word_pair foamc_word_mul(uint64_t a, uint64_t b); /* (low, high) */
foamc_word_pair foamc_word_muladd(uint64_t a, uint64_t b, uint64_t c,
                                  uint64_t cin);
foamc_status    foamc_word_divhilo(uint64_t hi, uint64_t lo, uint64_t d,
                                   foamc_word_div_result *out);
foamc_status    foamc_word_divstep(uint64_t hi, uint64_t lo, uint64_t d,
                                   foamc_word_step_result *out);

/* IEEE binary32/binary64 helpers on implementations with conforming float/double.
 * These helpers do not define Flo16/Flo128 representations. Conversion-selector
 * rounding semantics are implemented by the interchange-bit APIs below.
 */
/* Explicit IEEE bitcasts preserve complete payloads (including NaN bits). */
uint32_t foamc_float32_bitcast_bits(float x);
uint64_t foamc_float64_bitcast_bits(double x);
float    foamc_bits32_bitcast_float(uint32_t x);
double   foamc_bits64_bitcast_float(uint64_t x);
/* Legacy host-conversion conveniences. Selector implementations use the
 * deterministic interchange-bit APIs below for explicit rounding contracts. */
foamc_status foamc_int_to_float32(foamc_bits128 x, unsigned width,
                                  foamc_signedness sign, float *out);
foamc_status foamc_int_to_float64(foamc_bits128 x, unsigned width,
                                  foamc_signedness sign, double *out);
/* Deterministic IEEE conversions. Float operands/results are represented by
 * their interchange bits so these routines never depend on the ambient FENV. */
foamc_status foamc_integer_to_float_bits(foamc_bits128 x, unsigned width,
                                         foamc_signedness        sign,
                                         unsigned                float_width,
                                         foamc_rounding_mode     rounding,
                                         foamc_conversion_policy policy,
                                         uint64_t               *out_bits);
foamc_status foamc_integer_to_float128_bits(foamc_bits128 x, unsigned width,
                                            foamc_signedness sign,
                                            foamc_bits128   *out_bits);
foamc_status foamc_float_convert_bits(uint64_t                input_bits,
                                      unsigned                source_width,
                                      unsigned                destination_width,
                                      foamc_rounding_mode     rounding,
                                      foamc_conversion_policy policy,
                                      uint64_t               *out_bits);
foamc_status foamc_float128_to_float_bits(foamc_bits128 input,
                                          unsigned      target_width,
                                          uint64_t     *output);
foamc_status foamc_float_bits_to_float128(uint64_t input, unsigned source_width,
                                          foamc_bits128 *output);
foamc_status foamc_float_to_integer_bits(
        uint64_t input_bits, unsigned float_width, unsigned integer_width,
        foamc_signedness sign, foamc_rounding_mode rounding,
        foamc_conversion_policy policy, foamc_bits128 *out_bits);
foamc_status foamc_float128_to_integer_bits(foamc_bits128    input_bits,
                                            unsigned         integer_width,
                                            foamc_signedness sign,
                                            foamc_bits128   *out_bits);
float        foamc_float32_muladd(float a, float b, float c);
double       foamc_float64_muladd(double a, double b, double c);
float        foamc_float32_next(float x);
float        foamc_float32_prev(float x);
double       foamc_float64_next(double x);
double       foamc_float64_prev(double x);
int          foamc_float32_compare(float a, float b, int *unordered);
int          foamc_float64_compare(double a, double b, int *unordered);

/* Unicode scalar values: invalid inputs return false/error, no surrogate outputs. */
int          foamc_char_valid(uint32_t scalar);
foamc_status foamc_char_next(uint32_t scalar, uint32_t *out);
foamc_status foamc_char_prev(uint32_t scalar, uint32_t *out);

#ifdef __cplusplus
}
#endif
#endif
