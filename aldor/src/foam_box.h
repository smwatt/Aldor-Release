/*****************************************************************************
 *
 * foam_box.h: Logical MinBox<3,16> tags and selectable 64-bit encodings.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/*
 * foam_box.h: Logical MinBox<3,16> tags and selectable 64-bit encodings.
 *
 * This is a C99 representation layer only.  FOAM types, builtins, and AO29
 * serialization are deliberately outside this header.
 */
#ifndef FOAM_BOX_H
#define FOAM_BOX_H

#include <stdint.h>
#include <stddef.h>
#include <limits.h>
#include <string.h>

#define FOAM_BOX_LOBOX 1
#define FOAM_BOX_NANBOX 2
#ifndef FOAM_BOX_REP
#define FOAM_BOX_REP FOAM_BOX_LOBOX
#endif
#if FOAM_BOX_REP != FOAM_BOX_LOBOX && FOAM_BOX_REP != FOAM_BOX_NANBOX
#error "FOAM_BOX_REP must be FOAM_BOX_LOBOX or FOAM_BOX_NANBOX"
#endif

#define FOAM_BOX_TAG_BITC 3
#define FOAM_BOX_CODE_BITC 16
#define FOAM_BOX_CARRIER_BITS 64
#define FOAM_BOX_SDATA_BITC 32
#define FOAM_BOX_FLO64_SIGNIFICAND_BITC 53
#define FOAM_BOX_SFLO_EXPONENT_BITC 11
/* REP1's authoritative native64 parameters. Logical widths are independent
 * of a value's nominal type and of its natural calling convention. Keep the
 * target query below and the actual encoders derived from these same facts. */
#define FOAM_BOX_LOBOX_SFIX_BITC (FOAM_BOX_CARRIER_BITS - FOAM_BOX_TAG_BITC)
#define FOAM_BOX_NANBOX_HEADER_BITC 16
#define FOAM_BOX_NANBOX_SFIX_BITC                                              \
        (FOAM_BOX_CARRIER_BITS - FOAM_BOX_NANBOX_HEADER_BITC)
#define FOAM_BOX_LOBOX_SFLO_BITC                                               \
        (FOAM_BOX_FLO64_SIGNIFICAND_BITC - FOAM_BOX_TAG_BITC)
#define FOAM_BOX_NANBOX_SFLO_BITC FOAM_BOX_FLO64_SIGNIFICAND_BITC
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
#define FOAM_BOX_REP_ID UINT32_C(0x4c6f4278)
#define FOAM_BOX_SFIX_BITC FOAM_BOX_LOBOX_SFIX_BITC
#define FOAM_BOX_SFLO_BITC FOAM_BOX_LOBOX_SFLO_BITC
#else
/* U48 is a distinct native ABI. A former signed bit-47 payload
 * cannot be distinguished from a low unsigned address in isolation. */
#define FOAM_BOX_REP_ID UINT32_C(0x4e553438)
#if UINTPTR_MAX != UINT64_MAX
#error "NanBox U48 requires a 64-bit uintptr_t"
#endif
#define FOAM_BOX_POINTER_MASK UINT64_C(0x0000fffffffffff8)
#define FOAM_BOX_SFIX_BITC FOAM_BOX_NANBOX_SFIX_BITC
#define FOAM_BOX_SFLO_BITC FOAM_BOX_NANBOX_SFLO_BITC
#endif
/* Historical internal spelling; not another independently maintained width. */
#define FOAM_BOX_IDATA_BITC FOAM_BOX_SFIX_BITC
#define FOAM_BOX_PAYLOAD_MASK                                                  \
        (UINT64_MAX >> (FOAM_BOX_CARRIER_BITS - FOAM_BOX_SFIX_BITC))

typedef struct FoamBoxParameters {
        unsigned sfixBits;
        unsigned sfloBits;
        unsigned sfloExponentBits;
        unsigned specialCodeBits;
        unsigned specialDataBits;
} FoamBoxParameters;

/* Pure explicit-target query. Unknown or unsupported targets are not native64
 * by courtesy: fail without changing the result. No compiler-host sizeof. */
static inline int
foamBoxParameters(unsigned carrierBits, unsigned representation,
                  FoamBoxParameters *out)
{
        FoamBoxParameters parameters;
        if (!out || carrierBits != FOAM_BOX_CARRIER_BITS)
                return 0;
        if (representation == FOAM_BOX_LOBOX) {
                parameters.sfixBits = FOAM_BOX_LOBOX_SFIX_BITC;
                parameters.sfloBits = FOAM_BOX_LOBOX_SFLO_BITC;
        }
        else if (representation == FOAM_BOX_NANBOX) {
                parameters.sfixBits = FOAM_BOX_NANBOX_SFIX_BITC;
                parameters.sfloBits = FOAM_BOX_NANBOX_SFLO_BITC;
        }
        else
                return 0;
        parameters.sfloExponentBits = FOAM_BOX_SFLO_EXPONENT_BITC;
        parameters.specialCodeBits = FOAM_BOX_CODE_BITC;
        parameters.specialDataBits = FOAM_BOX_SDATA_BITC;
        *out = parameters;
        return 1;
}

typedef uint64_t FoamBoxWord;
#ifndef FOAM_BOX_NO_LEGACY_TYPE_ALIAS
/* Standalone representation clients may use the shorter historical name. */
typedef FoamBoxWord FoamBox;
#endif
typedef uint8_t  FoamBoxTag;
typedef uint16_t FoamBoxCode;
typedef uint8_t  FoamBoxBitc;

enum {
        FOAM_BOX_FLO = 0,
        FOAM_BOX_QNAN =
                FOAM_BOX_FLO, /* Historical spelling; not a NaN-only class. */
        FOAM_BOX_UDATA = 1,
        FOAM_BOX_IDATA = 2,
        FOAM_BOX_SDATA = 3,
        FOAM_BOX_RSVD = 4,
        FOAM_BOX_RPTR = 5,
        FOAM_BOX_MLEAF = 6,
        FOAM_BOX_MNODE = 7
};

enum {
        FOAM_BOX_OK = 0,
        FOAM_BOX_NEEDS_CELL = 1,
        FOAM_BOX_UNREPRESENTABLE = 2,
        FOAM_BOX_BAD_ARGUMENT = 3
};

typedef struct FoamBoxIntegerEncoding {
        unsigned carrierBits;
        unsigned representation;
        unsigned valueBits;
        unsigned payloadBits;
        unsigned primaryClasses;
} FoamBoxIntegerEncoding;

/* Geometry of the selected direct OfIData/OfUData encoder, not a nominal
 * BoxType proof. Every mathematical N-bit integer (including the sign bit for
 * IData) fits losslessly without a cell iff N is within that encoder's payload.
 * The caller must separately establish valid source values and the actual
 * chosen codec: legacy Int64/Box32Int64, Word and reference transport are not
 * these encoders merely because their carrier or observed payload fits.
 * Keep target requirements in the result; no host-size or default-profile
 * inference, arbitrary tag admission, arithmetic policy or AO contract. */
static inline int
foamBoxIntegerEncodingInfo(unsigned carrierBits, unsigned representation,
                           unsigned primaryClass, unsigned valueBits,
                           FoamBoxIntegerEncoding *out)
{
        FoamBoxParameters      parameters;
        FoamBoxIntegerEncoding encoding;
        if (!out ||
            !foamBoxParameters(carrierBits, representation, &parameters))
                return 0;
        if (primaryClass != FOAM_BOX_IDATA && primaryClass != FOAM_BOX_UDATA)
                return 0;
        if (!valueBits || valueBits > parameters.sfixBits)
                return 0;
        encoding.carrierBits = carrierBits;
        encoding.representation = representation;
        encoding.valueBits = valueBits;
        encoding.payloadBits = parameters.sfixBits;
        encoding.primaryClasses = 1u << primaryClass;
        *out = encoding;
        return 1;
}

typedef char FoamBoxRequiresEightByteWord
        [(sizeof(FoamBoxWord) * CHAR_BIT == FOAM_BOX_CARRIER_BITS) ? 1 : -1];
typedef char FoamBoxRequiresOctets[(CHAR_BIT == 8) ? 1 : -1];

typedef struct FoamBoxCell FoamBoxCell;
struct FoamBoxCell {
        uint32_t magic;
        uint16_t type_code;
        uint8_t  payload_kind;
        uint8_t  payload_size;
        void    *managed_ref;
        uint8_t  payload[16];
};

#define FOAM_BOX_CELL_MAGIC UINT32_C(0x424f5831)
enum { FOAM_BOX_CELL_SCALAR = 0, FOAM_BOX_CELL_REFERENCE = 1 };
typedef void *(*FoamBoxAllocFn)(size_t bytes, int contains_managed_ref,
                                void *closure);

#define FOAM_BOX_TAG_MASK UINT64_C(7)
#define FOAM_BOX_CODE_MASK UINT16_C(0xffff)

static inline FoamBoxTag
foamBoxTag(FoamBoxWord box)
{
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        return (FoamBoxTag) (box & FOAM_BOX_TAG_MASK);
#else
        uint16_t top = (uint16_t) (box >> 48);
        return (top >= UINT16_C(0x7ff8) && top <= UINT16_C(0x7fff))
                       ? (FoamBoxTag) (top - UINT16_C(0x7ff8))
                       : (FoamBoxTag) FOAM_BOX_QNAN;
#endif
}

static inline FoamBoxCode
foamBoxCode(FoamBoxWord box)
{
        FoamBoxTag tag = foamBoxTag(box);
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        if (tag == FOAM_BOX_SDATA)
                return (FoamBoxCode) ((box >> 3) & FOAM_BOX_CODE_MASK);
        if (tag >= FOAM_BOX_RPTR)
                return (FoamBoxCode) ((box >> 3) & 7u);
#else
        if (tag == FOAM_BOX_SDATA)
                return (FoamBoxCode) (box & FOAM_BOX_CODE_MASK);
        if (tag >= FOAM_BOX_RPTR)
                return (FoamBoxCode) (box & 7u);
#endif
        return 0;
}

static inline int
foamBoxIsPtrTag(FoamBoxTag tag)
{
        return tag >= FOAM_BOX_RPTR;
}

static inline int
foamBoxIsMPtrTag(FoamBoxTag tag)
{
        return (tag & 6u) == 6u;
}

static inline int
foamBoxIsPtr(FoamBoxWord box)
{
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        return (box & FOAM_BOX_TAG_MASK) >= FOAM_BOX_RPTR;
#else
        return (uint16_t) (box >> 48) >= UINT16_C(0x7ffd) &&
               (uint16_t) (box >> 48) <= UINT16_C(0x7fff);
#endif
}

static inline int
foamBoxIsMPtr(FoamBoxWord box)
{
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        return (((FoamBoxTag) box) & 6u) == 6u;
#else
        return (uint16_t) (box >> 48) >= UINT16_C(0x7ffe) &&
               (uint16_t) (box >> 48) <= UINT16_C(0x7fff);
#endif
}

/* Exact integer representability checks used by bounded Box constructors.
 * Bits values use zero extension; signed values use two's-complement sign
 * extension.  K is constrained to 1..64, avoiding width-sized shifts. */
static inline int
foamBoxFitsUnsigned64(uint64_t value, unsigned bitc)
{
        if (bitc == 0 || bitc > 64)
                return 0;
        return bitc == 64 || (value >> bitc) == 0;
}

static inline int
foamBoxFitsSigned64(uint64_t bits, unsigned bitc)
{
        uint64_t highMask, high, sign;
        if (bitc == 0 || bitc > 64)
                return 0;
        if (bitc == 64)
                return 1;
        highMask = UINT64_MAX >> bitc;
        high = bits >> bitc;
        sign = (bits >> (bitc - 1)) & 1u;
        return high == (sign ? highMask : 0);
}

static inline int
foamBoxOfUData(uint64_t value, FoamBoxWord *out)
{
        if (!out)
                return FOAM_BOX_BAD_ARGUMENT;
        if (value > FOAM_BOX_PAYLOAD_MASK)
                return FOAM_BOX_NEEDS_CELL;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        *out = (value << 3) | FOAM_BOX_UDATA;
#else
        *out = UINT64_C(0x7ff9000000000000) | value;
#endif
        return FOAM_BOX_OK;
}

static inline int
foamBoxAsUData(FoamBoxWord box, uint64_t *value)
{
        if (!value || foamBoxTag(box) != FOAM_BOX_UDATA)
                return 0;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        *value = box >> 3;
#else
        *value = box & FOAM_BOX_PAYLOAD_MASK;
#endif
        return 1;
}

static inline int64_t
foamBoxSignExtend(uint64_t value, unsigned bitc)
{
        uint64_t sign = UINT64_C(1) << (bitc - 1);
        uint64_t mask = (UINT64_C(1) << bitc) - 1;
        /* Payload widths are 1..63. Each cast and the signed subtraction is in
	 * range; the xor moves the sign bit into a safely subtractable bias. */
        return (int64_t) ((value & mask) ^ sign) - (int64_t) sign;
}

static inline int
foamBoxOfIData(int64_t value, FoamBoxWord *out)
{
        if (!out)
                return FOAM_BOX_BAD_ARGUMENT;
        if (foamBoxSignExtend((uint64_t) value, FOAM_BOX_SFIX_BITC) != value)
                return FOAM_BOX_NEEDS_CELL;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        *out = ((uint64_t) value << 3) | FOAM_BOX_IDATA;
#else
        *out = UINT64_C(0x7ffa000000000000) |
               ((uint64_t) value & FOAM_BOX_PAYLOAD_MASK);
#endif
        return FOAM_BOX_OK;
}

static inline int
foamBoxAsIData(FoamBoxWord box, int64_t *value)
{
        if (!value || foamBoxTag(box) != FOAM_BOX_IDATA)
                return 0;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        *value = foamBoxSignExtend(box >> 3, FOAM_BOX_SFIX_BITC);
#else
        *value = foamBoxSignExtend(box & FOAM_BOX_PAYLOAD_MASK,
                                   FOAM_BOX_SFIX_BITC);
#endif
        return 1;
}

/* BoxFlo arithmetic first produces binary64, then rounds to this precision.
 * Keep the explicit-precision implementation usable by compiler evaluation:
 * a compiler target must not inherit the compiler host's selected profile.
 * The final reduction is nearest, ties to even, including subnormals. NaNs
 * canonicalize to the positive quiet binary64 NaN; zero/infinity signs survive.
 * This is deliberately not a promise of single rounding from an exact result. */
static inline int
foamBoxFloNormalizeBitsAtPrecision(uint64_t bits, unsigned precision,
                                   uint64_t *out)
{
        const unsigned fractionBits = FOAM_BOX_FLO64_SIGNIFICAND_BITC - 1;
        const uint64_t signMask = UINT64_C(1) << (FOAM_BOX_CARRIER_BITS - 1);
        const uint64_t exponentMask =
                ((UINT64_C(1) << FOAM_BOX_SFLO_EXPONENT_BITC) - 1)
                << fractionBits;
        uint64_t magnitude = bits & ~signMask;
        unsigned lost;
        if (!out || !precision || precision > FOAM_BOX_FLO64_SIGNIFICAND_BITC)
                return FOAM_BOX_BAD_ARGUMENT;
        if (magnitude > exponentMask) {
                *out = exponentMask | (UINT64_C(1) << (fractionBits - 1));
                return FOAM_BOX_OK;
        }
        lost = FOAM_BOX_FLO64_SIGNIFICAND_BITC - precision;
        if (lost && magnitude < exponentMask) {
                uint64_t low = magnitude & ((UINT64_C(1) << lost) - 1);
                uint64_t half = UINT64_C(1) << (lost - 1);
                uint64_t high = magnitude >> lost;
                if (low > half || (low == half && (high & 1)))
                        ++high;
                magnitude = high << lost;
        }
        *out = (bits & signMask) | magnitude;
        return FOAM_BOX_OK;
}

static inline uint64_t
foamBoxFloNormalizeBits(uint64_t bits)
{
        uint64_t result = bits;
        (void) foamBoxFloNormalizeBitsAtPrecision(bits, FOAM_BOX_SFLO_BITC,
                                                  &result);
        return result;
}

/* Boxing is lossless: numerical reduction belongs to value construction and
 * arithmetic, never to an optimization-dependent representation transport. */
static inline int
foamBoxOfFloBits(uint64_t bits, FoamBoxWord *out)
{
        if (!out)
                return FOAM_BOX_BAD_ARGUMENT;
        if (foamBoxFloNormalizeBits(bits) != bits)
                return FOAM_BOX_UNREPRESENTABLE;
        *out = bits;
        return FOAM_BOX_OK;
}

static inline int
foamBoxAsFloBits(FoamBoxWord box, uint64_t *bits)
{
        if (!bits || foamBoxTag(box) != FOAM_BOX_FLO ||
            foamBoxFloNormalizeBits(box) != box)
                return 0;
        *bits = box;
        return 1;
}

/* Int32's complete value set fits the immediate IData payload in both native
 * encodings. Keep the bit-pattern conversion shared with the runtime ABI. */
static inline int
foamBoxOfInt32Bits(uint32_t bits, FoamBoxWord *out)
{
        /* C99 int32_t is an exact, two's-complement type; memcpy avoids an
	 * implementation-defined conversion of a large uint32_t to int32_t. */
        int32_t value;
        memcpy(&value, &bits, sizeof(value));
        return foamBoxOfIData(value, out);
}

static inline int
foamBoxAsInt32Bits(FoamBoxWord box, uint32_t *bits)
{
        int64_t value;
        if (!bits || !foamBoxAsIData(box, &value) || value < INT32_MIN ||
            value > INT32_MAX)
                return 0;
        *bits = (uint32_t) (uint64_t) value;
        return 1;
}

static inline int
foamBoxOfSData(uint32_t data, FoamBoxCode code, FoamBoxWord *out)
{
        if (!out)
                return FOAM_BOX_BAD_ARGUMENT;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        *out = ((uint64_t) data << (FOAM_BOX_CODE_BITC + FOAM_BOX_TAG_BITC)) |
               ((uint64_t) code << FOAM_BOX_TAG_BITC) | FOAM_BOX_SDATA;
#else
        *out = UINT64_C(0x7ffb000000000000) |
               ((uint64_t) data << FOAM_BOX_CODE_BITC) | code;
#endif
        return FOAM_BOX_OK;
}

static inline int
foamBoxAsSData(FoamBoxWord box, uint32_t *data, FoamBoxCode *code)
{
        if (foamBoxTag(box) != FOAM_BOX_SDATA || !data || !code)
                return 0;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        *data = (uint32_t) (box >> (FOAM_BOX_CODE_BITC + FOAM_BOX_TAG_BITC));
        *code = (FoamBoxCode) ((box >> FOAM_BOX_TAG_BITC) & FOAM_BOX_CODE_MASK);
#else
        *data = (uint32_t) ((box >> FOAM_BOX_CODE_BITC) & UINT32_MAX);
        *code = (FoamBoxCode) (box & FOAM_BOX_CODE_MASK);
#endif
        return 1;
}

/* Internal Special has exactly a Nat16 code and Nat32 payload. The legacy
 * SData decoder remains available; typed internal extraction additionally
 * rejects spare physical bits rather than inferring payload validity by tag. */
static inline int
foamBoxAsSpecial(FoamBoxWord box, uint32_t *data, FoamBoxCode *code)
{
        FoamBoxWord canonical;
        uint32_t    payload;
        FoamBoxCode secondary;
        if (!data || !code || !foamBoxAsSData(box, &payload, &secondary))
                return 0;
        if (foamBoxOfSData(payload, secondary, &canonical) != FOAM_BOX_OK ||
            canonical != box)
                return 0;
        *data = payload;
        *code = secondary;
        return 1;
}

static inline uint64_t
foamBoxSignExtendAddress(uint64_t value, unsigned bitc)
{
        uint64_t sign = UINT64_C(1) << (bitc - 1);
        uint64_t mask = (UINT64_C(1) << bitc) - 1;
        value &= mask;
        return (value ^ sign) - sign;
}

static inline int
foamBoxPointerFits(uintptr_t pointer)
{
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        uint64_t address_bits = (uint64_t) pointer;
        return (pointer & 7u) == 0 &&
               foamBoxSignExtendAddress(address_bits, 61) == address_bits;
#else
        /* Only untagged, aligned addresses below 2^48. Never strip
         * authentication, address tags or wider user-space address bits. */
        return (pointer & ~FOAM_BOX_POINTER_MASK) == 0;
#endif
}

static inline int
foamBoxOfPointer(uintptr_t pointer, FoamBoxTag tag, FoamBoxCode code,
                 FoamBoxWord *out)
{
        if (!out || !foamBoxIsPtrTag(tag) || code > 7)
                return FOAM_BOX_BAD_ARGUMENT;
        if (!foamBoxPointerFits(pointer))
                return FOAM_BOX_UNREPRESENTABLE;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        *out = (((uint64_t) pointer >> 3) << 6) | ((uint64_t) code << 3) | tag;
#else
        {
                uint64_t top =
                        UINT64_C(0x7ff8000000000000) + ((uint64_t) tag << 48);
                *out = top |
                       (uint64_t) pointer |
                       code;
        }
#endif
        return FOAM_BOX_OK;
}

static inline int
foamBoxAsPointer(FoamBoxWord box, uintptr_t *pointer)
{
        FoamBoxTag tag = foamBoxTag(box);
        uint64_t   address;
        if (!pointer || !foamBoxIsPtrTag(tag))
                return 0;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        address = foamBoxSignExtendAddress(box >> 6, 58) << 3;
#else
        address = box & FOAM_BOX_POINTER_MASK;
#endif
        *pointer = (uintptr_t) address;
        return 1;
}

static inline int
foamBoxOfCell(FoamBoxAllocFn alloc, void *closure, uint16_t type_code,
              const void *bytes, size_t byte_count, void *managed_ref,
              FoamBoxWord *out)
{
        FoamBoxCell *cell;
        int          has_ref = managed_ref != NULL;
        FoamBoxTag   tag = has_ref ? FOAM_BOX_MNODE : FOAM_BOX_MLEAF;
        int          status;
        if (!alloc || !out ||
            byte_count > sizeof(((FoamBoxCell *) 0)->payload) ||
            (!has_ref && byte_count && !bytes))
                return FOAM_BOX_BAD_ARGUMENT;
        cell = (FoamBoxCell *) (*alloc)(sizeof(*cell), has_ref, closure);
        if (!cell)
                return FOAM_BOX_UNREPRESENTABLE;
#if FOAM_BOX_REP == FOAM_BOX_NANBOX
        /* Reject a wider or tagged allocation before initializing it. */
        if (!foamBoxPointerFits((uintptr_t) cell))
                return FOAM_BOX_UNREPRESENTABLE;
#endif
        memset(cell, 0, sizeof(*cell));
        cell->magic = FOAM_BOX_CELL_MAGIC;
        cell->type_code = type_code;
        cell->payload_kind =
                has_ref ? FOAM_BOX_CELL_REFERENCE : FOAM_BOX_CELL_SCALAR;
        cell->payload_size = (uint8_t) (has_ref ? sizeof(void *) : byte_count);
        if (has_ref)
                cell->managed_ref = managed_ref;
        else if (byte_count)
                memcpy(cell->payload, bytes, byte_count);
        status = foamBoxOfPointer((uintptr_t) cell, tag,
                                  (FoamBoxCode) (type_code & 7u), out);
        return status;
}

static inline int
foamBoxAsCell(FoamBoxWord box, FoamBoxCell **cell_out)
{
        uintptr_t    pointer;
        FoamBoxCell *cell;
        if (!cell_out || !foamBoxIsMPtr(box) ||
            !foamBoxAsPointer(box, &pointer))
                return 0;
        cell = (FoamBoxCell *) pointer;
        if (!cell || cell->magic != FOAM_BOX_CELL_MAGIC)
                return 0;
        *cell_out = cell;
        return 1;
}

static inline int
foamBoxOfRPtr(uintptr_t pointer, FoamBoxWord *out)
{
        return foamBoxOfPointer(pointer, FOAM_BOX_RPTR, 0, out);
}

static inline int
foamBoxOfMLeaf(uintptr_t pointer, FoamBoxCode code, FoamBoxWord *out)
{
        return foamBoxOfPointer(pointer, FOAM_BOX_MLEAF, code, out);
}

static inline int
foamBoxOfMNode(uintptr_t pointer, FoamBoxCode code, FoamBoxWord *out)
{
        return foamBoxOfPointer(pointer, FOAM_BOX_MNODE, code, out);
}

/* Return the referent a conservative native collector must consider. */
static inline int
foamBoxGcReferent(FoamBoxWord word, uintptr_t *pointer)
{
        if (!pointer)
                return 0;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        if ((word & UINT64_C(6)) != UINT64_C(6))
                return 0;
        *pointer = (uintptr_t) (foamBoxSignExtendAddress(word >> 6, 58) << 3);
#else
        /* The adjacent managed primary tags are 0x7ffe and 0x7fff. */
        if ((word >> 49) != UINT64_C(0x3fff))
                return 0;
        *pointer = (uintptr_t) (word & FOAM_BOX_POINTER_MASK);
#endif
        return 1;
}

/* Flo64 bit patterns colliding with NanBox classes require an allocated cell. */
static inline int
foamBoxOfFlo64Bits(uint64_t bits, FoamBoxWord *out)
{
        if (!out)
                return FOAM_BOX_BAD_ARGUMENT;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        (void) bits;
        return FOAM_BOX_NEEDS_CELL;
#else
        {
                uint16_t top = (uint16_t) (bits >> 48);
                if (top >= UINT16_C(0x7ff9) && top <= UINT16_C(0x7fff))
                        return FOAM_BOX_NEEDS_CELL;
                *out = bits;
                return FOAM_BOX_OK;
        }
#endif
}

/* Short constructor spellings used by the MinBox interface. */
static inline int
ofUData(uint64_t value, FoamBoxWord *out)
{
        return foamBoxOfUData(value, out);
}
static inline int
ofIData(int64_t value, FoamBoxWord *out)
{
        return foamBoxOfIData(value, out);
}
static inline int
ofSData(uint32_t data, FoamBoxCode code, FoamBoxWord *out)
{
        return foamBoxOfSData(data, code, out);
}
static inline int
ofRPtr(uintptr_t pointer, FoamBoxWord *out)
{
        return foamBoxOfRPtr(pointer, out);
}
static inline int
ofMLeaf(uintptr_t pointer, FoamBoxCode code, FoamBoxWord *out)
{
        return foamBoxOfMLeaf(pointer, code, out);
}
static inline int
ofMNode(uintptr_t pointer, FoamBoxCode code, FoamBoxWord *out)
{
        return foamBoxOfMNode(pointer, code, out);
}
static inline int
ofCell(FoamBoxAllocFn alloc, void *closure, uint16_t type_code,
       const void *bytes, size_t byte_count, void *managed_ref,
       FoamBoxWord *out)
{
        return foamBoxOfCell(alloc, closure, type_code, bytes, byte_count,
                             managed_ref, out);
}
static inline int
ofFlo64Bits(uint64_t bits, FoamBoxWord *out)
{
        return foamBoxOfFlo64Bits(bits, out);
}

#endif /* FOAM_BOX_H */
