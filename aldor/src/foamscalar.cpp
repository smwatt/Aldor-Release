/*****************************************************************************
 *
 * foamscalar.cpp: Settled scalar signatures and shared C99 backend
 * capability boundary.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Settled scalar signatures and shared C99 backend capability boundary.
// Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "foamop.h"
#include "foamscalarsem.h"
#include "optfoam.h"
#include <float.h>
#include <cmath>
#include <array>
#include <algorithm>
namespace {
#define SLOT(k)                                                                \
        {                                                                      \
                FOAM_Arb, -1,                                                  \
                false,    {std::uint16_t(unsigned(FoamScalarKind::k) * 8)},    \
                true,     0}
constexpr FoamOpSlot bits[] = {SLOT(Bits), SLOT(Bits), SLOT(Bits)};
constexpr FoamOpSlot ints[] = {SLOT(Int), SLOT(Int), SLOT(Int)};
constexpr FoamOpSlot nats[] = {SLOT(Nat), SLOT(Nat), SLOT(Nat)};
constexpr FoamOpSlot flos[] = {SLOT(Flo), SLOT(Flo), SLOT(Flo)};
constexpr FoamOpSlot flo128[] = {{FOAM_Arb, -1, false, {39}, false, 0}};
constexpr FoamOpSlot flo16[] = {{FOAM_Arb, -1, false, {36}, false, 0}};
constexpr FoamOpSlot flo16Args[] = {flo16[0], flo16[0]};
constexpr FoamOpSlot flo128CmpArgs[] = {flo128[0], flo128[0]};
constexpr FoamOpSlot flo128Args[] = {flo128[0], flo128[0]};
constexpr FoamOpSlot flo16CmpArgs[] = {flo16Args[0], flo16Args[1]};
constexpr FoamOpSlot chars[] = {SLOT(Char), SLOT(Char)};
constexpr FoamOpSlot predicate[] = {{FOAM_Bits1, -1, false, {8}, false, 0}};
constexpr FoamOpSlot carryArguments[] = {predicate[0], bits[0], bits[0]};
constexpr FoamOpSlot carryResults[] = {bits[0], predicate[0]};
constexpr FoamOpSlot intw[] = {{FOAM_SInt, -1, false}};
constexpr FoamOpSlot count64[] = {
        {FOAM_Arb,
         -1,
         false,
         {std::uint16_t(unsigned(FoamScalarKind::Nat) * 8 + 6)},
         false,
         0}};
constexpr FoamOpSlot chainWord[] = {
        {FOAM_Arb,
         -1,
         false,
         {std::uint16_t(unsigned(FoamScalarKind::Bits) * 8 + 6)},
         false,
         0}};
constexpr FoamOpSlot chainCount[] = {
        {FOAM_Arb,
         -1,
         false,
         {std::uint16_t(unsigned(FoamScalarKind::Nat) * 8 + 6)},
         false,
         0}};
constexpr FoamOpSlot chainCinFirst[] = {chainWord[0], chainWord[0],
                                        chainWord[0]};
constexpr FoamOpSlot chainAB[] = {chainWord[0], chainWord[0]};
constexpr FoamOpSlot chainABC[] = {chainWord[0], chainWord[0], chainWord[0],
                                   chainWord[0]};
constexpr FoamOpSlot chainDiv[] = {chainWord[0], chainWord[0], chainWord[0]};
constexpr FoamOpSlot chainShift[] = {chainWord[0], chainWord[0], chainCount[0]};
constexpr FoamOpSlot chainPair[] = {chainWord[0], chainWord[0]};
constexpr FoamOpSlot chainTriple[] = {chainWord[0], chainWord[0], chainWord[0]};
constexpr FoamOpSlot bitShift[] = {
        {FOAM_Arb, -1, false, {unsigned(FoamScalarKind::Bits) * 8}, true, 0},
        count64[0]};
constexpr FoamOpSlot intPow2[] = {
        {FOAM_Arb,
         -1,
         false,
         {std::uint16_t(unsigned(FoamScalarKind::Int) * 8)},
         true,
         0},
        count64[0]};
constexpr FoamOpSlot natPow2[] = {
        {FOAM_Arb,
         -1,
         false,
         {std::uint16_t(unsigned(FoamScalarKind::Nat) * 8)},
         true,
         0},
        count64[0]};
constexpr FoamOpSlot extensionSource[][1] = {
        {{FOAM_Arb, -1, false, {8}, false, 0}},
        {{FOAM_Arb, -1, false, {9}, false, 0}},
        {{FOAM_Arb, -1, false, {10}, false, 0}},
        {{FOAM_Arb, -1, false, {11}, false, 0}},
        {{FOAM_Arb, -1, false, {12}, false, 0}},
        {{FOAM_Arb, -1, false, {13}, false, 0}},
        {{FOAM_Arb, -1, false, {14}, false, 0}},
        {{FOAM_Arb, -1, false, {15}, false, 0}},
};
constexpr FoamOpSlot bitsResult[] = {{FOAM_Arb, -1, false, {8}, true, 0}};
constexpr FoamOpSlot conversionSource[][8][1] = {
        {{{FOAM_Arb, -1, false, {16}, false, 0}},
         {{FOAM_Arb, -1, false, {17}, false, 0}},
         {{FOAM_Arb, -1, false, {18}, false, 0}},
         {{FOAM_Arb, -1, false, {19}, false, 0}},
         {{FOAM_Arb, -1, false, {20}, false, 0}},
         {{FOAM_Arb, -1, false, {21}, false, 0}},
         {{FOAM_Arb, -1, false, {22}, false, 0}},
         {{FOAM_Arb, -1, false, {23}, false, 0}}},
        {{{FOAM_Arb, -1, false, {24}, false, 0}},
         {{FOAM_Arb, -1, false, {25}, false, 0}},
         {{FOAM_Arb, -1, false, {26}, false, 0}},
         {{FOAM_Arb, -1, false, {27}, false, 0}},
         {{FOAM_Arb, -1, false, {28}, false, 0}},
         {{FOAM_Arb, -1, false, {29}, false, 0}},
         {{FOAM_Arb, -1, false, {30}, false, 0}},
         {{FOAM_Arb, -1, false, {31}, false, 0}}},
        {{{FOAM_Arb, -1, false, {24}, false, 0}},
         {{FOAM_Arb, -1, false, {25}, false, 0}},
         {{FOAM_Arb, -1, false, {26}, false, 0}},
         {{FOAM_Arb, -1, false, {27}, false, 0}},
         {{FOAM_Arb, -1, false, {28}, false, 0}},
         {{FOAM_Arb, -1, false, {29}, false, 0}},
         {{FOAM_Arb, -1, false, {30}, false, 0}},
         {{FOAM_Arb, -1, false, {31}, false, 0}}}};
constexpr FoamOpSlot conversionResult[][1] = {
        {{FOAM_Arb, -1, false, {16}, true, 0}},
        {{FOAM_Arb, -1, false, {24}, true, 0}},
        {{FOAM_Arb, -1, false, {16}, true, 0}}};
constexpr FoamOpSlot halfBits[] = {{FOAM_Arb, -1, false, {8}, true, -1},
                                   {FOAM_Arb, -1, false, {8}, true, -1}};
constexpr FoamOpSlot int16Source[] = {{FOAM_Arb, -1, false, {20}, false, 0}};
constexpr FoamOpSlot nat16Source[] = {{FOAM_Arb, -1, false, {28}, false, 0}};
constexpr FoamOpSlot int32Source[] = {{FOAM_Arb, -1, false, {21}, false, 0}};
constexpr FoamOpSlot nat32Source[] = {{FOAM_Arb, -1, false, {29}, false, 0}};
constexpr FoamOpSlot checkedInt32Results[] = {int32Source[0], predicate[0]};
constexpr FoamOpSlot checkedIntResults[] = {ints[0], predicate[0]};
constexpr FoamOpSlot checkedNatResults[] = {nats[0], predicate[0]};
constexpr FoamOpSlot float32Result[] = {{FOAM_Arb, -1, false, {32}, true, 0}};
constexpr FoamOpSlot float64Result[] = {{FOAM_Arb, -1, false, {32}, true, 0}};
constexpr FoamOpSlot float32FixedResult[] = {
        {FOAM_Arb, -1, false, {37}, false, 0}};
constexpr FoamOpSlot float16Input[] = {{FOAM_Arb, -1, false, {36}, false, 0}};
constexpr FoamOpSlot float32InputFixed[] = {
        {FOAM_Arb, -1, false, {37}, false, 0}};
constexpr FoamOpSlot float64InputFixed[] = {
        {FOAM_Arb, -1, false, {38}, false, 0}};
constexpr FoamOpSlot float128InputFixed[] = {
        {FOAM_Arb, -1, false, {39}, false, 0}};
constexpr FoamOpSlot float16Result[] = {{FOAM_Arb, -1, false, {36}, false, 0}};
constexpr FoamOpSlot float64ResultFixed[] = {
        {FOAM_Arb, -1, false, {38}, false, 0}};
constexpr FoamOpSlot float128ResultFixed[] = {
        {FOAM_Arb, -1, false, {39}, false, 0}};
constexpr FoamOpSlot bitcastBits16[] = {{FOAM_Arb, -1, false, {12}, false, 0}};
constexpr FoamOpSlot bitcastFlo16[] = {{FOAM_Arb, -1, false, {36}, false, 0}};
constexpr FoamOpSlot bitcastBits32[] = {{FOAM_Arb, -1, false, {13}, false, 0}};
constexpr FoamOpSlot bitcastFlo32[] = {{FOAM_Arb, -1, false, {37}, false, 0}};
constexpr FoamOpSlot bitcastBits64[] = {{FOAM_Arb, -1, false, {14}, false, 0}};
constexpr FoamOpSlot bitcastFlo64[] = {{FOAM_Arb, -1, false, {38}, false, 0}};
constexpr FoamOpSlot bitcastBits128[] = {{FOAM_Arb, -1, false, {15}, false, 0}};
constexpr FoamOpSlot bitcastFlo128[] = {{FOAM_Arb, -1, false, {39}, false, 0}};
constexpr FoamOpSlot roundArgument[] = {{FOAM_SInt, -1, false}};
constexpr FoamOpSlot intFloat32Source[] = {
        {FOAM_Arb, -1, false, {21}, false, 0}};
constexpr FoamOpSlot natFloat32Source[] = {
        {FOAM_Arb, -1, false, {29}, false, 0}};
constexpr FoamOpSlot intFloat64Source[] = {
        {FOAM_Arb, -1, false, {22}, false, 0}};
constexpr FoamOpSlot natFloat64Source[] = {
        {FOAM_Arb, -1, false, {30}, false, 0}};
constexpr FoamOpSlot intFloat128Source[] = {
        {FOAM_Arb, -1, false, {23}, false, 0}};
constexpr FoamOpSlot natFloat128Source[] = {
        {FOAM_Arb, -1, false, {31}, false, 0}};
constexpr FoamOpSlot intFloatResult[] = {float32Result[0], roundArgument[0]};
constexpr FoamOpSlot float32Input[] = {{FOAM_Arb, -1, false, {32}, true, 0}};
constexpr FoamOpSlot float64Input[] = {{FOAM_Arb, -1, false, {32}, true, 0}};
constexpr FoamOpSlot float32InputRnd[] = {float32Input[0], roundArgument[0]};
constexpr FoamOpSlot intResults[] = {{FOAM_Arb, -1, false, {20}, false, 0},
                                     {FOAM_Arb, -1, false, {28}, false, 0},
                                     {FOAM_Arb, -1, false, {21}, false, 0},
                                     {FOAM_Arb, -1, false, {29}, false, 0},
                                     {FOAM_Arb, -1, false, {22}, false, 0},
                                     {FOAM_Arb, -1, false, {30}, false, 0},
                                     {FOAM_Arb, -1, false, {23}, false, 0},
                                     {FOAM_Arb, -1, false, {31}, false, 0}};
constexpr FoamOpSlot checkedInt16Results[] = {intResults[0], predicate[0]};
constexpr FoamOpSlot checkedInt64Results[] = {intResults[4], predicate[0]};
constexpr FoamOpSlot checkedInt128Results[] = {intResults[6], predicate[0]};
constexpr FoamOpSlot intFloatArgs[][2] = {
        {{FOAM_Arb, -1, false, {21}, false, 0}, roundArgument[0]},
        {{FOAM_Arb, -1, false, {29}, false, 0}, roundArgument[0]},
        {{FOAM_Arb, -1, false, {22}, false, 0}, roundArgument[0]},
        {{FOAM_Arb, -1, false, {30}, false, 0}, roundArgument[0]},
        {{FOAM_Arb, -1, false, {23}, false, 0}, roundArgument[0]},
        {{FOAM_Arb, -1, false, {31}, false, 0}, roundArgument[0]}};
constexpr FoamOpSlot floatToIntArgs[][2] = {
        {float32Input[0], roundArgument[0]},
        {float32Input[0], roundArgument[0]},
        {float32Input[0], roundArgument[0]},
        {float32Input[0], roundArgument[0]},
        {float32Input[0], roundArgument[0]},
        {float32Input[0], roundArgument[0]},
        {float32Input[0], roundArgument[0]},
        {float32Input[0], roundArgument[0]}};
#undef SLOT
struct Template {
        unsigned         family, operation, widths, modes;
        FoamOpDescriptor descriptor;
};
#define TD(f, n, name, a, r, args, res, w, m, side, except)                    \
        {                                                                      \
                f, n, w, m,                                                    \
                {                                                              \
                        name, a, r, args, res, side, except,                   \
                                {FoamOpSupport::Unsupported,                   \
                                 FoamOpSupport::Unsupported,                   \
                                 FoamOpSupport::Unsupported,                   \
                                 FoamOpSupport::Unsupported},                  \
                                true                                           \
                }                                                              \
        }
#define T(f, n, name, a, r, args, res, w, m)                                   \
        TD(f, n, name, a, r, args, res, w, m, true,                            \
           FoamOpException::Unspecified)
// Pure, total fixed-width operations. Division and floating operations retain
// their conservative metadata; backend eligibility is still checked separately.
#define P(f, n, name, a, r, args, res, w, m)                                   \
        TD(f, n, name, a, r, args, res, w, m, false,                           \
           FoamOpException::CannotRaise)
#define B(n, name, a) P(1, n, name, a, 1, bits, bits, 255, 1)
// Integer arithmetic is defined at 16/32/64/128; narrow types and their
// comparisons, predicates, endpoints and conversions remain independent.
#define I(f, slots)                                                            \
        P(f, 0, "Add", 2, 1, slots, slots, 240, 3),                            \
                P(f, 1, "Sub", 2, 1, slots, slots, 240, 3),                    \
                P(f, 2, "Mul", 2, 1, slots, slots, 240, 3),                    \
                T(f, 3, "Div", 2, 2, slots, slots, 240, 1),                    \
                P(f, 8, "Min", 2, 1, slots, slots, 240, 1),                    \
                P(f, 9, "Max", 2, 1, slots, slots, 240, 1),                    \
                T(f, 10, "Quo", 2, 1, slots, slots, 240, 1),                   \
                T(f, 11, "Rem", 2, 1, slots, slots, 240, 1),                   \
                T(f, 12, "Mod", 2, 1, slots, slots, 240, 1),                   \
                P(f, 16, "Cmp", 2, 1, slots, intw, 255, 1),                    \
                P(f, 17, "EQ", 2, 1, slots, predicate, 255, 1),                \
                P(f, 18, "NE", 2, 1, slots, predicate, 255, 1),                \
                P(f, 19, "LT", 2, 1, slots, predicate, 255, 1),                \
                P(f, 20, "LE", 2, 1, slots, predicate, 255, 1),                \
                P(f, 21, "GT", 2, 1, slots, predicate, 255, 1),                \
                P(f, 22, "GE", 2, 1, slots, predicate, 255, 1),                \
                P(f, 24, "IsZero", 1, 1, slots, predicate, 255, 1)
#define IC(f, name, n, slots) P(f, n, name, 0, 1, nullptr, slots, 255, 1)
#define F(n, name, a) T(4, n, name, a, 1, flos, flos, 96, 1)
#define F16(n, name, a) T(4, n, name, a, 1, flo16, flo16, 16, 1)
#define F16C(n, name) T(4, n, name, 0, 1, nullptr, flo16, 16, 1)
#define F128C(n, name) T(4, n, name, 0, 1, nullptr, flo128, 128, 1)
#define E(n, name, src)                                                        \
        {                                                                      \
                8, n, (255u << ((src) + 1)) & 255u, 1,                         \
                {                                                              \
                        name, 1, 1, extensionSource[src], bits, false,         \
                                FoamOpException::CannotRaise,                  \
                                {FoamOpSupport::Implemented,                   \
                                 FoamOpSupport::Implemented,                   \
                                 FoamOpSupport::Implemented,                   \
                                 FoamOpSupport::Implemented},                  \
                                true                                           \
                }                                                              \
        }
#define X(n, name, args, result, widths)                                       \
        {                                                                      \
                8, n, widths, 1,                                               \
                {                                                              \
                        name, 1, 1, args, result, false,                       \
                                FoamOpException::CannotRaise,                  \
                                {FoamOpSupport::Implemented,                   \
                                 FoamOpSupport::Implemented,                   \
                                 FoamOpSupport::Implemented,                   \
                                 FoamOpSupport::Implemented},                  \
                                true                                           \
                }                                                              \
        }
#define TRUNC(i)                                                               \
        X(18 + i, "Trunc", extensionSource[i], bitsResult, (1u << i) - 1u)
#define WIDEN(op, kind, i, widths)                                             \
        X(op, "Widen", conversionSource[kind][i], conversionResult[kind],      \
          widths)
// Compatible assignments: Bits41/42 identify carry/borrow chains; Chain64
// uses20+base for mathematically threaded operations only (22 remains unused).
// The derived descriptors own names/arguments, avoiding a second signature list.
#define CHI(f, n, name, a, r, args, res, w, m, side, except, in, out, hint,    \
            state, native, invariant)                                          \
        {                                                                      \
                f, n, w, m,                                                    \
                {                                                              \
                        name, a, r, args, res, side, except,                   \
                                {FoamOpSupport::Unsupported,                   \
                                 FoamOpSupport::Unsupported,                   \
                                 FoamOpSupport::Unsupported,                   \
                                 FoamOpSupport::Unsupported},                  \
                                true,                                          \
                        {                                                      \
                                in, out, hint, state, false, native,           \
                                        invariant,                             \
                                        ((state) == FoamChainState::None       \
                                                 ? 64                          \
                                                 : ((f) == 7 ? 20 + (n)        \
                                                             : (n) + 4)),      \
                                        false                                  \
                        }                                                      \
                }                                                              \
        }
#define CHN(f, n, name, a, r, args, res, w, m, side, except, in, out, hint,    \
            state, native)                                                     \
        CHI(f, n, name, a, r, args, res, w, m, side, except, in, out, hint,    \
            state, native, -1)
#define CH(f, n, name, a, r, args, res, w, m, side, except, in, out, hint,     \
           state)                                                              \
        CHN(f, n, name, a, r, args, res, w, m, side, except, in, out, hint,    \
            state, FoamChainNative::None)
constexpr Template templates[] = {
        B(0, "Not", 1),
        B(1, "And", 2),
        B(2, "Or", 2),
        B(3, "Xor", 2),
        B(4, "AndNot", 2),
        B(5, "OrNot", 2),
        B(6, "Nand", 2),
        B(7, "Nor", 2),
        B(8, "Xnor", 2),
        // Counts are unsigned Bits64. Shifts beyond the width yield zero; rotations
        // reduce modulo the width. Assigned widths are nonzero, so these are total.
        P(1, 9, "ShL", 2, 1, bitShift, bits, 255, 1),
        P(1, 10, "ShR", 2, 1, bitShift, bits, 255, 1),
        P(1, 11, "RotL", 2, 1, bitShift, bits, 255, 1),
        P(1, 12, "RotR", 2, 1, bitShift, bits, 255, 1),
        IC(1, "Zero", 29, bits),
        IC(1, "Ones", 30, bits),
        CH(7, 0, "AddStep", 3, 2, chainCinFirst, chainPair, 64, 1, true,
           FoamOpException::Unspecified, 0, 1, 10, FoamChainState::Word),
        CH(7, 1, "SubStep", 3, 2, chainCinFirst, chainPair, 64, 1, true,
           FoamOpException::Unspecified, 0, 1, 11, FoamChainState::Word),
        // A full product plus two full-word addends fits exactly in two words.
        // These operations neither allocate nor trap, including maximum operands.
        CH(7, 2, "MulLoHI", 2, 2, chainAB, chainPair, 64, 1, false,
           FoamOpException::CannotRaise, -1, -1, 12, FoamChainState::None),
        CHN(7, 3, "MulAdd", 4, 2, chainABC, chainPair, 64, 1, false,
            FoamOpException::CannotRaise, 0, 1, 13, FoamChainState::Word,
            FoamChainNative::MulAdd),
        // a-b*c-bin >= -B*(B-1): the full-word borrow also fits exactly.
        CH(7, 4, "MulSub", 4, 2, chainABC, chainPair, 64, 1, false,
           FoamOpException::CannotRaise, 0, 1, 14, FoamChainState::Word),
        CHI(7, 5, "DivStep", 3, 2, chainDiv, chainPair, 64, 1, true,
            FoamOpException::Unspecified, 1, 1, 15, FoamChainState::Word,
            FoamChainNative::Divide, 2),
        CH(7, 6, "DivLoHI", 3, 3, chainDiv, chainTriple, 64, 1, true,
           FoamOpException::Unspecified, 1, 2, 16, FoamChainState::Word),
        CH(7, 7, "ShLLoHI", 3, 2, chainShift, chainPair, 64, 1, true,
           FoamOpException::Unspecified, -1, -1, 17, FoamChainState::None),
        CH(7, 8, "ShRLoHI", 3, 2, chainShift, chainPair, 64, 1, true,
           FoamOpException::Unspecified, -1, -1, 18, FoamChainState::None),
        CH(7, 9, "SarLoHI", 3, 2, chainShift, chainPair, 64, 1, true,
           FoamOpException::Unspecified, -1, -1, 19, FoamChainState::None),
        T(1, 17, "EQ", 2, 1, bits, predicate, 255, 1),
        T(1, 18, "NE", 2, 1, bits, predicate, 255, 1),
        B(32, "Compress", 2),
        B(33, "Expand", 2),
        B(34, "Reverse1", 1),
        T(1, 35, "Reverse8", 1, 1, bits, bits, 248, 1),
        P(1, 36, "Concat", 2, 1, halfBits, bits, 254, 1),
        CHN(1, 37, "AddCarry", 3, 2, carryArguments, carryResults, 255, 1,
            false, FoamOpException::CannotRaise, 0, 1, 39, FoamChainState::Bit,
            FoamChainNative::Add),
        CHN(1, 38, "SubBorrow", 3, 2, carryArguments, carryResults, 255, 1,
            false, FoamOpException::CannotRaise, 0, 1, 40, FoamChainState::Bit,
            FoamChainNative::Sub),
        I(2, ints),
        I(3, nats),
        IC(2, "MinVal", 29, ints),
        IC(2, "MaxVal", 30, ints),
        IC(3, "MinVal", 29, nats),
        IC(3, "MaxVal", 30, nats),
        P(2, 31, "Zero", 0, 1, nullptr, ints, 240, 1),
        P(2, 32, "One", 0, 1, nullptr, ints, 240, 1),
        P(3, 31, "Zero", 0, 1, nullptr, nats, 240, 1),
        P(3, 32, "One", 0, 1, nullptr, nats, 240, 1),
        P(2, 0, "Add", 2, 2, ints, checkedIntResults, 240, 4),
        P(2, 1, "Sub", 2, 2, ints, checkedIntResults, 240, 4),
        P(2, 2, "Mul", 2, 2, ints, checkedIntResults, 240, 4),
        P(2, 4, "Neg", 1, 2, ints, checkedIntResults, 240, 4),
        P(2, 5, "Abs", 1, 2, ints, checkedIntResults, 240, 4),

        P(3, 0, "Add", 2, 2, nats, checkedNatResults, 240, 4),
        P(3, 1, "Sub", 2, 2, nats, checkedNatResults, 240, 4),
        P(3, 2, "Mul", 2, 2, nats, checkedNatResults, 240, 4),
        T(2, 27, "Mul2n", 2, 1, intPow2, ints, 240, 1),
        T(2, 28, "Quo2n", 2, 1, intPow2, ints, 240, 1),
        T(3, 27, "Mul2n", 2, 1, natPow2, nats, 240, 1),
        T(3, 28, "Quo2n", 2, 1, natPow2, nats, 240, 1),
        P(2, 4, "Neg", 1, 1, ints, ints, 240, 3),
        P(2, 5, "Abs", 1, 1, ints, ints, 240, 3),
        P(2, 25, "IsNeg", 1, 1, ints, predicate, 255, 1),
        P(2, 26, "IsPos", 1, 1, ints, predicate, 255, 1),
        F(0, "Add", 2),
        F(1, "Sub", 2),
        F(2, "Mul", 2),
        F(3, "Div", 2),
        F(4, "Neg", 1),
        F(5, "Abs", 1),
        F(6, "MulAdd", 3),
        F(7, "Sqrt", 1),
        T(4, 16, "Cmp", 2, 1, flos, intw, 96, 1),
        T(4, 10, "Min", 2, 1, flos, flos, 96, 1),
        T(4, 11, "Max", 2, 1, flos, flos, 96, 1),
        T(4, 12, "Classify", 1, 1, float32Input, intw, 96, 1),
        T(4, 36, "MinVal", 0, 1, nullptr, float32Input, 96, 1),
        T(4, 47, "IsFinite", 1, 1, float32Input, predicate, 96, 1),
        T(4, 48, "IsInf", 1, 1, float32Input, predicate, 96, 1),
        T(4, 49, "IsNaN", 1, 1, float32Input, predicate, 96, 1),
        T(4, 50, "SignBit", 1, 1, float32Input, predicate, 96, 1),
        T(4, 0, "Add", 2, 1, flo16Args, flo16, 16, 1),
        T(4, 1, "Sub", 2, 1, flo16Args, flo16, 16, 1),
        T(4, 2, "Mul", 2, 1, flo16Args, flo16, 16, 1),
        T(4, 3, "Div", 2, 1, flo16Args, flo16, 16, 1),
        F16(4, "Neg", 1),
        F16(5, "Abs", 1),
        F16(7, "Sqrt", 1),
        F16(8, "Next", 1),
        F16(9, "Prev", 1),
        T(4, 10, "Min", 2, 1, flo16Args, flo16, 16, 1),
        T(4, 11, "Max", 2, 1, flo16Args, flo16, 16, 1),
        T(4, 12, "Classify", 1, 1, flo16, intw, 16, 1),
        T(4, 16, "Cmp", 2, 1, flo16CmpArgs, intw, 16, 1),
        T(4, 17, "EQ", 2, 1, flo16CmpArgs, predicate, 16, 1),
        T(4, 18, "NE", 2, 1, flo16CmpArgs, predicate, 16, 1),
        T(4, 19, "LT", 2, 1, flo16CmpArgs, predicate, 16, 1),
        T(4, 20, "LE", 2, 1, flo16CmpArgs, predicate, 16, 1),
        T(4, 21, "GT", 2, 1, flo16CmpArgs, predicate, 16, 1),
        T(4, 22, "GE", 2, 1, flo16CmpArgs, predicate, 16, 1),
        T(4, 44, "IsZero", 1, 1, flo16, predicate, 16, 1),
        T(4, 45, "IsNeg", 1, 1, flo16, predicate, 16, 1),
        T(4, 46, "IsPos", 1, 1, flo16, predicate, 16, 1),
        T(4, 47, "IsFinite", 1, 1, flo16, predicate, 16, 1),
        T(4, 48, "IsInf", 1, 1, flo16, predicate, 16, 1),
        T(4, 49, "IsNaN", 1, 1, flo16, predicate, 16, 1),
        T(4, 50, "SignBit", 1, 1, flo16, predicate, 16, 1),
        F16C(32, "Zero"),
        F16C(33, "One"),
        F16C(34, "NegZero"),
        F16C(35, "NegOne"),
        F16C(36, "MinVal"),
        F16C(37, "MaxVal"),
        F16C(38, "Eps"),
        F16C(39, "MinNorm"),
        F128C(32, "Zero"),
        F128C(33, "One"),
        F128C(34, "NegZero"),
        F128C(35, "NegOne"),
        F128C(36, "MinVal"),
        F128C(37, "MaxVal"),
        F128C(38, "Eps"),
        F128C(39, "MinNorm"),
        F128C(40, "MinSub"),
        F128C(41, "PosInf"),
        F128C(42, "NegInf"),
        F128C(43, "QNaN"),
        {4,
         0,
         128,
         1,
         {"Add",
          2,
          1,
          flo128Args,
          flo128,
          false,
          FoamOpException::CannotRaise,
          {FoamOpSupport::Implemented, FoamOpSupport::Implemented,
           FoamOpSupport::Implemented, FoamOpSupport::Implemented},
          true}},
        {4,
         1,
         128,
         1,
         {"Sub",
          2,
          1,
          flo128Args,
          flo128,
          false,
          FoamOpException::CannotRaise,
          {FoamOpSupport::Implemented, FoamOpSupport::Implemented,
           FoamOpSupport::Implemented, FoamOpSupport::Implemented},
          true}},
        {4,
         2,
         128,
         1,
         {"Mul",
          2,
          1,
          flo128Args,
          flo128,
          false,
          FoamOpException::CannotRaise,
          {FoamOpSupport::Implemented, FoamOpSupport::Implemented,
           FoamOpSupport::Implemented, FoamOpSupport::Implemented},
          true}},
        {4,
         3,
         128,
         1,
         {"Div",
          2,
          1,
          flo128Args,
          flo128,
          false,
          FoamOpException::CannotRaise,
          {FoamOpSupport::Implemented, FoamOpSupport::Implemented,
           FoamOpSupport::Implemented, FoamOpSupport::Implemented},
          true}},
        T(4, 7, "Sqrt", 1, 1, flo128, flo128, 128, 1),
        T(4, 4, "Neg", 1, 1, flo128, flo128, 128, 1),
        T(4, 5, "Abs", 1, 1, flo128, flo128, 128, 1),
        T(4, 8, "Next", 1, 1, flo128, flo128, 128, 1),
        T(4, 9, "Prev", 1, 1, flo128, flo128, 128, 1),
        T(4, 10, "Min", 2, 1, flo128Args, flo128, 128, 1),
        T(4, 11, "Max", 2, 1, flo128Args, flo128, 128, 1),
        T(4, 12, "Classify", 1, 1, flo128, intw, 128, 1),
        T(4, 16, "Cmp", 2, 1, flo128CmpArgs, intw, 128, 1),
        T(4, 17, "EQ", 2, 1, flo128CmpArgs, predicate, 128, 1),
        T(4, 18, "NE", 2, 1, flo128CmpArgs, predicate, 128, 1),
        T(4, 19, "LT", 2, 1, flo128CmpArgs, predicate, 128, 1),
        T(4, 20, "LE", 2, 1, flo128CmpArgs, predicate, 128, 1),
        T(4, 21, "GT", 2, 1, flo128CmpArgs, predicate, 128, 1),
        T(4, 22, "GE", 2, 1, flo128CmpArgs, predicate, 128, 1),
        T(4, 44, "IsZero", 1, 1, flo128, predicate, 128, 1),
        T(4, 45, "IsNeg", 1, 1, flo128, predicate, 128, 1),
        T(4, 46, "IsPos", 1, 1, flo128, predicate, 128, 1),
        T(4, 47, "IsFinite", 1, 1, flo128, predicate, 128, 1),
        T(4, 48, "IsInf", 1, 1, flo128, predicate, 128, 1),
        T(4, 49, "IsNaN", 1, 1, flo128, predicate, 128, 1),
        T(4, 50, "SignBit", 1, 1, flo128, predicate, 128, 1),
        T(4, 17, "EQ", 2, 1, flos, predicate, 96, 1),
        T(4, 18, "NE", 2, 1, flos, predicate, 96, 1),
        T(4, 19, "LT", 2, 1, flos, predicate, 96, 1),
        T(4, 20, "LE", 2, 1, flos, predicate, 96, 1),
        T(4, 21, "GT", 2, 1, flos, predicate, 96, 1),
        T(4, 22, "GE", 2, 1, flos, predicate, 96, 1),
        T(5, 24, "Valid", 1, 1, chars, predicate, 32, 1),
        T(5, 17, "EQ", 2, 1, chars, predicate, 32, 1),
        T(5, 18, "NE", 2, 1, chars, predicate, 32, 1),
        T(5, 19, "LT", 2, 1, chars, predicate, 32, 1),
        T(5, 20, "LE", 2, 1, chars, predicate, 32, 1),
        E(2, "SignExtend1", 0),
        E(3, "SignExtend2", 1),
        E(4, "SignExtend4", 2),
        E(5, "SignExtend8", 3),
        E(6, "SignExtend16", 4),
        E(7, "SignExtend32", 5),
        E(8, "SignExtend64", 6),
        E(9, "SignExtend128", 7),
        E(10, "ZeroExtend1", 0),
        E(11, "ZeroExtend2", 1),
        E(12, "ZeroExtend4", 2),
        E(13, "ZeroExtend8", 3),
        E(14, "ZeroExtend16", 4),
        E(15, "ZeroExtend32", 5),
        E(16, "ZeroExtend64", 6),
        E(17, "ZeroExtend128", 7),
        TRUNC(0),
        TRUNC(1),
        TRUNC(2),
        TRUNC(3),
        TRUNC(4),
        TRUNC(5),
        TRUNC(6),
        TRUNC(7),
        WIDEN(26, 0, 0, 254),
        WIDEN(27, 0, 1, 252),
        WIDEN(28, 0, 2, 248),
        WIDEN(29, 0, 3, 240),
        WIDEN(30, 0, 4, 224),
        WIDEN(31, 0, 5, 192),
        WIDEN(32, 0, 6, 128),
        WIDEN(33, 0, 7, 0),
        WIDEN(34, 1, 0, 254),
        WIDEN(35, 1, 1, 252),
        WIDEN(36, 1, 2, 248),
        WIDEN(37, 1, 3, 240),
        WIDEN(38, 1, 4, 224),
        WIDEN(39, 1, 5, 192),
        WIDEN(40, 1, 6, 128),
        WIDEN(41, 1, 7, 0),
        WIDEN(42, 2, 0, 254),
        WIDEN(43, 2, 1, 252),
        WIDEN(44, 2, 2, 248),
        WIDEN(45, 2, 3, 240),
        WIDEN(46, 2, 4, 224),
        WIDEN(47, 2, 5, 192),
        WIDEN(48, 2, 6, 128),
        WIDEN(49, 2, 7, 0),
        {8,
         50,
         1u << 5,
         1,
         {"Int16ToFlo",
          1,
          1,
          int16Source,
          float32Result,
          false,
          FoamOpException::CannotRaise,
          {FoamOpSupport::Implemented, FoamOpSupport::Implemented,
           FoamOpSupport::Implemented, FoamOpSupport::Implemented},
          true}},
        {8,
         51,
         1u << 5,
         1,
         {"Nat16ToFlo",
          1,
          1,
          nat16Source,
          float32Result,
          false,
          FoamOpException::CannotRaise,
          {FoamOpSupport::Implemented, FoamOpSupport::Implemented,
           FoamOpSupport::Implemented, FoamOpSupport::Implemented},
          true}},
        {8,
         52,
         1u << 6,
         1,
         {"Int16ToFlo",
          1,
          1,
          int16Source,
          float64Result,
          false,
          FoamOpException::CannotRaise,
          {FoamOpSupport::Implemented, FoamOpSupport::Implemented,
           FoamOpSupport::Implemented, FoamOpSupport::Implemented},
          true}},
        {8,
         53,
         1u << 6,
         1,
         {"Nat16ToFlo",
          1,
          1,
          nat16Source,
          float64Result,
          false,
          FoamOpException::CannotRaise,
          {FoamOpSupport::Implemented, FoamOpSupport::Implemented,
           FoamOpSupport::Implemented, FoamOpSupport::Implemented},
          true}},
        {8,
         54,
         1u << 6,
         1,
         {"Int32ToFlo",
          1,
          1,
          int32Source,
          float64Result,
          false,
          FoamOpException::CannotRaise,
          {FoamOpSupport::Implemented, FoamOpSupport::Implemented,
           FoamOpSupport::Implemented, FoamOpSupport::Implemented},
          true}},
        {8,
         55,
         1u << 6,
         1,
         {"Nat32ToFlo",
          1,
          1,
          nat32Source,
          float64Result,
          false,
          FoamOpException::CannotRaise,
          {FoamOpSupport::Implemented, FoamOpSupport::Implemented,
           FoamOpSupport::Implemented, FoamOpSupport::Implemented},
          true}},
#define CONV_BACKENDS                                                          \
        {FoamOpSupport::Implemented, FoamOpSupport::Implemented,               \
         FoamOpSupport::Implemented, FoamOpSupport::Implemented}
#define I2F(OP, NAME, SRC, MODE, ARGS, COUNT, WIDTHS)                          \
        {                                                                      \
                8, OP, WIDTHS, MODE,                                           \
                {                                                              \
                        NAME, COUNT, 1, ARGS, float32Result, false,            \
                                FoamOpException::MayRaise, CONV_BACKENDS, true \
                }                                                              \
        }
        I2F(56, "Int32ToFlo", intFloat32Source, 1, intFloat32Source, 1,
            1u << 5),
        I2F(56, "Int32ToFlo", intFloatArgs[0], 8, intFloatArgs[0], 2, 1u << 5),
        I2F(57, "Nat32ToFlo", natFloat32Source, 1, natFloat32Source, 1,
            1u << 5),
        I2F(57, "Nat32ToFlo", intFloatArgs[1], 8, intFloatArgs[1], 2, 1u << 5),
        I2F(58, "Int64ToFlo", intFloat64Source, 1, intFloat64Source, 1, 96),
        I2F(58, "Int64ToFlo", intFloatArgs[2], 8, intFloatArgs[2], 2, 96),
        I2F(59, "Nat64ToFlo", natFloat64Source, 1, natFloat64Source, 1, 96),
        I2F(59, "Nat64ToFlo", intFloatArgs[3], 8, intFloatArgs[3], 2, 96),
        I2F(60, "Int128ToFlo", intFloat128Source, 1, intFloat128Source, 1, 96),
        I2F(60, "Int128ToFlo", intFloatArgs[4], 8, intFloatArgs[4], 2, 96),
        I2F(61, "Nat128ToFlo", natFloat128Source, 1, natFloat128Source, 1, 96),
        I2F(61, "Nat128ToFlo", intFloatArgs[5], 8, intFloatArgs[5], 2, 96),
        I2F(56, "Int32ToFlo", intFloat32Source, 1, intFloat32Source, 1,
            1u << 7),
        I2F(57, "Nat32ToFlo", natFloat32Source, 1, natFloat32Source, 1,
            1u << 7),
        I2F(58, "Int64ToFlo", intFloat64Source, 1, intFloat64Source, 1,
            1u << 7),
        I2F(59, "Nat64ToFlo", natFloat64Source, 1, natFloat64Source, 1,
            1u << 7),
        I2F(60, "Int128ToFlo", intFloat128Source, 1, intFloat128Source, 1,
            1u << 7),
        I2F(61, "Nat128ToFlo", natFloat128Source, 1, natFloat128Source, 1,
            1u << 7),
        I2F(61, "Nat128ToFlo", natFloat128Source, 2, natFloat128Source, 1,
            1u << 5),
        {8,
         62,
         1u << 7,
         1,
         {"Int16ToFlo128", 1, 1, int16Source, float128ResultFixed, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {8,
         63,
         1u << 7,
         1,
         {"Nat16ToFlo128", 1, 1, nat16Source, float128ResultFixed, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         23,
         1u << 6,
         1,
         {"Flo64ToFlo32", 1, 1, float64Input, float32FixedResult, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         23,
         1u << 4,
         1,
         {"Flo16ToFlo32", 1, 1, float16Input, float32FixedResult, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         23,
         1u << 6,
         8,
         {"Flo64ToFlo32", 2, 1, float32InputRnd, float32FixedResult, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         23,
         1u << 6,
         2,
         {"Flo64ToFlo32", 1, 1, float64Input, float32FixedResult, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         51,
         1u << 5,
         1,
         {"FloToFlo16", 1, 1, float32InputFixed, float16Result, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         51,
         1u << 6,
         1,
         {"FloToFlo16", 1, 1, float64InputFixed, float16Result, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         51,
         1u << 7,
         1,
         {"FloToFlo16", 1, 1, float128InputFixed, float16Result, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         52,
         1u << 7,
         1,
         {"FloToFlo32", 1, 1, float128InputFixed, float32FixedResult, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         53,
         1u << 4,
         1,
         {"FloToFlo64", 1, 1, float16Input, float64ResultFixed, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         53,
         1u << 7,
         1,
         {"FloToFlo64", 1, 1, float128InputFixed, float64ResultFixed, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         54,
         1u << 4,
         1,
         {"FloToFlo128", 1, 1, float16Input, float128ResultFixed, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         54,
         1u << 5,
         1,
         {"FloToFlo128", 1, 1, float32InputFixed, float128ResultFixed, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         54,
         1u << 6,
         1,
         {"FloToFlo128", 1, 1, float64InputFixed, float128ResultFixed, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        T(4, 55, "BitcastFlo", 1, 1, bitcastBits16, bitcastFlo16, 16, 1),
        T(4, 56, "BitcastBits", 1, 1, bitcastFlo16, bitcastBits16, 16, 1),
        T(4, 55, "BitcastFlo", 1, 1, bitcastBits32, bitcastFlo32, 32, 1),
        T(4, 56, "BitcastBits", 1, 1, bitcastFlo32, bitcastBits32, 32, 1),
        T(4, 55, "BitcastFlo", 1, 1, bitcastBits64, bitcastFlo64, 64, 1),
        T(4, 56, "BitcastBits", 1, 1, bitcastFlo64, bitcastBits64, 64, 1),
        T(4, 55, "BitcastFlo", 1, 1, bitcastBits128, bitcastFlo128, 128, 1),
        T(4, 56, "BitcastBits", 1, 1, bitcastFlo128, bitcastBits128, 128, 1),
#define F2I(OP, MODE, ARGS, COUNT, RES)                                        \
        {                                                                      \
                4, OP, 96, MODE,                                               \
                {                                                              \
                        "FloToInt", COUNT, 1, ARGS, RES, false,                \
                                FoamOpException::MayRaise, CONV_BACKENDS, true \
                }                                                              \
        }
        F2I(24, 1, float32Input, 1, intResults + 0),
        F2I(24, 8, floatToIntArgs[0], 2, intResults + 0),
        F2I(24, 2, float32Input, 1, intResults + 0),
        F2I(25, 1, float32Input, 1, intResults + 1),
        F2I(25, 8, floatToIntArgs[1], 2, intResults + 1),
        F2I(25, 2, float32Input, 1, intResults + 1),
        F2I(26, 1, float32Input, 1, intResults + 2),
        F2I(26, 8, floatToIntArgs[2], 2, intResults + 2),
        F2I(26, 2, float32Input, 1, intResults + 2),
        F2I(27, 1, float32Input, 1, intResults + 3),
        F2I(27, 8, floatToIntArgs[3], 2, intResults + 3),
        F2I(27, 2, float32Input, 1, intResults + 3),
        F2I(28, 1, float32Input, 1, intResults + 4),
        F2I(28, 8, floatToIntArgs[4], 2, intResults + 4),
        F2I(28, 2, float32Input, 1, intResults + 4),
        F2I(29, 1, float32Input, 1, intResults + 5),
        F2I(29, 8, floatToIntArgs[5], 2, intResults + 5),
        F2I(29, 2, float32Input, 1, intResults + 5),
        F2I(30, 1, float32Input, 1, intResults + 6),
        F2I(30, 8, floatToIntArgs[6], 2, intResults + 6),
        F2I(30, 2, float32Input, 1, intResults + 6),
        F2I(31, 1, float32Input, 1, intResults + 7),
        F2I(31, 8, floatToIntArgs[7], 2, intResults + 7),
        F2I(31, 2, float32Input, 1, intResults + 7),
        {4,
         24,
         1u << 7,
         1,
         {"FloToInt", 1, 1, float128InputFixed, intResults + 0, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         25,
         1u << 7,
         1,
         {"FloToInt", 1, 1, float128InputFixed, intResults + 1, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         26,
         1u << 7,
         1,
         {"FloToInt", 1, 1, float128InputFixed, intResults + 2, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         27,
         1u << 7,
         1,
         {"FloToInt", 1, 1, float128InputFixed, intResults + 3, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         28,
         1u << 7,
         1,
         {"FloToInt", 1, 1, float128InputFixed, intResults + 4, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         29,
         1u << 7,
         1,
         {"FloToInt", 1, 1, float128InputFixed, intResults + 5, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         30,
         1u << 7,
         1,
         {"FloToInt", 1, 1, float128InputFixed, intResults + 6, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         31,
         1u << 7,
         1,
         {"FloToInt", 1, 1, float128InputFixed, intResults + 7, false,
          FoamOpException::MayRaise, CONV_BACKENDS, true}},
        {4,
         24,
         1u << 6,
         1u << 2,
         {"FloToInt", 1, 2, float64Input, checkedInt16Results, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         26,
         1u << 6,
         1u << 2,
         {"FloToInt", 1, 2, float64Input, checkedInt32Results, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         28,
         1u << 6,
         1u << 2,
         {"FloToInt", 1, 2, float64Input, checkedInt64Results, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
        {4,
         30,
         1u << 6,
         1u << 2,
         {"FloToInt", 1, 2, float64Input, checkedInt128Results, false,
          FoamOpException::CannotRaise, CONV_BACKENDS, true}},
#undef F2I
#undef I2F
#undef CONV_BACKENDS
        T(8, 0, "IntToNat", 1, 1, ints, nats, 255, 2),
        T(8, 1, "NatToInt", 1, 1, nats, ints, 255, 2)};
#undef E
#undef X
#undef TRUNC
#undef WIDEN
#undef T
#undef TD
#undef CH
#undef CHN
#undef CHI
#undef P
#undef B
#undef I
#undef IC
#undef F
#undef F16
#undef F16C
#undef F128C
}
// Hinted signatures derive from their ordinary operation. Owning entries
// never move, so descriptor argument/name pointers remain valid. The storage
// bound derives from the actual registry, not a second arity catalogue.
namespace {
constexpr unsigned
maximumArguments()
{
        unsigned n = 0;
        for (const auto &entry : templates)
                n = std::max(n, entry.descriptor.argumentCount);
        return n;
}
struct HintedDescriptors {
        struct Entry {
                FoamOpDescriptor                               descriptor{};
                std::array<FoamOpSlot, maximumArguments() + 2> args{};
                std::string                                    name;
        };
        std::array<Entry, std::size(templates)> entries, identified;
        HintedDescriptors()
        {
                for (unsigned i = 0; i < std::size(templates); ++i) {
                        const auto &base = templates[i].descriptor;
                        if (base.chain.hintedOperation > FOAM_OP_OPERATION_MASK)
                                continue;
                        auto &entry = entries[i];
                        entry.descriptor = base;
                        entry.descriptor.chain.hinted = true;
                        entry.name = std::string(base.name) + "Hint";
                        entry.descriptor.name = entry.name.c_str();
                        std::copy_n(base.arguments, base.argumentCount,
                                    entry.args.begin());
                        entry.args[base.argumentCount] = {FOAM_Bits2, -1,
                                                          false};
                        entry.descriptor.arguments = entry.args.data();
                        ++entry.descriptor.argumentCount;
                        if (base.chain.identifiedOperation <=
                            FOAM_OP_OPERATION_MASK) {
                                auto &chain = identified[i];
                                chain.descriptor = base;
                                chain.descriptor.chain.hinted = true;
                                chain.descriptor.chain.identified = true;
                                chain.name = std::string(base.name) + "Chain";
                                chain.descriptor.name = chain.name.c_str();
                                std::copy_n(base.arguments, base.argumentCount,
                                            chain.args.begin());
                                chain.args[base.argumentCount] = {FOAM_Bits32,
                                                                  -1, true};
                                chain.args[base.argumentCount + 1] = {
                                        FOAM_Bits2, -1, false};
                                chain.descriptor.arguments = chain.args.data();
                                chain.descriptor.argumentCount += 2;
                        }
                }
        }
};
}
const FoamOpDescriptor *
foamScalarOpDescriptor(FoamOp op)
{
        for (const auto &t : templates)
                if (t.family == foamOpFamily(op) &&
                    t.operation == foamOpOperation(op) &&
                    (t.widths & (1u << foamOpWidth(op))) &&
                    (t.modes & (1u << foamOpMode(op))))
                        return &t.descriptor;
        static const HintedDescriptors hints;
        for (unsigned i = 0; i < std::size(templates); ++i) {
                const auto &base = templates[i];
                if (base.family != foamOpFamily(op) ||
                    !(base.widths & (1u << foamOpWidth(op))) ||
                    !(base.modes & (1u << foamOpMode(op))))
                        continue;
                if (base.descriptor.chain.hintedOperation ==
                    foamOpOperation(op))
                        return &hints.entries[i].descriptor;
                if (base.descriptor.chain.identifiedOperation ==
                    foamOpOperation(op))
                        return &hints.identified[i].descriptor;
        }
        return nullptr;
}

// Backend support is derived from registered descriptors, never private dispatch IDs.
FoamOpSupport
foamScalarSupport(FoamOp op, FoamOpBackend backend)
{
        if (backend == FoamOpBackend::CommonLisp ||
            backend == FoamOpBackend::Scheme) {
                auto native = foamScalarSupport(op, FoamOpBackend::C99);
                if (native != FoamOpSupport::Implemented)
                        return FoamOpSupport::Unsupported;
                return FoamOpSupport::Implemented;
        }
        if (backend != FoamOpBackend::C99 &&
            backend != FoamOpBackend::Interpreter)
                return FoamOpSupport::Unsupported;
        const auto *descriptor = foamScalarOpDescriptor(op);
        if (!descriptor)
                return FoamOpSupport::Unsupported;
        // A hint adds a sequencing operand, not a new mathematical operation.
        // Backend eligibility follows the registered ordinary implementation.
        if (descriptor->chain.hinted)
                return foamScalarSupport(foamChainBase(op), backend);
        for (unsigned i = 0; i < descriptor->argumentCount; ++i) {
                auto slot = descriptor->arguments[i];
                auto resolved = foamOpResolveSlot(op, slot);
                if (resolved.type == FOAM_NOp)
                        return FoamOpSupport::Unsupported;
                FoamScalarInfo scalar{};
                if (slot.scalar.code && foamScalarInfo(slot.scalar, scalar) &&
                    scalar.kind == FoamScalarKind::Flo && scalar.width == 128 &&
                    foamOpFamily(op) != 4 &&
                    !(foamOpFamily(op) == 8 && foamOpOperation(op) >= 56 &&
                      foamOpOperation(op) <= 63))
                        return FoamOpSupport::Unsupported;
        }
        for (unsigned i = 0; i < descriptor->resultCount; ++i) {
                auto slot = descriptor->results[i];
                auto resolved = foamOpResolveSlot(op, slot);
                if (resolved.type == FOAM_NOp)
                        return FoamOpSupport::Unsupported;
                FoamScalarInfo scalar{};
                if (slot.scalar.code && foamScalarInfo(slot.scalar, scalar) &&
                    scalar.kind == FoamScalarKind::Flo && scalar.width == 128 &&
                    foamOpFamily(op) != 4 &&
                    !(foamOpFamily(op) == 8 && foamOpOperation(op) >= 56 &&
                      foamOpOperation(op) <= 63))
                        return FoamOpSupport::Unsupported;
        }
        unsigned f = foamOpFamily(op), w = 1u << foamOpWidth(op),
                 n = foamOpOperation(op);
        bool     supported = false;
        if (f == 1)
                supported = n <= 12 || n == 17 || n == 18 || n == 29 ||
                            n == 30 || (n >= 32 && n <= 38);
        if (f == 7)
                supported =
                        n <= 9 && foamOpWidth(op) == 6 && foamOpMode(op) == 0;
        if (f == 5)
                supported = n == 24 || (n >= 17 && n <= 20);
        if (f == 8)
                supported = n <= 1 || (n >= 2 && n <= 63);
        if (f == 2 || f == 3)
                supported = (n >= 16 && n <= 22) || n == 24 ||
                            (n >= 29 && n <= 32) ||
                            (f == 2 && (n == 25 || n == 26)) ||
                            (w >= 16 &&
                             (n <= 3 || (n >= 8 && n <= 12) || n == 27 ||
                              n == 28 || (f == 2 && (n == 4 || n == 5))));
        if (f == 4)
                supported = n <= 7 || (n >= 10 && n <= 12) || n == 16 ||
                            (n >= 17 && n <= 31) ||
                            ((w == 32 || w == 64) &&
                             (n == 36 || (n >= 47 && n <= 50))) ||
                            (n >= 51 && n <= 56) ||
                            (w == 16 &&
                             ((n == 8 || n == 9) || (n >= 32 && n <= 39) ||
                              (n >= 44 && n <= 50))) ||
                            (w == 128 &&
                             ((n <= 2) || (n == 8 || n == 9) ||
                              (n >= 32 && n <= 43) || (n >= 44 && n <= 50)));
        if (foamOpMode(op) == 2)
                supported =
                        ((f == 2 && w >= 16 && w <= 128 &&
                          (n == 0 || n == 1 || n == 2 || n == 4 || n == 5)) ||
                         (f == 3 && w >= 16 && w <= 128 &&
                          (n == 0 || n == 1 || n == 2)) ||
                         (f == 4 && w == 64 &&
                          (n == 24 || n == 26 || n == 28 || n == 30)));
        if (foamOpMode(op) == 3 &&
            !((f == 8 && n >= 56 && n <= 61) || (f == 4 && n >= 23 && n <= 31)))
                supported = false;
        return supported ? FoamOpSupport::Implemented
                         : FoamOpSupport::Unsupported;
}
#include "foamc_fint.hpp"
#include "foamc_adapter.h"
foamc_status
foamcScalarEvaluate(FoamOp op, const foamc_value *a, foamc_result &r)
{
        FoamOp base = foamChainBase(op);
        if (base != op)
                return foamcScalarEvaluate(base, a, r);
        if (foamScalarSupport(op, FoamOpBackend::Interpreter) !=
            FoamOpSupport::Implemented)
                return FOAMC_UNSUPPORTED;
        r = {};
        r.count = 1;
        unsigned f = foamOpFamily(op), w = 1u << foamOpWidth(op),
                 n = foamOpOperation(op), m = foamOpMode(op);
        if (f == 1 && (n == 37 || n == 38)) {
                FiBits1 carry;
                if (w == 128)
                        r.values[0].bits =
                                n == 37 ? foamc_b128_addcarry(
                                                  (FiBits1) a[0].bits.lo,
                                                  a[1].bits, a[2].bits, &carry)
                                        : foamc_b128_subborrow(
                                                  (FiBits1) a[0].bits.lo,
                                                  a[1].bits, a[2].bits, &carry);
                else {
                        foamc_word_pair result =
                                n == 37 ? foamc_bword_addcarry(
                                                  (FiBits1) a[0].bits.lo,
                                                  a[1].bits.lo, a[2].bits.lo, w)
                                        : foamc_bword_subborrow(
                                                  (FiBits1) a[0].bits.lo,
                                                  a[1].bits.lo, a[2].bits.lo,
                                                  w);
                        r.values[0].bits = foamc_make(result.low, 0);
                        carry = (FiBits1) result.high;
                }
                r.count = 2;
                r.values[1].bits = foamc_make(carry, 0);
                return FOAMC_OK;
        }
        if (f == 4 && m == 0 && (n == 55 || n == 56)) {
                if (n == 55) {
                        if (w == 32)
                                r.values[0].f32 = foamc_bits32_bitcast_float(
                                        (uint32_t) a[0].bits.lo);
                        else if (w == 64)
                                r.values[0].f64 = foamc_bits64_bitcast_float(
                                        a[0].bits.lo);
                        else
                                r.values[0].bits = a[0].bits;
                }
                else {
                        if (w == 32)
                                r.values[0].bits = foamc_make(
                                        foamc_float32_bitcast_bits(a[0].f32),
                                        0);
                        else if (w == 64)
                                r.values[0].bits = foamc_make(
                                        foamc_float64_bitcast_bits(a[0].f64),
                                        0);
                        else
                                r.values[0].bits = a[0].bits;
                }
                return FOAMC_OK;
        }
        if (f == 4 && m == 0 && n >= 51 && n <= 54) {
                if (n == 51) {
                        if (w == 32)
                                r.values[0].bits = foamc_make(
                                        foamc_Flo32ToFlo16(a[0].f32), 0);
                        else if (w == 64)
                                r.values[0].bits = foamc_make(
                                        foamc_Flo64ToFlo16(a[0].f64), 0);
                        else
                                r.values[0].bits = foamc_make(
                                        foamc_Flo128ToFlo16(a[0].bits), 0);
                }
                else if (n == 52)
                        r.values[0].f32 = foamc_Flo128ToFlo32(a[0].bits);
                else if (n == 53) {
                        if (w == 16)
                                r.values[0].f64 = foamc_Flo16ToFlo64(
                                        (FiBits16) a[0].bits.lo);
                        else
                                r.values[0].f64 =
                                        foamc_Flo128ToFlo64(a[0].bits);
                }
                else {
                        if (w == 16)
                                r.values[0].bits = foamc_Flo16ToFlo128(
                                        (FiBits16) a[0].bits.lo);
                        else if (w == 32)
                                r.values[0].bits =
                                        foamc_Flo32ToFlo128(a[0].f32);
                        else
                                r.values[0].bits =
                                        foamc_Flo64ToFlo128(a[0].f64);
                }
                return FOAMC_OK;
        }
        if ((f == 2 || f == 3) && (n == 29 || n == 30)) {
                if (w == 128) {
                        r.values[0].bits =
                                f == 2 ? (n == 29 ? foamc_make(
                                                            0,
                                                            UINT64_C(
                                                                    0x8000000000000000))
                                                  : foamc_make(
                                                            UINT64_MAX,
                                                            UINT64_C(
                                                                    0x7fffffffffffffff)))
                                       : (n == 29 ? foamc_make(0, 0)
                                                  : foamc_make(UINT64_MAX,
                                                               UINT64_MAX));
                }
                else {
                        uint64_t sign = UINT64_C(1) << (w - 1);
                        uint64_t raw = f == 2 ? (n == 29 ? sign : sign - 1)
                                              : (n == 29 ? 0 : (sign << 1) - 1);
                        r.values[0].bits =
                                foamc_normalize(foamc_make(raw, 0), w);
                }
                return FOAMC_OK;
        }
        if ((f == 2 || f == 3) && (n == 31 || n == 32)) {
                r.values[0].bits =
                        n == 31 ? foamc_make(0, 0) : foamc_make(1, 0);
                return FOAMC_OK;
        }
        if (f == 1 && (n == 29 || n == 30)) {
                uint64_t low = w == 128  ? UINT64_MAX
                               : w >= 64 ? (w == 64 ? UINT64_MAX : 0)
                                         : ((UINT64_C(1) << w) - 1);
                r.values[0].bits = n == 29 ? foamc_make(0, 0)
                                   : w == 128
                                           ? foamc_make(UINT64_MAX, UINT64_MAX)
                                           : foamc_make(low, 0);
                return FOAMC_OK;
        }
        if (f == 8 && n >= 56 && n <= 63) {
                unsigned         sourceWidth = n < 58 ? 32 : n < 60 ? 64 : 128;
                foamc_signedness sign = (n & 1) ? FOAMC_UNSIGNED : FOAMC_SIGNED;
                if (n == 62 || n == 63) {
                        sourceWidth = 16;
                        sign = n == 62 ? FOAMC_SIGNED : FOAMC_UNSIGNED;
                }
                foamc_rounding_mode rounding =
                        m == 3 ? (foamc_rounding_mode) a[1].bits.lo
                               : FOAMC_ROUND_NEAREST;
                foamc_conversion_policy policy =
                        m == 1 ? FOAMC_CONVERT_SATURATE : FOAMC_CONVERT_IEEE;
                if (w == 128) {
                        foamc_status status = foamc_integer_to_float128_bits(
                                a[0].bits, sourceWidth, sign,
                                &r.values[0].bits);
                        return status;
                }
                uint64_t     raw = 0;
                foamc_status s = foamc_integer_to_float_bits(
                        a[0].bits, sourceWidth, sign, w, rounding, policy,
                        &raw);
                if (s != FOAMC_OK)
                        return s;
                if (w == 32)
                        r.values[0].f32 =
                                foamc_bits32_bitcast_float((uint32_t) raw);
                else
                        r.values[0].f64 = foamc_bits64_bitcast_float(raw);
                return FOAMC_OK;
        }
        if (f == 4 && n == 23) {
                uint64_t input = w == 16 ? a[0].bits.lo
                                         : foamc_float64_bitcast_bits(a[0].f64),
                         raw = 0;
                foamc_rounding_mode rounding =
                        m == 3 ? (foamc_rounding_mode) a[1].bits.lo
                               : FOAMC_ROUND_NEAREST;
                foamc_conversion_policy policy =
                        m == 1 ? FOAMC_CONVERT_SATURATE : FOAMC_CONVERT_IEEE;
                foamc_status s = foamc_float_convert_bits(
                        input, w, 32, rounding, policy, &raw);
                if (s != FOAMC_OK)
                        return s;
                r.values[0].f32 = foamc_bits32_bitcast_float((uint32_t) raw);
                return FOAMC_OK;
        }
        if (f == 4 && n >= 24 && n <= 31) {
                static const unsigned widths[] = {16, 16, 32,  32,
                                                  64, 64, 128, 128};
                unsigned         targetWidth = widths[n - 24], sourceWidth = w;
                foamc_signedness sign =
                        ((n - 24) & 1) ? FOAMC_UNSIGNED : FOAMC_SIGNED;
                if (sourceWidth == 128)
                        return foamc_float128_to_integer_bits(
                                a[0].bits, targetWidth, sign,
                                &r.values[0].bits);
                uint64_t raw = sourceWidth == 32
                                       ? foamc_float32_bitcast_bits(a[0].f32)
                                       : foamc_float64_bitcast_bits(a[0].f64);
                if (m == 2 && w == 64 &&
                    (n == 24 || n == 26 || n == 28 || n == 30)) {
                        foamc_bits128 value = foamc_make(0, 0);
                        foamc_status  status = foamc_float_to_integer_bits(
                                raw, sourceWidth, targetWidth, sign,
                                FOAMC_ROUND_ZERO, FOAMC_CONVERT_IEEE, &value);
                        if (status != FOAMC_OK &&
                            status != FOAMC_CONVERSION_ERROR)
                                return status;
                        r.count = 2;
                        r.values[0].bits =
                                status == FOAMC_OK ? value : foamc_make(0, 0);
                        r.values[1].bits = foamc_make(status == FOAMC_OK, 0);
                        return FOAMC_OK;
                }
                foamc_rounding_mode rounding =
                        m == 3 ? (foamc_rounding_mode) a[1].bits.lo
                               : FOAMC_ROUND_ZERO;
                foamc_conversion_policy policy =
                        m == 1 ? FOAMC_CONVERT_SATURATE : FOAMC_CONVERT_IEEE;
                return foamc_float_to_integer_bits(raw, sourceWidth,
                                                   targetWidth, sign, rounding,
                                                   policy, &r.values[0].bits);
        }
        if (f == 2 && m == 2 && (n == 4 || n == 5)) {
                foamc_arithmetic_result result;
                foamc_status            status =
                        n == 4 ? foamc_integer_neg(a[0].bits, w, FOAMC_SIGNED,
                                                   FOAMC_CHECKED, &result)
                               : foamc_integer_abs(a[0].bits, w, FOAMC_SIGNED,
                                                   FOAMC_CHECKED, &result);
                if (status != FOAMC_OK)
                        return status;
                r.count = 2;
                r.values[0].bits = result.overflow
                                           ? foamc_make(0, 0)
                                           : foamc_normalize(result.value, w);
                r.values[1].bits = foamc_make(!result.overflow, 0);
                return FOAMC_OK;
        }
        if ((f == 2 || f == 3) && m == 2 && (n == 0 || n == 1 || n == 2)) {
                foamc_signedness sign = f == 2 ? FOAMC_SIGNED : FOAMC_UNSIGNED;
                foamc_arithmetic_result result;
                foamc_status            status =
                        n == 0 ? foamc_integer_add(a[0].bits, a[1].bits, w,
                                                   sign, FOAMC_CHECKED, &result)
                        : n == 1 ? foamc_integer_sub(a[0].bits, a[1].bits, w,
                                                     sign, FOAMC_CHECKED,
                                                     &result)
                                 : foamc_integer_mul(a[0].bits, a[1].bits, w,
                                                     sign, FOAMC_CHECKED,
                                                     &result);
                if (status != FOAMC_OK)
                        return status;
                r.count = 2;
                r.values[0].bits = result.overflow
                                           ? foamc_make(0, 0)
                                           : foamc_normalize(result.value, w);
                r.values[1].bits = foamc_make(!result.overflow, 0);
                return FOAMC_OK;
        }
        if ((f == 2 || f == 3) && w >= 16 && n >= 27 && n <= 28) {
                foamc_signedness sign = f == 2 ? FOAMC_SIGNED : FOAMC_UNSIGNED;
                r.values[0].bits =
                        n == 27 ? foamc_integer_mul2n(a[0].bits, a[1].bits.lo,
                                                      w)
                                : foamc_integer_quo2n(a[0].bits, a[1].bits.lo,
                                                      w, sign);
                return FOAMC_OK;
        }
        if (f == 1 && n >= 9 && n <= 12) {
                uint64_t      count = a[1].bits.lo;
                foamc_bits128 x = a[0].bits;
                if (n == 9)
                        r.values[0].bits = foamc_bits_shl_count(x, count, w);
                else if (n == 10)
                        r.values[0].bits = foamc_bits_shr_count(x, count, w);
                else if (n == 11)
                        r.values[0].bits = foamc_bits_rotl_count(x, count, w);
                else
                        r.values[0].bits = foamc_bits_rotr_count(x, count, w);
                return FOAMC_OK;
        }
        if (f == 7 && w == 64 && m == 0) {
                uint64_t               lo = 0, hi = 0;
                foamc_word_pair        p;
                foamc_word_div_result  dv;
                foamc_word_step_result ds;
                switch (n) {
                case 0:
                        p = foamc_word_addstep(a[1].bits.lo, a[2].bits.lo,
                                               a[0].bits.lo);
                        r.count = 2;
                        lo = p.low;
                        hi = p.high;
                        break;
                case 1:
                        p = foamc_word_substep(a[1].bits.lo, a[2].bits.lo,
                                               a[0].bits.lo);
                        r.count = 2;
                        lo = p.low;
                        hi = p.high;
                        break;
                case 2:
                        p = foamc_word_mul(a[0].bits.lo, a[1].bits.lo);
                        r.count = 2;
                        lo = p.low;
                        hi = p.high;
                        break;
                case 3:
                        p = foamc_word_muladd(a[1].bits.lo, a[2].bits.lo,
                                              a[3].bits.lo, a[0].bits.lo);
                        r.count = 2;
                        lo = p.low;
                        hi = p.high;
                        break;
                case 4:
                        p = foamc_word_mul(a[2].bits.lo, a[3].bits.lo);
                        {
                                foamc_word_pair d = foamc_word_substep(
                                        a[1].bits.lo, p.low, a[0].bits.lo);
                                r.count = 2;
                                lo = d.low;
                                hi = p.high + d.high;
                        }
                        break;
                case 5: {
                        foamc_status s = foamc_word_divstep(
                                a[1].bits.lo, a[0].bits.lo, a[2].bits.lo, &ds);
                        if (s != FOAMC_OK)
                                return s;
                        r.count = 2;
                        lo = ds.quotient;
                        hi = ds.remainder;
                } break;
                case 6: {
                        foamc_status s = foamc_word_divhilo(
                                a[1].bits.lo, a[0].bits.lo, a[2].bits.lo, &dv);
                        if (s != FOAMC_OK)
                                return s;
                        r.count = 3;
                        r.values[0].bits = foamc_make(dv.low, 0);
                        r.values[1].bits = foamc_make(dv.high, 0);
                        r.values[2].bits = foamc_make(dv.remainder, 0);
                        return FOAMC_OK;
                }
                case 7:
                case 8:
                case 9:
                        p = foamc_word_shift(a[1].bits.lo, a[0].bits.lo,
                                             a[2].bits.lo > 128
                                                     ? 128
                                                     : (unsigned) a[2].bits.lo,
                                             n == 7, n == 9);
                        r.count = 2;
                        lo = p.low;
                        hi = p.high;
                        break;
                default:
                        return FOAMC_UNSUPPORTED;
                }
                r.values[0].bits = foamc_make(lo, 0);
                r.values[1].bits = foamc_make(hi, 0);
                return FOAMC_OK;
        }
        if (f == 8 && m == 0 && n >= 2 && n <= 17) {
                unsigned source = 1u << (n < 10 ? n - 2 : n - 10);
                r.values[0].bits =
                        foamc_bits_extend(a[0].bits, source, w, n < 10);
                return FOAMC_OK;
        }
        if (f == 8 && m == 0 && n >= 18 && n <= 25) {
                r.values[0].bits = foamc_normalize(a[0].bits, w);
                return FOAMC_OK;
        }
        if (f == 8 && m == 0 && n >= 26 && n <= 49) {
                unsigned group = (n - 26) / 8, source = 1u << ((n - 26) % 8);
                r.values[0].bits =
                        foamc_bits_extend(a[0].bits, source, w, group == 0);
                return FOAMC_OK;
        }
        if (f == 8 && m == 0 && n >= 50 && n <= 55) {
                if (n == 50)
                        r.values[0].f32 =
                                foamc_Int16ToFlo32((FiBits16) a[0].bits.lo);
                else if (n == 51)
                        r.values[0].f32 =
                                foamc_Nat16ToFlo32((FiBits16) a[0].bits.lo);
                else if (n == 52)
                        r.values[0].f64 =
                                foamc_Int16ToFlo64((FiBits16) a[0].bits.lo);
                else if (n == 53)
                        r.values[0].f64 =
                                foamc_Nat16ToFlo64((FiBits16) a[0].bits.lo);
                else if (n == 54)
                        r.values[0].f64 =
                                foamc_Int32ToFlo64((FiBits32) a[0].bits.lo);
                else
                        r.values[0].f64 =
                                foamc_Nat32ToFlo64((FiBits32) a[0].bits.lo);
                return FOAMC_OK;
        }
        if ((f == 2 || f == 3) && w >= 16 && n >= 10 && n <= 12) {
                foamc_signedness sign = f == 2 ? FOAMC_SIGNED : FOAMC_UNSIGNED;
                if (n == 12)
                        return foamc_integer_mod(a[0].bits, a[1].bits, w, sign,
                                                 &r.values[0].bits);
                foamc_div_result d;
                foamc_status     status =
                        foamc_integer_div(a[0].bits, a[1].bits, w, sign, &d);
                if (status != FOAMC_OK)
                        return status;
                r.values[0].bits = n == 10 ? d.quotient : d.remainder;
                return FOAMC_OK;
        }
        if (f == 2 && w == 16 && n == 3) {
                foamc_i16_division d;
                auto status = foamc_i16_div((FiBits16) a[0].bits.lo,
                                            (FiBits16) a[1].bits.lo,
                                            FOAMC_SIGNED, &d);
                if (status != FOAMC_OK)
                        return status;
                r.count = 2;
                r.values[0].bits = foamc_make(d.quotient, 0);
                r.values[1].bits = foamc_make(d.remainder, 0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 16 && n == 10) {
                r.values[0].bits =
                        foamc_make(foamc_Int16_Quo((FiBits16) a[0].bits.lo,
                                                   (FiBits16) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 16 && n == 11) {
                r.values[0].bits =
                        foamc_make(foamc_Int16_Rem((FiBits16) a[0].bits.lo,
                                                   (FiBits16) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 16 && n == 12) {
                r.values[0].bits =
                        foamc_make(foamc_Int16_Mod((FiBits16) a[0].bits.lo,
                                                   (FiBits16) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 16 && n == 3) {
                foamc_i16_division d;
                auto status = foamc_i16_div((FiBits16) a[0].bits.lo,
                                            (FiBits16) a[1].bits.lo,
                                            FOAMC_UNSIGNED, &d);
                if (status != FOAMC_OK)
                        return status;
                r.count = 2;
                r.values[0].bits = foamc_make(d.quotient, 0);
                r.values[1].bits = foamc_make(d.remainder, 0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 16 && n == 10) {
                r.values[0].bits =
                        foamc_make(foamc_Nat16_Quo((FiBits16) a[0].bits.lo,
                                                   (FiBits16) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 16 && n == 11) {
                r.values[0].bits =
                        foamc_make(foamc_Nat16_Rem((FiBits16) a[0].bits.lo,
                                                   (FiBits16) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 16 && n == 12) {
                r.values[0].bits =
                        foamc_make(foamc_Nat16_Mod((FiBits16) a[0].bits.lo,
                                                   (FiBits16) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 32 && n == 3) {
                foamc_i32_division d;
                auto status = foamc_i32_div((FiBits32) a[0].bits.lo,
                                            (FiBits32) a[1].bits.lo,
                                            FOAMC_SIGNED, &d);
                if (status != FOAMC_OK)
                        return status;
                r.count = 2;
                r.values[0].bits = foamc_make(d.quotient, 0);
                r.values[1].bits = foamc_make(d.remainder, 0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 32 && n == 10) {
                r.values[0].bits =
                        foamc_make(foamc_Int32_Quo((FiBits32) a[0].bits.lo,
                                                   (FiBits32) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 32 && n == 11) {
                r.values[0].bits =
                        foamc_make(foamc_Int32_Rem((FiBits32) a[0].bits.lo,
                                                   (FiBits32) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 32 && n == 12) {
                r.values[0].bits =
                        foamc_make(foamc_Int32_Mod((FiBits32) a[0].bits.lo,
                                                   (FiBits32) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 64 && n == 3) {
                foamc_i64_division d;
                auto status = foamc_i64_div((FiBits64) a[0].bits.lo,
                                            (FiBits64) a[1].bits.lo,
                                            FOAMC_SIGNED, &d);
                if (status != FOAMC_OK)
                        return status;
                r.count = 2;
                r.values[0].bits = foamc_make(d.quotient, 0);
                r.values[1].bits = foamc_make(d.remainder, 0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 64 && n == 10) {
                r.values[0].bits =
                        foamc_make(foamc_Int64_Quo((FiBits64) a[0].bits.lo,
                                                   (FiBits64) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 64 && n == 11) {
                r.values[0].bits =
                        foamc_make(foamc_Int64_Rem((FiBits64) a[0].bits.lo,
                                                   (FiBits64) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 64 && n == 12) {
                r.values[0].bits =
                        foamc_make(foamc_Int64_Mod((FiBits64) a[0].bits.lo,
                                                   (FiBits64) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 2 && w == 128 && n == 3) {
                foamc_div_result d;
                auto status = foamc_integer_div(a[0].bits, a[1].bits, 128,
                                                FOAMC_SIGNED, &d);
                if (status != FOAMC_OK)
                        return status;
                r.count = 2;
                r.values[0].bits = d.quotient;
                r.values[1].bits = d.remainder;
                return FOAMC_OK;
        }
        if (f == 2 && w == 128 && n == 10) {
                r.values[0].bits = foamc_Int128_Quo(a[0].bits, a[1].bits);
                return FOAMC_OK;
        }
        if (f == 2 && w == 128 && n == 11) {
                r.values[0].bits = foamc_Int128_Rem(a[0].bits, a[1].bits);
                return FOAMC_OK;
        }
        if (f == 2 && w == 128 && n == 12) {
                r.values[0].bits = foamc_Int128_Mod(a[0].bits, a[1].bits);
                return FOAMC_OK;
        }
        if (f == 3 && w == 32 && n == 3) {
                foamc_i32_division d;
                auto status = foamc_i32_div((FiBits32) a[0].bits.lo,
                                            (FiBits32) a[1].bits.lo,
                                            FOAMC_UNSIGNED, &d);
                if (status != FOAMC_OK)
                        return status;
                r.count = 2;
                r.values[0].bits = foamc_make(d.quotient, 0);
                r.values[1].bits = foamc_make(d.remainder, 0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 32 && n == 10) {
                r.values[0].bits =
                        foamc_make(foamc_Nat32_Quo((FiBits32) a[0].bits.lo,
                                                   (FiBits32) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 32 && n == 11) {
                r.values[0].bits =
                        foamc_make(foamc_Nat32_Rem((FiBits32) a[0].bits.lo,
                                                   (FiBits32) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 32 && n == 12) {
                r.values[0].bits =
                        foamc_make(foamc_Nat32_Mod((FiBits32) a[0].bits.lo,
                                                   (FiBits32) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 64 && n == 3) {
                foamc_i64_division d;
                auto status = foamc_i64_div((FiBits64) a[0].bits.lo,
                                            (FiBits64) a[1].bits.lo,
                                            FOAMC_UNSIGNED, &d);
                if (status != FOAMC_OK)
                        return status;
                r.count = 2;
                r.values[0].bits = foamc_make(d.quotient, 0);
                r.values[1].bits = foamc_make(d.remainder, 0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 64 && n == 10) {
                r.values[0].bits =
                        foamc_make(foamc_Nat64_Quo((FiBits64) a[0].bits.lo,
                                                   (FiBits64) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 64 && n == 11) {
                r.values[0].bits =
                        foamc_make(foamc_Nat64_Rem((FiBits64) a[0].bits.lo,
                                                   (FiBits64) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 64 && n == 12) {
                r.values[0].bits =
                        foamc_make(foamc_Nat64_Mod((FiBits64) a[0].bits.lo,
                                                   (FiBits64) a[1].bits.lo),
                                   0);
                return FOAMC_OK;
        }
        if (f == 3 && w == 128 && n == 3) {
                foamc_div_result d;
                auto status = foamc_integer_div(a[0].bits, a[1].bits, 128,
                                                FOAMC_UNSIGNED, &d);
                if (status != FOAMC_OK)
                        return status;
                r.count = 2;
                r.values[0].bits = d.quotient;
                r.values[1].bits = d.remainder;
                return FOAMC_OK;
        }
        if (f == 3 && w == 128 && n == 10) {
                r.values[0].bits = foamc_Nat128_Quo(a[0].bits, a[1].bits);
                return FOAMC_OK;
        }
        if (f == 3 && w == 128 && n == 11) {
                r.values[0].bits = foamc_Nat128_Rem(a[0].bits, a[1].bits);
                return FOAMC_OK;
        }
        if (f == 3 && w == 128 && n == 12) {
                r.values[0].bits = foamc_Nat128_Mod(a[0].bits, a[1].bits);
                return FOAMC_OK;
        }
        if (f == 1)
                switch (w) {
                case 1:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_Not((FiBits1) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_And((FiBits1) a[0].bits.lo,
                                                        (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_Or((FiBits1) a[0].bits.lo,
                                                       (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 3:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_Xor((FiBits1) a[0].bits.lo,
                                                        (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_AndNot(
                                                (FiBits1) a[0].bits.lo,
                                                (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_OrNot(
                                                (FiBits1) a[0].bits.lo,
                                                (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 6:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_Nand(
                                                (FiBits1) a[0].bits.lo,
                                                (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 7:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_Nor((FiBits1) a[0].bits.lo,
                                                        (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_Xnor(
                                                (FiBits1) a[0].bits.lo,
                                                (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_EQ((FiBits1) a[0].bits.lo,
                                                       (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_NE((FiBits1) a[0].bits.lo,
                                                       (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 32:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_Compress(
                                                (FiBits1) a[0].bits.lo,
                                                (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 33:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_Expand(
                                                (FiBits1) a[0].bits.lo,
                                                (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 34:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits1_Reverse1(
                                                (FiBits1) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 2:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_Not((FiBits2) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_And((FiBits2) a[0].bits.lo,
                                                        (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_Or((FiBits2) a[0].bits.lo,
                                                       (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 3:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_Xor((FiBits2) a[0].bits.lo,
                                                        (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_AndNot(
                                                (FiBits2) a[0].bits.lo,
                                                (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_OrNot(
                                                (FiBits2) a[0].bits.lo,
                                                (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 6:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_Nand(
                                                (FiBits2) a[0].bits.lo,
                                                (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 7:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_Nor((FiBits2) a[0].bits.lo,
                                                        (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_Xnor(
                                                (FiBits2) a[0].bits.lo,
                                                (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_EQ((FiBits2) a[0].bits.lo,
                                                       (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_NE((FiBits2) a[0].bits.lo,
                                                       (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 32:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_Compress(
                                                (FiBits2) a[0].bits.lo,
                                                (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 33:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_Expand(
                                                (FiBits2) a[0].bits.lo,
                                                (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 34:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_Reverse1(
                                                (FiBits2) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 36:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits2_Concat(
                                                (FiBits1) a[0].bits.lo,
                                                (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 4:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_Not((FiBits4) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_And((FiBits4) a[0].bits.lo,
                                                        (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_Or((FiBits4) a[0].bits.lo,
                                                       (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 3:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_Xor((FiBits4) a[0].bits.lo,
                                                        (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_AndNot(
                                                (FiBits4) a[0].bits.lo,
                                                (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_OrNot(
                                                (FiBits4) a[0].bits.lo,
                                                (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 6:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_Nand(
                                                (FiBits4) a[0].bits.lo,
                                                (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 7:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_Nor((FiBits4) a[0].bits.lo,
                                                        (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_Xnor(
                                                (FiBits4) a[0].bits.lo,
                                                (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_EQ((FiBits4) a[0].bits.lo,
                                                       (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_NE((FiBits4) a[0].bits.lo,
                                                       (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 32:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_Compress(
                                                (FiBits4) a[0].bits.lo,
                                                (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 33:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_Expand(
                                                (FiBits4) a[0].bits.lo,
                                                (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 34:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_Reverse1(
                                                (FiBits4) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 36:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits4_Concat(
                                                (FiBits2) a[0].bits.lo,
                                                (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 8:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Not((FiBits8) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_And((FiBits8) a[0].bits.lo,
                                                        (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Or((FiBits8) a[0].bits.lo,
                                                       (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 3:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Xor((FiBits8) a[0].bits.lo,
                                                        (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_AndNot(
                                                (FiBits8) a[0].bits.lo,
                                                (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_OrNot(
                                                (FiBits8) a[0].bits.lo,
                                                (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 6:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Nand(
                                                (FiBits8) a[0].bits.lo,
                                                (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 7:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Nor((FiBits8) a[0].bits.lo,
                                                        (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Xnor(
                                                (FiBits8) a[0].bits.lo,
                                                (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_EQ((FiBits8) a[0].bits.lo,
                                                       (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_NE((FiBits8) a[0].bits.lo,
                                                       (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 32:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Compress(
                                                (FiBits8) a[0].bits.lo,
                                                (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 33:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Expand(
                                                (FiBits8) a[0].bits.lo,
                                                (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 34:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Reverse1(
                                                (FiBits8) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 35:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Reverse8(
                                                (FiBits8) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 36:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits8_Concat(
                                                (FiBits4) a[0].bits.lo,
                                                (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 16:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Not(
                                                (FiBits16) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_And(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Or(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 3:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Xor(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_AndNot(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_OrNot(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 6:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Nand(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 7:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Nor(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Xnor(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_EQ(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_NE(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 32:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Compress(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 33:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Expand(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 34:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Reverse1(
                                                (FiBits16) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 35:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Reverse8(
                                                (FiBits16) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 36:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits16_Concat(
                                                (FiBits8) a[0].bits.lo,
                                                (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 32:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Not(
                                                (FiBits32) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_And(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Or(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 3:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Xor(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_AndNot(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_OrNot(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 6:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Nand(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 7:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Nor(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Xnor(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_EQ(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_NE(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 32:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Compress(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 33:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Expand(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 34:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Reverse1(
                                                (FiBits32) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 35:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Reverse8(
                                                (FiBits32) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 36:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits32_Concat(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 64:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Not(
                                                (FiBits64) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_And(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Or(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 3:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Xor(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_AndNot(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_OrNot(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 6:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Nand(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 7:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Nor(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Xnor(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_EQ(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_NE(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 32:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Compress(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 33:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Expand(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 34:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Reverse1(
                                                (FiBits64) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 35:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Reverse8(
                                                (FiBits64) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 36:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits64_Concat(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 128:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_Bits128_Not(a[0].bits);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits =
                                        foamc_Bits128_And(a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits =
                                        foamc_Bits128_Or(a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 3:
                                r.values[0].bits =
                                        foamc_Bits128_Xor(a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_Bits128_AndNot(
                                        a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_Bits128_OrNot(
                                        a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 6:
                                r.values[0].bits = foamc_Bits128_Nand(
                                        a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 7:
                                r.values[0].bits =
                                        foamc_Bits128_Nor(a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_Bits128_Xnor(
                                        a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits128_EQ(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Bits128_NE(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 32:
                                r.values[0].bits = foamc_Bits128_Compress(
                                        a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 33:
                                r.values[0].bits = foamc_Bits128_Expand(
                                        a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 34:
                                r.values[0].bits =
                                        foamc_Bits128_Reverse1(a[0].bits);
                                return FOAMC_OK;
                        case 35:
                                r.values[0].bits =
                                        foamc_Bits128_Reverse8(a[0].bits);
                                return FOAMC_OK;
                        case 36:
                                r.values[0].bits = foamc_Bits128_Concat(
                                        (FiBits64) a[0].bits.lo,
                                        (FiBits64) a[1].bits.lo);
                                return FOAMC_OK;
                        }
                        break;
                }
        if (f == 2)
                switch (w) {
                case 1:
                        switch (n) {
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Int1_Cmp((FiBits1) a[0].bits.lo,
                                                       (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Int1_EQ((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Int1_NE((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Int1_LT((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Int1_LE((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Int1_GT((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Int1_GE((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Int1_IsZero(
                                                (FiBits1) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 25:
                                r.values[0].bits = foamc_make(
                                        foamc_Int1_IsNeg(
                                                (FiBits1) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 26:
                                r.values[0].bits = foamc_make(
                                        foamc_Int1_IsPos(
                                                (FiBits1) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 2:
                        switch (n) {
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Int2_Cmp((FiBits2) a[0].bits.lo,
                                                       (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Int2_EQ((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Int2_NE((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Int2_LT((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Int2_LE((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Int2_GT((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Int2_GE((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Int2_IsZero(
                                                (FiBits2) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 25:
                                r.values[0].bits = foamc_make(
                                        foamc_Int2_IsNeg(
                                                (FiBits2) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 26:
                                r.values[0].bits = foamc_make(
                                        foamc_Int2_IsPos(
                                                (FiBits2) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 4:
                        switch (n) {
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Int4_Cmp((FiBits4) a[0].bits.lo,
                                                       (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Int4_EQ((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Int4_NE((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Int4_LT((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Int4_LE((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Int4_GT((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Int4_GE((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Int4_IsZero(
                                                (FiBits4) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 25:
                                r.values[0].bits = foamc_make(
                                        foamc_Int4_IsNeg(
                                                (FiBits4) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 26:
                                r.values[0].bits = foamc_make(
                                        foamc_Int4_IsPos(
                                                (FiBits4) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 8:
                        switch (n) {
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Int8_Cmp((FiBits8) a[0].bits.lo,
                                                       (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Int8_EQ((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Int8_NE((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Int8_LT((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Int8_LE((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Int8_GT((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Int8_GE((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Int8_IsZero(
                                                (FiBits8) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 25:
                                r.values[0].bits = foamc_make(
                                        foamc_Int8_IsNeg(
                                                (FiBits8) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 26:
                                r.values[0].bits = foamc_make(
                                        foamc_Int8_IsPos(
                                                (FiBits8) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 16:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int16_AddSat(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)
                                           : foamc_Int16_Add(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int16_SubSat(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)
                                           : foamc_Int16_Sub(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int16_MulSat(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)
                                           : foamc_Int16_Mul(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_Min(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 9:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_Max(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int16_NegSat(
                                                     (FiBits16) a[0].bits.lo)
                                           : foamc_Int16_Neg(
                                                     (FiBits16) a[0].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int16_AbsSat(
                                                     (FiBits16) a[0].bits.lo)
                                           : foamc_Int16_Abs(
                                                     (FiBits16) a[0].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_Cmp(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_EQ((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_NE((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_LT((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_LE((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_GT((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_GE((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_IsZero(
                                                (FiBits16) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 25:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_IsNeg(
                                                (FiBits16) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 26:
                                r.values[0].bits = foamc_make(
                                        foamc_Int16_IsPos(
                                                (FiBits16) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 32:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int32_AddSat(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)
                                           : foamc_Int32_Add(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int32_SubSat(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)
                                           : foamc_Int32_Sub(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int32_MulSat(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)
                                           : foamc_Int32_Mul(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_Min(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 9:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_Max(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_Cmp(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_EQ((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_NE((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_LT((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_LE((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_GT((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_GE((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_IsZero(
                                                (FiBits32) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int32_NegSat(
                                                     (FiBits32) a[0].bits.lo)
                                           : foamc_Int32_Neg(
                                                     (FiBits32) a[0].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int32_AbsSat(
                                                     (FiBits32) a[0].bits.lo)
                                           : foamc_Int32_Abs(
                                                     (FiBits32) a[0].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 25:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_IsNeg(
                                                (FiBits32) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 26:
                                r.values[0].bits = foamc_make(
                                        foamc_Int32_IsPos(
                                                (FiBits32) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 64:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int64_AddSat(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)
                                           : foamc_Int64_Add(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int64_SubSat(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)
                                           : foamc_Int64_Sub(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int64_MulSat(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)
                                           : foamc_Int64_Mul(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_Min(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 9:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_Max(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_Cmp(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_EQ((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_NE((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_LT((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_LE((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_GT((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_GE((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_IsZero(
                                                (FiBits64) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int64_NegSat(
                                                     (FiBits64) a[0].bits.lo)
                                           : foamc_Int64_Neg(
                                                     (FiBits64) a[0].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Int64_AbsSat(
                                                     (FiBits64) a[0].bits.lo)
                                           : foamc_Int64_Abs(
                                                     (FiBits64) a[0].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 25:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_IsNeg(
                                                (FiBits64) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 26:
                                r.values[0].bits = foamc_make(
                                        foamc_Int64_IsPos(
                                                (FiBits64) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 128:
                        switch (n) {
                        case 0:
                                r.values[0].bits =
                                        (m ? foamc_Int128_AddSat(a[0].bits,
                                                                 a[1].bits)
                                           : foamc_Int128_Add(a[0].bits,
                                                              a[1].bits));
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits =
                                        (m ? foamc_Int128_SubSat(a[0].bits,
                                                                 a[1].bits)
                                           : foamc_Int128_Sub(a[0].bits,
                                                              a[1].bits));
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits =
                                        (m ? foamc_Int128_MulSat(a[0].bits,
                                                                 a[1].bits)
                                           : foamc_Int128_Mul(a[0].bits,
                                                              a[1].bits));
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits =
                                        foamc_Int128_Min(a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 9:
                                r.values[0].bits =
                                        foamc_Int128_Max(a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Int128_Cmp(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Int128_EQ(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Int128_NE(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Int128_LT(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Int128_LE(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Int128_GT(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Int128_GE(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Int128_IsZero(a[0].bits), 0);
                                return FOAMC_OK;
                        case 4:
                                r.values[0].bits =
                                        (m ? foamc_Int128_NegSat(a[0].bits)
                                           : foamc_Int128_Neg(a[0].bits));
                                return FOAMC_OK;
                        case 5:
                                r.values[0].bits =
                                        (m ? foamc_Int128_AbsSat(a[0].bits)
                                           : foamc_Int128_Abs(a[0].bits));
                                return FOAMC_OK;
                        case 25:
                                r.values[0].bits = foamc_make(
                                        foamc_Int128_IsNeg(a[0].bits), 0);
                                return FOAMC_OK;
                        case 26:
                                r.values[0].bits = foamc_make(
                                        foamc_Int128_IsPos(a[0].bits), 0);
                                return FOAMC_OK;
                        }
                        break;
                }
        if (f == 3)
                switch (w) {
                case 1:
                        switch (n) {
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat1_Cmp((FiBits1) a[0].bits.lo,
                                                       (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat1_EQ((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat1_NE((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat1_LT((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat1_LE((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat1_GT((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat1_GE((FiBits1) a[0].bits.lo,
                                                      (FiBits1) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat1_IsZero(
                                                (FiBits1) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 2:
                        switch (n) {
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat2_Cmp((FiBits2) a[0].bits.lo,
                                                       (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat2_EQ((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat2_NE((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat2_LT((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat2_LE((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat2_GT((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat2_GE((FiBits2) a[0].bits.lo,
                                                      (FiBits2) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat2_IsZero(
                                                (FiBits2) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 4:
                        switch (n) {
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat4_Cmp((FiBits4) a[0].bits.lo,
                                                       (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat4_EQ((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat4_NE((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat4_LT((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat4_LE((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat4_GT((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat4_GE((FiBits4) a[0].bits.lo,
                                                      (FiBits4) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat4_IsZero(
                                                (FiBits4) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 8:
                        switch (n) {
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat8_Cmp((FiBits8) a[0].bits.lo,
                                                       (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat8_EQ((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat8_NE((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat8_LT((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat8_LE((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat8_GT((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat8_GE((FiBits8) a[0].bits.lo,
                                                      (FiBits8) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat8_IsZero(
                                                (FiBits8) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 16:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Nat16_AddSat(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)
                                           : foamc_Nat16_Add(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Nat16_SubSat(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)
                                           : foamc_Nat16_Sub(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Nat16_MulSat(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)
                                           : foamc_Nat16_Mul(
                                                     (FiBits16) a[0].bits.lo,
                                                     (FiBits16) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat16_Min(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 9:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat16_Max(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat16_Cmp(
                                                (FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat16_EQ((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat16_NE((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat16_LT((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat16_LE((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat16_GT((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat16_GE((FiBits16) a[0].bits.lo,
                                                       (FiBits16) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat16_IsZero(
                                                (FiBits16) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 32:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Nat32_AddSat(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)
                                           : foamc_Nat32_Add(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Nat32_SubSat(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)
                                           : foamc_Nat32_Sub(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Nat32_MulSat(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)
                                           : foamc_Nat32_Mul(
                                                     (FiBits32) a[0].bits.lo,
                                                     (FiBits32) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat32_Min(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 9:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat32_Max(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat32_Cmp(
                                                (FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat32_EQ((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat32_NE((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat32_LT((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat32_LE((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat32_GT((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat32_GE((FiBits32) a[0].bits.lo,
                                                       (FiBits32) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat32_IsZero(
                                                (FiBits32) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 64:
                        switch (n) {
                        case 0:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Nat64_AddSat(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)
                                           : foamc_Nat64_Add(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Nat64_SubSat(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)
                                           : foamc_Nat64_Sub(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits = foamc_make(
                                        (m ? foamc_Nat64_MulSat(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)
                                           : foamc_Nat64_Mul(
                                                     (FiBits64) a[0].bits.lo,
                                                     (FiBits64) a[1].bits.lo)),
                                        0);
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat64_Min(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 9:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat64_Max(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat64_Cmp(
                                                (FiBits64) a[0].bits.lo,
                                                (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat64_EQ((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat64_NE((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat64_LT((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat64_LE((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat64_GT((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat64_GE((FiBits64) a[0].bits.lo,
                                                       (FiBits64) a[1].bits.lo),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat64_IsZero(
                                                (FiBits64) a[0].bits.lo),
                                        0);
                                return FOAMC_OK;
                        }
                        break;
                case 128:
                        switch (n) {
                        case 0:
                                r.values[0].bits =
                                        (m ? foamc_Nat128_AddSat(a[0].bits,
                                                                 a[1].bits)
                                           : foamc_Nat128_Add(a[0].bits,
                                                              a[1].bits));
                                return FOAMC_OK;
                        case 1:
                                r.values[0].bits =
                                        (m ? foamc_Nat128_SubSat(a[0].bits,
                                                                 a[1].bits)
                                           : foamc_Nat128_Sub(a[0].bits,
                                                              a[1].bits));
                                return FOAMC_OK;
                        case 2:
                                r.values[0].bits =
                                        (m ? foamc_Nat128_MulSat(a[0].bits,
                                                                 a[1].bits)
                                           : foamc_Nat128_Mul(a[0].bits,
                                                              a[1].bits));
                                return FOAMC_OK;
                        case 8:
                                r.values[0].bits =
                                        foamc_Nat128_Min(a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 9:
                                r.values[0].bits =
                                        foamc_Nat128_Max(a[0].bits, a[1].bits);
                                return FOAMC_OK;
                        case 16:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat128_Cmp(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 17:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat128_EQ(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 18:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat128_NE(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 19:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat128_LT(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 20:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat128_LE(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 21:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat128_GT(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 22:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat128_GE(a[0].bits, a[1].bits),
                                        0);
                                return FOAMC_OK;
                        case 24:
                                r.values[0].bits = foamc_make(
                                        foamc_Nat128_IsZero(a[0].bits), 0);
                                return FOAMC_OK;
                        }
                        break;
                }
        if (f == 4 && w == 16)
                switch (n) {
                case 0:
                        r.values[0].bits = foamc_make(
                                foamc_f16_add((uint16_t) a[0].bits.lo,
                                              (uint16_t) a[1].bits.lo),
                                0);
                        return FOAMC_OK;
                case 1:
                        r.values[0].bits = foamc_make(
                                foamc_f16_sub((uint16_t) a[0].bits.lo,
                                              (uint16_t) a[1].bits.lo),
                                0);
                        return FOAMC_OK;
                case 2:
                        r.values[0].bits = foamc_make(
                                foamc_f16_mul((uint16_t) a[0].bits.lo,
                                              (uint16_t) a[1].bits.lo),
                                0);
                        return FOAMC_OK;
                case 3:
                        r.values[0].bits = foamc_make(
                                foamc_f16_div((uint16_t) a[0].bits.lo,
                                              (uint16_t) a[1].bits.lo),
                                0);
                        return FOAMC_OK;
                case 4:
                        r.values[0].bits = foamc_make(
                                foamc_f16_neg((uint16_t) a[0].bits.lo), 0);
                        return FOAMC_OK;
                case 5:
                        r.values[0].bits = foamc_make(
                                foamc_f16_abs((uint16_t) a[0].bits.lo), 0);
                        return FOAMC_OK;
                case 7:
                        r.values[0].bits = foamc_make(
                                foamc_f16_sqrt((uint16_t) a[0].bits.lo), 0);
                        return FOAMC_OK;
                case 8:
                        r.values[0].bits = foamc_make(
                                foamc_f16_next((uint16_t) a[0].bits.lo), 0);
                        return FOAMC_OK;
                case 9:
                        r.values[0].bits = foamc_make(
                                foamc_f16_prev((uint16_t) a[0].bits.lo), 0);
                        return FOAMC_OK;
                case 10:
                        r.values[0].bits = foamc_make(
                                foamc_Flo16_Min((FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                0);
                        return FOAMC_OK;
                case 11:
                        r.values[0].bits = foamc_make(
                                foamc_Flo16_Max((FiBits16) a[0].bits.lo,
                                                (FiBits16) a[1].bits.lo),
                                0);
                        return FOAMC_OK;
                case 12:
                        r.values[0].bits =
                                foamc_make((uint64_t) foamc_Flo16_Classify(
                                                   (FiBits16) a[0].bits.lo),
                                           0);
                        return FOAMC_OK;
                case 16: {
                        int unordered = 0,
                            c = foamc_f16_cmp((uint16_t) a[0].bits.lo,
                                              (uint16_t) a[1].bits.lo,
                                              &unordered);
                        r.values[0].bits = foamc_make((uint64_t) (long) c, 0);
                        return FOAMC_OK;
                }
                case 17:
                case 18:
                case 19:
                case 20:
                case 21:
                case 22: {
                        int unordered = 0,
                            c = foamc_f16_cmp((uint16_t) a[0].bits.lo,
                                              (uint16_t) a[1].bits.lo,
                                              &unordered),
                            v = 0;
                        if (n == 17)
                                v = !unordered && c == 0;
                        else if (n == 18)
                                v = unordered || c != 0;
                        else if (n == 19)
                                v = !unordered && c < 0;
                        else if (n == 20)
                                v = !unordered && c <= 0;
                        else if (n == 21)
                                v = !unordered && c > 0;
                        else
                                v = !unordered && c >= 0;
                        r.values[0].bits = foamc_make((uint64_t) v, 0);
                        return FOAMC_OK;
                }
                case 32:
                        r.values[0].bits = foamc_make(0, 0);
                        return FOAMC_OK;
                case 33:
                        r.values[0].bits = foamc_make(UINT16_C(0x3c00), 0);
                        return FOAMC_OK;
                case 34:
                        r.values[0].bits = foamc_make(UINT16_C(0x8000), 0);
                        return FOAMC_OK;
                case 35:
                        r.values[0].bits = foamc_make(UINT16_C(0xbc00), 0);
                        return FOAMC_OK;
                case 36:
                        r.values[0].bits = foamc_make(foamc_f16_min_val(), 0);
                        return FOAMC_OK;
                case 37:
                        r.values[0].bits = foamc_make(foamc_f16_max_val(), 0);
                        return FOAMC_OK;
                case 38:
                        r.values[0].bits = foamc_make(foamc_f16_eps(), 0);
                        return FOAMC_OK;
                case 39:
                        r.values[0].bits = foamc_make(foamc_f16_min_norm(), 0);
                        return FOAMC_OK;
                case 44:
                        r.values[0].bits = foamc_make(
                                foamc_f16_zero((uint16_t) a[0].bits.lo), 0);
                        return FOAMC_OK;
                case 45:
                        r.values[0].bits = foamc_make(
                                foamc_f16_is_negative((uint16_t) a[0].bits.lo),
                                0);
                        return FOAMC_OK;
                case 46:
                        r.values[0].bits = foamc_make(
                                foamc_f16_is_positive((uint16_t) a[0].bits.lo),
                                0);
                        return FOAMC_OK;
                case 47:
                        r.values[0].bits = foamc_make(
                                foamc_f16_is_finite((uint16_t) a[0].bits.lo),
                                0);
                        return FOAMC_OK;
                case 48:
                        r.values[0].bits = foamc_make(
                                foamc_f16_inf((uint16_t) a[0].bits.lo), 0);
                        return FOAMC_OK;
                case 49:
                        r.values[0].bits = foamc_make(
                                foamc_f16_nan((uint16_t) a[0].bits.lo), 0);
                        return FOAMC_OK;
                case 50:
                        r.values[0].bits = foamc_make(
                                foamc_f16_signbit((uint16_t) a[0].bits.lo), 0);
                        return FOAMC_OK;
                }
        if (f == 4 && w == 32)
                switch (n) {
                case 0:
                        r.values[0].f32 = foamc_Flo32_Add(a[0].f32, a[1].f32);
                        return FOAMC_OK;
                case 1:
                        r.values[0].f32 = foamc_Flo32_Sub(a[0].f32, a[1].f32);
                        return FOAMC_OK;
                case 2:
                        r.values[0].f32 = foamc_Flo32_Mul(a[0].f32, a[1].f32);
                        return FOAMC_OK;
                case 3:
                        r.values[0].f32 = foamc_Flo32_Div(a[0].f32, a[1].f32);
                        return FOAMC_OK;
                case 4:
                        r.values[0].f32 = foamc_Flo32_Neg(a[0].f32);
                        return FOAMC_OK;
                case 5:
                        r.values[0].f32 = foamc_Flo32_Abs(a[0].f32);
                        return FOAMC_OK;
                case 6:
                        r.values[0].f32 = foamc_Flo32_MulAdd(a[0].f32, a[1].f32,
                                                             a[2].f32);
                        return FOAMC_OK;
                case 7:
                        r.values[0].f32 = foamc_Flo32_Sqrt(a[0].f32);
                        return FOAMC_OK;
                case 10:
                        r.values[0].f32 = foamc_Flo32_Min(a[0].f32, a[1].f32);
                        return FOAMC_OK;
                case 11:
                        r.values[0].f32 = foamc_Flo32_Max(a[0].f32, a[1].f32);
                        return FOAMC_OK;
                case 12:
                        r.values[0].bits = foamc_make(
                                (uint64_t) foamc_Flo32_Classify(a[0].f32), 0);
                        return FOAMC_OK;
                case 36:
                        r.values[0].f32 = -FLT_MAX;
                        return FOAMC_OK;
                case 47:
                        r.values[0].bits =
                                foamc_make(std::isfinite(a[0].f32), 0);
                        return FOAMC_OK;
                case 48:
                        r.values[0].bits = foamc_make(std::isinf(a[0].f32), 0);
                        return FOAMC_OK;
                case 49:
                        r.values[0].bits = foamc_make(std::isnan(a[0].f32), 0);
                        return FOAMC_OK;
                case 50:
                        r.values[0].bits =
                                foamc_make(std::signbit(a[0].f32), 0);
                        return FOAMC_OK;
                case 16:
                        r.values[0].bits =
                                foamc_make((uint64_t) (long) foamc_Flo32_Cmp(
                                                   a[0].f32, a[1].f32),
                                           0);
                        return FOAMC_OK;
                case 17:
                        r.values[0].bits = foamc_make(
                                foamc_Flo32_EQ(a[0].f32, a[1].f32), 0);
                        return FOAMC_OK;
                case 18:
                        r.values[0].bits = foamc_make(
                                foamc_Flo32_NE(a[0].f32, a[1].f32), 0);
                        return FOAMC_OK;
                case 19:
                        r.values[0].bits = foamc_make(
                                foamc_Flo32_LT(a[0].f32, a[1].f32), 0);
                        return FOAMC_OK;
                case 20:
                        r.values[0].bits = foamc_make(
                                foamc_Flo32_LE(a[0].f32, a[1].f32), 0);
                        return FOAMC_OK;
                case 21:
                        r.values[0].bits = foamc_make(
                                foamc_Flo32_GT(a[0].f32, a[1].f32), 0);
                        return FOAMC_OK;
                case 22:
                        r.values[0].bits = foamc_make(
                                foamc_Flo32_GE(a[0].f32, a[1].f32), 0);
                        return FOAMC_OK;
                }
        if (f == 4 && w == 64)
                switch (n) {
                case 0:
                        r.values[0].f64 = foamc_Flo64_Add(a[0].f64, a[1].f64);
                        return FOAMC_OK;
                case 1:
                        r.values[0].f64 = foamc_Flo64_Sub(a[0].f64, a[1].f64);
                        return FOAMC_OK;
                case 2:
                        r.values[0].f64 = foamc_Flo64_Mul(a[0].f64, a[1].f64);
                        return FOAMC_OK;
                case 3:
                        r.values[0].f64 = foamc_Flo64_Div(a[0].f64, a[1].f64);
                        return FOAMC_OK;
                case 4:
                        r.values[0].f64 = foamc_Flo64_Neg(a[0].f64);
                        return FOAMC_OK;
                case 5:
                        r.values[0].f64 = foamc_Flo64_Abs(a[0].f64);
                        return FOAMC_OK;
                case 6:
                        r.values[0].f64 = foamc_Flo64_MulAdd(a[0].f64, a[1].f64,
                                                             a[2].f64);
                        return FOAMC_OK;
                case 7:
                        r.values[0].f64 = foamc_Flo64_Sqrt(a[0].f64);
                        return FOAMC_OK;
                case 10:
                        r.values[0].f64 = foamc_Flo64_Min(a[0].f64, a[1].f64);
                        return FOAMC_OK;
                case 11:
                        r.values[0].f64 = foamc_Flo64_Max(a[0].f64, a[1].f64);
                        return FOAMC_OK;
                case 12:
                        r.values[0].bits = foamc_make(
                                (uint64_t) foamc_Flo64_Classify(a[0].f64), 0);
                        return FOAMC_OK;
                case 36:
                        r.values[0].f64 = -DBL_MAX;
                        return FOAMC_OK;
                case 47:
                        r.values[0].bits =
                                foamc_make(std::isfinite(a[0].f64), 0);
                        return FOAMC_OK;
                case 48:
                        r.values[0].bits = foamc_make(std::isinf(a[0].f64), 0);
                        return FOAMC_OK;
                case 49:
                        r.values[0].bits = foamc_make(std::isnan(a[0].f64), 0);
                        return FOAMC_OK;
                case 50:
                        r.values[0].bits =
                                foamc_make(std::signbit(a[0].f64), 0);
                        return FOAMC_OK;
                case 16:
                        r.values[0].bits =
                                foamc_make((uint64_t) (long) foamc_Flo64_Cmp(
                                                   a[0].f64, a[1].f64),
                                           0);
                        return FOAMC_OK;
                case 17:
                        r.values[0].bits = foamc_make(
                                foamc_Flo64_EQ(a[0].f64, a[1].f64), 0);
                        return FOAMC_OK;
                case 18:
                        r.values[0].bits = foamc_make(
                                foamc_Flo64_NE(a[0].f64, a[1].f64), 0);
                        return FOAMC_OK;
                case 19:
                        r.values[0].bits = foamc_make(
                                foamc_Flo64_LT(a[0].f64, a[1].f64), 0);
                        return FOAMC_OK;
                case 20:
                        r.values[0].bits = foamc_make(
                                foamc_Flo64_LE(a[0].f64, a[1].f64), 0);
                        return FOAMC_OK;
                case 21:
                        r.values[0].bits = foamc_make(
                                foamc_Flo64_GT(a[0].f64, a[1].f64), 0);
                        return FOAMC_OK;
                case 22:
                        r.values[0].bits = foamc_make(
                                foamc_Flo64_GE(a[0].f64, a[1].f64), 0);
                        return FOAMC_OK;
                }
        if (f == 4 && w == 128)
                switch (n) {
                case 0:
                        r.values[0].bits = foamc_f128_add(a[0].bits, a[1].bits);
                        return FOAMC_OK;
                case 1:
                        r.values[0].bits = foamc_f128_sub(a[0].bits, a[1].bits);
                        return FOAMC_OK;
                case 2:
                        r.values[0].bits = foamc_f128_mul(a[0].bits, a[1].bits);
                        return FOAMC_OK;
                case 3:
                        r.values[0].bits = foamc_f128_div(a[0].bits, a[1].bits);
                        return FOAMC_OK;
                case 7:
                        r.values[0].bits = foamc_f128_sqrt(a[0].bits);
                        return FOAMC_OK;
                case 4:
                        r.values[0].bits = foamc_f128_neg(a[0].bits);
                        return FOAMC_OK;
                case 5:
                        r.values[0].bits = foamc_f128_abs(a[0].bits);
                        return FOAMC_OK;
                case 8:
                        r.values[0].bits = foamc_f128_next(a[0].bits);
                        return FOAMC_OK;
                case 9:
                        r.values[0].bits = foamc_f128_prev(a[0].bits);
                        return FOAMC_OK;
                case 10:
                        r.values[0].bits =
                                foamc_Flo128_Min(a[0].bits, a[1].bits);
                        return FOAMC_OK;
                case 11:
                        r.values[0].bits =
                                foamc_Flo128_Max(a[0].bits, a[1].bits);
                        return FOAMC_OK;
                case 12:
                        r.values[0].bits = foamc_make(
                                (uint64_t) foamc_Flo128_Classify(a[0].bits), 0);
                        return FOAMC_OK;
                case 16:
                        r.values[0].bits =
                                foamc_make((uint64_t) (long) foamc_f128_cmp(
                                                   a[0].bits, a[1].bits),
                                           0);
                        return FOAMC_OK;
                case 17:
                        r.values[0].bits = foamc_make(
                                foamc_f128_eq(a[0].bits, a[1].bits), 0);
                        return FOAMC_OK;
                case 18:
                        r.values[0].bits = foamc_make(
                                foamc_f128_ne(a[0].bits, a[1].bits), 0);
                        return FOAMC_OK;
                case 19:
                        r.values[0].bits = foamc_make(
                                foamc_f128_lt(a[0].bits, a[1].bits), 0);
                        return FOAMC_OK;
                case 20:
                        r.values[0].bits = foamc_make(
                                foamc_f128_le(a[0].bits, a[1].bits), 0);
                        return FOAMC_OK;
                case 21:
                        r.values[0].bits = foamc_make(
                                foamc_f128_gt(a[0].bits, a[1].bits), 0);
                        return FOAMC_OK;
                case 22:
                        r.values[0].bits = foamc_make(
                                foamc_f128_ge(a[0].bits, a[1].bits), 0);
                        return FOAMC_OK;
                case 44:
                        r.values[0].bits =
                                foamc_make(foamc_f128_is_zero(a[0].bits), 0);
                        return FOAMC_OK;
                case 45:
                        r.values[0].bits = foamc_make(
                                foamc_f128_is_negative(a[0].bits), 0);
                        return FOAMC_OK;
                case 46:
                        r.values[0].bits = foamc_make(
                                foamc_f128_is_positive(a[0].bits), 0);
                        return FOAMC_OK;
                case 47:
                        r.values[0].bits =
                                foamc_make(foamc_f128_is_finite(a[0].bits), 0);
                        return FOAMC_OK;
                case 48:
                        r.values[0].bits =
                                foamc_make(foamc_f128_is_inf(a[0].bits), 0);
                        return FOAMC_OK;
                case 49:
                        r.values[0].bits =
                                foamc_make(foamc_f128_is_nan(a[0].bits), 0);
                        return FOAMC_OK;
                case 50:
                        r.values[0].bits =
                                foamc_make(foamc_f128_sign(a[0].bits), 0);
                        return FOAMC_OK;
                case 32:
                        r.values[0].bits = foamc_Flo128_Zero();
                        return FOAMC_OK;
                case 33:
                        r.values[0].bits = foamc_Flo128_One();
                        return FOAMC_OK;
                case 34:
                        r.values[0].bits = foamc_Flo128_NegZero();
                        return FOAMC_OK;
                case 35:
                        r.values[0].bits = foamc_Flo128_NegOne();
                        return FOAMC_OK;
                case 36:
                        r.values[0].bits = foamc_Flo128_MinVal();
                        return FOAMC_OK;
                case 37:
                        r.values[0].bits = foamc_Flo128_MaxVal();
                        return FOAMC_OK;
                case 38:
                        r.values[0].bits = foamc_Flo128_Eps();
                        return FOAMC_OK;
                case 39:
                        r.values[0].bits = foamc_Flo128_MinNorm();
                        return FOAMC_OK;
                case 40:
                        r.values[0].bits = foamc_Flo128_MinSub();
                        return FOAMC_OK;
                case 41:
                        r.values[0].bits = foamc_Flo128_PosInf();
                        return FOAMC_OK;
                case 42:
                        r.values[0].bits = foamc_Flo128_NegInf();
                        return FOAMC_OK;
                case 43:
                        r.values[0].bits = foamc_Flo128_QNaN();
                        return FOAMC_OK;
                }
        if (f == 5)
                switch (n) {
                case 24:
                        r.values[0].bits = foamc_make(
                                foamc_Char32_Valid((FiBits32) a[0].bits.lo), 0);
                        return FOAMC_OK;
                case 17:
                        r.values[0].bits = foamc_make(
                                foamc_Char32_EQ((FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                0);
                        return FOAMC_OK;
                case 18:
                        r.values[0].bits = foamc_make(
                                foamc_Char32_NE((FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                0);
                        return FOAMC_OK;
                case 19:
                        r.values[0].bits = foamc_make(
                                foamc_Char32_LT((FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                0);
                        return FOAMC_OK;
                case 20:
                        r.values[0].bits = foamc_make(
                                foamc_Char32_LE((FiBits32) a[0].bits.lo,
                                                (FiBits32) a[1].bits.lo),
                                0);
                        return FOAMC_OK;
                }
        if (f == 8)
                switch (w) {
                case 1:
                        r.values[0].bits = foamc_make(
                                (n == 0 ? foamc_Convert1_IntToNatSat(
                                                  (FiBits1) a[0].bits.lo)
                                        : foamc_Convert1_NatToIntSat(
                                                  (FiBits1) a[0].bits.lo)),
                                0);
                        return FOAMC_OK;
                case 2:
                        r.values[0].bits = foamc_make(
                                (n == 0 ? foamc_Convert2_IntToNatSat(
                                                  (FiBits2) a[0].bits.lo)
                                        : foamc_Convert2_NatToIntSat(
                                                  (FiBits2) a[0].bits.lo)),
                                0);
                        return FOAMC_OK;
                case 4:
                        r.values[0].bits = foamc_make(
                                (n == 0 ? foamc_Convert4_IntToNatSat(
                                                  (FiBits4) a[0].bits.lo)
                                        : foamc_Convert4_NatToIntSat(
                                                  (FiBits4) a[0].bits.lo)),
                                0);
                        return FOAMC_OK;
                case 8:
                        r.values[0].bits = foamc_make(
                                (n == 0 ? foamc_Convert8_IntToNatSat(
                                                  (FiBits8) a[0].bits.lo)
                                        : foamc_Convert8_NatToIntSat(
                                                  (FiBits8) a[0].bits.lo)),
                                0);
                        return FOAMC_OK;
                case 16:
                        r.values[0].bits = foamc_make(
                                (n == 0 ? foamc_Convert16_IntToNatSat(
                                                  (FiBits16) a[0].bits.lo)
                                        : foamc_Convert16_NatToIntSat(
                                                  (FiBits16) a[0].bits.lo)),
                                0);
                        return FOAMC_OK;
                case 32:
                        r.values[0].bits = foamc_make(
                                (n == 0 ? foamc_Convert32_IntToNatSat(
                                                  (FiBits32) a[0].bits.lo)
                                        : foamc_Convert32_NatToIntSat(
                                                  (FiBits32) a[0].bits.lo)),
                                0);
                        return FOAMC_OK;
                case 64:
                        r.values[0].bits = foamc_make(
                                (n == 0 ? foamc_Convert64_IntToNatSat(
                                                  (FiBits64) a[0].bits.lo)
                                        : foamc_Convert64_NatToIntSat(
                                                  (FiBits64) a[0].bits.lo)),
                                0);
                        return FOAMC_OK;
                case 128:
                        r.values[0].bits =
                                (n == 0 ? foamc_Convert128_IntToNatSat(
                                                  a[0].bits)
                                        : foamc_Convert128_NatToIntSat(
                                                  a[0].bits));
                        return FOAMC_OK;
                }
        return FOAMC_UNSUPPORTED;
}

// Stage 4B source-local proofs. They inspect syntax, not names or source type
// aliases; in particular hosted Byte/HInt carriers alone are not width proofs.
namespace {
struct EmitBounds {
        AInt lo, hi;
};
bool
emitSmallSInt(Foam f, EmitBounds &out)
{
        if (foamTag(f) == FOAM_SInt) {
                AInt n = f->foamSInt.SIntData;
                if (n < -32768 || n > 32767)
                        return false;
                out = {n, n};
                return true;
        }
        if (foamTag(f) != FOAM_BCall)
                return false;
        AInt op = f->foamBCall.op;
        if (foamArgc(f) == 1 &&
            (op == FOAM_BVal_SInt0 || op == FOAM_BVal_SInt1)) {
                AInt n = op == FOAM_BVal_SInt0 ? 0 : 1;
                out = {n, n};
                return true;
        }
        if (foamArgc(f) != 2)
                return false;
        Foam x = f->foamBCall.argv[0];
        if (op == FOAM_BVal_SIntNegate) {
                EmitBounds b;
                if (!emitSmallSInt(x, b) || b.lo == -32768)
                        return false;
                out = {-b.hi, -b.lo};
                return true;
        }
        if (op != FOAM_BVal_HIntToSInt && op != FOAM_BVal_ByteToSInt)
                return false;
        const bool half = op == FOAM_BVal_HIntToSInt;
        if (foamTag(x) == (half ? FOAM_HInt : FOAM_Byte)) {
                AInt n = foamArgv(x)[0].data;
                if (n < (half ? -32768 : 0) || n > (half ? 32767 : 255))
                        return false;
                out = {n, n};
                return true;
        }
        if (foamTag(x) != FOAM_BCall)
                return false;
        AInt inner = x->foamBCall.op;
        if (foamArgc(x) == 1) {
                if (inner == (half ? FOAM_BVal_HInt0 : FOAM_BVal_Byte0) ||
                    inner == (half ? FOAM_BVal_HIntMin : FOAM_BVal_ByteMin)) {
                        AInt n =
                                half && inner == FOAM_BVal_HIntMin ? -32768 : 0;
                        out = {n, n};
                        return true;
                }
                if (inner == (half ? FOAM_BVal_HInt1 : FOAM_BVal_Byte1)) {
                        out = {1, 1};
                        return true;
                }
                if (inner == (half ? FOAM_BVal_HIntMax : FOAM_BVal_ByteMax)) {
                        AInt n = half ? 32767 : 255;
                        out = {n, n};
                        return true;
                }
        }
        if (foamArgc(x) != 2)
                return false;
        if (half && inner == FOAM_BVal_SIntToHInt) {
                // Keep the conversion: native/Guile narrow, CL may reject. Every
                // successful result is signed16, without imposing a new error policy.
                out = {-32768, 32767};
                return true;
        }
        if (!half && inner == FOAM_BVal_SIntToByte) {
                EmitBounds b;
                if (!emitSmallSInt(x->foamBCall.argv[0], b))
                        return false;
                // CL Byte is unbounded unsigned-byte and does NOT truncate to8.
                // Union its successful nonnegative range with native/Guile mask8.
                if (b.lo == b.hi && b.lo >= 0 && b.hi <= 255)
                        out = b;
                else
                        out = {0, b.hi > 255 ? b.hi : 255};
                return true;
        }
        return false;
}
bool
emitCanonicalBool(Foam f)
{
        if (foamTag(f) == FOAM_Bool)
                return f->foamBool.BoolData == 0 || f->foamBool.BoolData == 1;
        if (foamTag(f) == FOAM_Cast && f->foamCast.type == FOAM_Bool &&
            foamIsNewBuiltin(f->foamCast.expr)) {
                FoamOpInfo info{};
                return foamOpInfo(unsigned(foamArgv(f->foamCast.expr)[0].data),
                                  info) &&
                       info.resultCount() == 1 &&
                       info.result(0).type == FOAM_Bits1;
        }
        if (foamTag(f) != FOAM_BCall)
                return false;
        // Explicit canonical-producing operations. retType==Bool alone is not
        // sufficient: native raw Bool binary payloads need not be zero/one.
        switch (f->foamBCall.op) {
        case FOAM_BVal_BoolFalse:
        case FOAM_BVal_BoolTrue:
        case FOAM_BVal_BoolNot:
        case FOAM_BVal_BoolEQ:
        case FOAM_BVal_BoolNE:
        case FOAM_BVal_SIntEQ:
        case FOAM_BVal_SIntNE:
        case FOAM_BVal_SIntLT:
        case FOAM_BVal_SIntLE:
        case FOAM_BVal_SIntIsZero:
        case FOAM_BVal_SIntIsNeg:
        case FOAM_BVal_SIntIsPos:
        case FOAM_BVal_SFloEQ:
        case FOAM_BVal_SFloNE:
        case FOAM_BVal_SFloLT:
        case FOAM_BVal_SFloLE:
        case FOAM_BVal_DFloEQ:
        case FOAM_BVal_DFloNE:
        case FOAM_BVal_DFloLT:
        case FOAM_BVal_DFloLE:
                return true;
        default:
                return false;
        }
}

// A Bits1 producer already returns zero or one. Its transport through Bool
// and back is exact, including predicates whose operands may have effects or
// raise. Do not infer canonicality from an arbitrary Bool/Word declaration.
Foam
emitBoolRoundTrip(Foam f)
{
        if (foamTag(f) != FOAM_Cast || f->foamCast.type != FOAM_Bits1)
                return f;
        Foam logical = f->foamCast.expr;
        if (foamTag(logical) != FOAM_Cast ||
            logical->foamCast.type != FOAM_Bool)
                return f;
        Foam                    value = logical->foamCast.expr;
        FoamOpInfo              info{};
        aldor::scalar::Constant literal;
        bool proved = foamTag(value) == FOAM_Bits1 &&
                      aldor::scalar::readConstant(value, literal) ==
                              aldor::scalar::Refusal::None;
        if (foamIsNewBuiltin(value))
                proved = foamOpInfo(unsigned(foamArgv(value)[0].data), info) &&
                         info.resultCount() == 1 &&
                         info.result(0).type == FOAM_Bits1;
        if (!proved)
                return f;
        foamFreeNode(logical);
        foamFreeNode(f);
        return value;
}
Foam
emitCanonicalCast(Foam f, const aldor::scalar::Target &target,
                  bool finalLowering)
{
        f = emitBoolRoundTrip(f);
        if (!finalLowering || foamTag(f) != FOAM_Cast)
                return f;
        auto integer = [](int t) {
                return foamIsFixedBitType(t) || t == FOAM_SInt ||
                       t == FOAM_Bool;
        };
        // Only literal integer/logical transport introduced at the final boundary.
        // Word, references, floating bitcasts and runtime expressions stay intact.
        if (!integer(f->foamCast.type) || !integer(foamTag(f->foamCast.expr)))
                return f;
        auto value = aldor::scalar::convert(FoamTag(f->foamCast.type),
                                            f->foamCast.expr, target);
        if (value.refusal != aldor::scalar::Refusal::None)
                return f;
        Foam literal = value.results[0];
        foamPos(literal) = foamPos(f);
        foamSyme(literal) = foamSyme(f);
        literal->hdr.defnId = f->hdr.defnId;
        foamFree(f);
        return literal;
}
}
// This is a legacy-to-existing-selector decision, not an opcode registry.
// Source generation and final lowering share one bounded postorder traversal.
// Imported signatures and aggregate element declarations remain untouched.
Foam
foamEmitScalarOps(Foam foam, const aldor::scalar::Target &target,
                  bool finalLowering)
{
        foamIter(foam, arg,
                 *arg = foamEmitScalarOps(*arg, target, finalLowering));
        foam = emitCanonicalCast(foam, target, finalLowering);
        Foam *index = nullptr;
        if (foamTag(foam) == FOAM_ANew)
                index = &foam->foamANew.size;
        else if (foamTag(foam) == FOAM_TRNew)
                index = &foam->foamTRNew.size;
        else if (foamTag(foam) == FOAM_AElt)
                index = &foam->foamAElt.index;
        else if (foamTag(foam) == FOAM_Select)
                index = &foam->foamSelect.op;
        if (index) {
                // Structural operands consume a nonnegative index value. Normalize
                // only a proven lossless literal, never a general signed expression.
                // This also avoids passing C's struct-valued Bits128 as a subscript.
                aldor::scalar::Constant c;
                bool known = aldor::scalar::readConstant(*index, c, target) ==
                             aldor::scalar::Refusal::None;
                bool integer = foamTag(*index) == FOAM_SInt ||
                               (foamTag(*index) >= FOAM_Bits1 &&
                                foamTag(*index) <= FOAM_Bits128);
                if (known && integer && !c.bits.hi &&
                    c.bits.lo <= UINT32_C(0x7fffffff) &&
                    (foamTag(foam) != FOAM_Select ||
                     c.bits.lo < unsigned(foamArgc(foam) - 1)) &&
                    foamTag(*index) != FOAM_Bits32) {
                        Foam literal = aldor::scalar::materialize(
                                {FOAM_Bits32, c.bits});
                        foamFree(*index);
                        *index = literal;
                }
        }
        if (foamTag(foam) != FOAM_BCall)
                return foam;
        AInt old = foam->foamBCall.op;
        if (old < FOAM_BVAL_START || old >= FOAM_BVAL_LIMIT)
                return foam;
        const auto &legacy = foamBValInfo(old);
        if (foamArgc(foam) != legacy.argCount + 1 || legacy.retCount != 1)
                return foam;
        // Preserve the derived domain/type-hash intrinsic through source
        // optimization. Early expansion breaks initialization of freshly built
        // libraries; final lowering still emits the same fixed-width arithmetic.
        if (old == FOAM_BVal_AldorHash32Combine && !finalLowering)
                return foam;
        if (old == FOAM_BVal_AldorHash32Combine &&
            (target.sintWidth == 32 || target.sintWidth == 64) &&
            target.wordWidth >= target.sintWidth) {
                // This compiler-generated hash has a settled uint32 xor/multiply
                // contract, followed by signed-32 extension to the runtime SInt ABI.
                // Unlike general SInt arithmetic, its wrapping behavior is explicit.
                FoamOp xorOp, multiplyOp, extendOp;
                foamOpEncode(1, 5, 0, 3, xorOp);      // Bits32_Xor
                foamOpEncode(3, 5, 0, 2, multiplyOp); // Nat32_Mul
                Foam word = emitCanonicalCast(
                        foamNewCast(FOAM_Bits32, foam->foamBCall.argv[0]),
                        target, finalLowering);
                Foam hash = emitCanonicalCast(
                        foamNewCast(FOAM_Bits32, foam->foamBCall.argv[1]),
                        target, finalLowering);
                Foam value = foamNew(
                        FOAM_BCall, 3, multiplyOp,
                        foamNew(FOAM_BCall, 3, xorOp, word, hash),
                        aldor::scalar::materialize(
                                {FOAM_Bits32, foamc_make(16777619, 0)}));
                if (target.sintWidth == 64) {
                        foamOpEncode(
                                8, 6, 0, 31,
                                extendOp); // Int32ToInt64, signed extension
                        value = foamNew(FOAM_BCall, 2, extendOp, value);
                }
                Foam result = foamNewCast(FOAM_SInt, value);
                foamPos(result) = foamPos(foam);
                foamSyme(result) = foamSyme(foam);
                result->hdr.defnId = foam->hdr.defnId;
                foamFreeNode(foam);
                return result;
        }
        if (old == FOAM_BVal_SIntIsEven || old == FOAM_BVal_SIntIsOdd) {
                // Parity depends only on bit zero, even for hosted integers outside
                // native SInt's range. No numerical Word width or overflow assumption.
                Foam value = foamNewCast(FOAM_Bits1, foam->foamBCall.argv[0]);
                if (old == FOAM_BVal_SIntIsEven) {
                        FoamOp notOp;
                        foamOpEncode(1, 0, 0, 0, notOp);
                        value = foamNew(FOAM_BCall, 2, notOp, value);
                }
                Foam result = foamNewCast(FOAM_Bool, value);
                foamPos(result) = foamPos(foam);
                foamSyme(result) = foamSyme(foam);
                result->hdr.defnId = foam->hdr.defnId;
                foamFreeNode(foam);
                return result;
        }
        unsigned family = 0, width = 0, operation = 0;
        if (target.asciiCharacters && legacy.argCount == 2 &&
            legacy.argTypes[0] == FOAM_Char) {
                // Byte-character relations compare ordinal values. This does not turn
                // the legacy character/string ABI into the distinct Unicode Char32 ABI.
                width = 5;
                switch (old) {
                case FOAM_BVal_CharEQ:
                        family = 1;
                        operation = 17;
                        break;
                case FOAM_BVal_CharNE:
                        family = 1;
                        operation = 18;
                        break;
                case FOAM_BVal_CharLT:
                        family = 3;
                        operation = 19;
                        break;
                case FOAM_BVal_CharLE:
                        family = 3;
                        operation = 20;
                        break;
                default:
                        return foam;
                }
        }
        else if (legacy.argCount && (legacy.argTypes[0] == FOAM_SFlo ||
                                     legacy.argTypes[0] == FOAM_DFlo)) {
                using aldor::scalar::Operation;
                family = 4;
                width = legacy.argTypes[0] == FOAM_SFlo ? 5 : 6;
                switch (aldor::scalar::operation(FoamOp(old))) {
                case Operation::Add:
                        operation = 0;
                        break;
                case Operation::Sub:
                        operation = 1;
                        break;
                case Operation::Mul:
                        operation = 2;
                        break;
                case Operation::Div:
                        operation = 3;
                        break;
                case Operation::Neg:
                        operation = 4;
                        break;
                case Operation::EQ:
                        operation = 17;
                        break;
                case Operation::NE:
                        operation = 18;
                        break;
                case Operation::LT:
                        operation = 19;
                        break;
                case Operation::LE:
                        operation = 20;
                        break;
                default:
                        return foam; // In particular, never invent fused or Min semantics.
                }
        }
        else if (old == FOAM_BVal_SIntIsZero &&
                 foamTag(foam->foamBCall.argv[0]) == FOAM_PRef &&
                 (target.sintWidth == 32 || target.sintWidth == 64) &&
                 target.wordWidth >= target.sintWidth) {
                // PRef is the declared runtime program-data SInt slot. Testing its
                // full ABI width is lossless; it is not a 32-bit hash truncation and
                // does not assume general source arithmetic has fixed-width overflow.
                family = 2;
                width = target.sintWidth == 32 ? 5 : 6;
                operation = 24;
        }
        else if (old == FOAM_BVal_BoolNot) {
                family = 1;
                operation = 0;
        }
        else if (old == FOAM_BVal_BoolAnd || old == FOAM_BVal_BoolOr ||
                 old == FOAM_BVal_BoolEQ || old == FOAM_BVal_BoolNE) {
                if (!emitCanonicalBool(foam->foamBCall.argv[0]) ||
                    !emitCanonicalBool(foam->foamBCall.argv[1]))
                        return foam;
                family = 1;
                operation = old == FOAM_BVal_BoolAnd  ? 1
                            : old == FOAM_BVal_BoolOr ? 2
                            : old == FOAM_BVal_BoolEQ ? 17
                                                      : 18;
        }
        else if ((target.sintWidth == 32 || target.sintWidth == 64) &&
                 target.wordWidth >= target.sintWidth &&
                 (legacy.argCount == 1 || legacy.argCount == 2)) {
                EmitBounds a, b;
                if (!emitSmallSInt(foam->foamBCall.argv[0], a))
                        return foam;
                if (legacy.argCount == 2 &&
                    !emitSmallSInt(foam->foamBCall.argv[1], b))
                        return foam;
                const bool nonnegative =
                        a.lo >= 0 && (legacy.argCount == 1 || b.lo >= 0);
                family = nonnegative ? 3 : 2;
                width = target.sintWidth == 32 ? 5 : 6;
                switch (old) {
                case FOAM_BVal_SIntPlus:
                        operation = 0;
                        break;
                case FOAM_BVal_SIntMinus:
                        family = a.lo >= b.hi && nonnegative ? 3 : 2;
                        operation = 1;
                        break;
                case FOAM_BVal_SIntTimes:
                        operation = 2;
                        break;
                case FOAM_BVal_SIntQuo:
                case FOAM_BVal_SIntRem:
                case FOAM_BVal_SIntMod:
                        if (b.lo <= 0 && b.hi >= 0)
                                return foam;
                        operation = old == FOAM_BVal_SIntQuo   ? 10
                                    : old == FOAM_BVal_SIntRem ? 11
                                                               : 12;
                        break;
                case FOAM_BVal_SIntEQ:
                        operation = 17;
                        break;
                case FOAM_BVal_SIntNE:
                        operation = 18;
                        break;
                case FOAM_BVal_SIntLT:
                        operation = 19;
                        break;
                case FOAM_BVal_SIntLE:
                        operation = 20;
                        break;
                case FOAM_BVal_SIntNot:
                        family = 1;
                        operation = 0;
                        break;
                case FOAM_BVal_SIntAnd:
                        family = 1;
                        operation = 1;
                        break;
                case FOAM_BVal_SIntOr:
                        family = 1;
                        operation = 2;
                        break;
                case FOAM_BVal_SIntXOr:
                        family = 1;
                        operation = 3;
                        break;
                default:
                        return foam;
                }
        }
        else
                return foam;
        FoamOp     selector;
        FoamOpInfo info{};
        if (!foamOpEncode(family, width, 0, operation, selector) ||
            !foamOpInfo(selector, info) ||
            info.argumentCount() != unsigned(legacy.argCount) ||
            info.resultCount() != 1)
                return foam;
        for (auto backend : {FoamOpBackend::C99, FoamOpBackend::Interpreter,
                             FoamOpBackend::CommonLisp, FoamOpBackend::Scheme})
                if (info.support(backend) != FoamOpSupport::Implemented)
                        return foam;
        for (unsigned i = 0; i < info.argumentCount(); ++i) {
                Foam arg = foam->foamBCall.argv[i];
                if (info.argument(i).type != legacy.argTypes[i])
                        arg = emitCanonicalCast(
                                foamNewCast(info.argument(i).type, arg), target,
                                finalLowering);
                foamArgv(foam)[i + 1].code = arg;
        }
        // bC* and hC* have the same in-memory argument layout. Preserve every
        // annotation and each original operand once, in its original position.
        foamArgv(foam)[0].data = selector;
        if (info.result(0).type == legacy.retType)
                return foam;
        Foam result = foamNewCast(FoamTag(legacy.retType), foam);
        foamPos(result) = foamPos(foam);
        foamSyme(result) = foamSyme(foam);
        result->hdr.defnId = foam->hdr.defnId;
        return result;
}

Foam
foamEmitScalarOps(Foam foam, bool finalLowering)
{
        return foamEmitScalarOps(foam, optScalarTarget(), finalLowering);
}
