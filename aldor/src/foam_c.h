/*****************************************************************************
 *
 * foam_c.h: Interface for C implementation of abstract machine.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 1990-2026 Stephen M. Watt.
 */

/* Fi is an acronym for Foam Implementation */
#ifndef FOAM_C_H
#define FOAM_C_H

/**************************************************************************
 * 2021-01-25 Isolate dependencies on cconfig.h and store.h.
 *            Shouldn't need this!! SMW
 */
#include <stdint.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>

#ifdef __cplusplus
extern "C" {
#endif

#include "foam_c0.h"

/**************************************************************************/


/* C99 generated/runtime interface always uses prototypes. */
#define _of_(x) x

typedef void  *Ptr;

typedef Ptr       FiNil;
typedef unsigned long int  FiWord;
#define FI_THREAD_LOCAL __thread
struct fiFluidStack;
struct _FiState;
struct _FiDynamicScope;
struct _FiClos;
typedef struct fiFluidStack    *FiFluidStack;
typedef struct _FiDynamicScope *FiDynamicScope;
typedef struct _FiState        *FiState;
typedef FiState                 FiStateChain;
typedef struct _FiClos         *FiClos;
/* Common per-native-thread state. Strategy C transfer areas are transient:
 * generated C publishes immediately before transfer and captures on entry. */
typedef struct _FiThreadState {
        FiWord        argBuffer[FI_GENERIC_TRANSFER_WORDS];
        FiWord       *exceptionalBuffer;
        unsigned long exceptionalCapacity;
        /* Opaque active interpreter execution/snapshot, when linked in. */
        void *interpreterContext;
        /* Reusable interpreter snapshots; grows with nesting depth only. */
        void *interpreterStateFreeList;
        /* Dynamic execution state is native-thread-owned. These chains may
         * contain jmp_buf targets and therefore must never cross threads. */
        FiFluidStack fluidStack;
        FiStateChain stateChain;
        /* Ordered dynamic obligations. Separately allocated records remain
         * valid when longjmp crosses their creating C activation. */
        FiDynamicScope dynamicScopes;
        FiClos         exceptionHandlers[2];
        void (*interpreterExceptionHandler)(char *, void *);
} FiThreadState;
extern FI_THREAD_LOCAL FiThreadState fiThreadState;
#define fiExceptionHandler (fiThreadState.interpreterExceptionHandler)
/* Grow only. Return publication never changes the extra-call hysteresis. */
extern void fiMustTailEnsureExceptionalBuffer(unsigned long words);
/* Caller-managed extra transport. Neither the fixed area nor a FOAM object
 * acquires management metadata. The address of the existing TLS pointer is
 * stable even when its backing allocation moves. */
#define FI_GENERIC_CALLER_SPILL 1
#define FI_GENERIC_SPILL_MIN_WORDS 128UL
#define FI_GENERIC_SPILL_SHRINK_INTERVAL 32UL
extern FI_THREAD_LOCAL unsigned long fiMustTailExtraLowDemandCount;
extern void fiMustTailPrepareExtraBuffer(unsigned long words);
static inline FiWord **
fiMustTailExtraBufferRef(void)
{
        return &fiThreadState.exceptionalBuffer;
}
#ifdef ALDOR_SPILL_TESTING
typedef struct _FiSpillTestStats {
        unsigned long allocationAttempts, allocations, growths, shrinks,
                peakCapacity;
        unsigned long capacity, lowDemandCount;
        unsigned long growOnlyCalls, prepareCalls;
} FiSpillTestStats;
extern void fiMustTailSpillTestReset(void);
extern void fiMustTailSpillTestGetStats(FiSpillTestStats *);
extern void fiMustTailSpillTestFailNextAllocation(void);
extern void fiMustTailSpillTestForceMovingAllocation(int);
#endif
/* Referenced once by each -Qmusttail generated module. A missing symbol makes
 * an experimental object fail to link against an incompatible runtime. */
extern void FI_GENERIC_ABI_GUARD_NAME(void);
typedef long int  FiArb;
typedef Ptr       FiPtr;
typedef long FiBool; /* Word-sized logical value; preserve the Fortran ABI. */
typedef char FiBoolRequiresWordStorage[(sizeof(FiBool)==sizeof(FiWord)) ? 1 : -1];
typedef char FiWordRequiresGenericAbiWidth[(CHAR_BIT*sizeof(FiWord)==FI_GENERIC_ABI_WORD_BITS) ? 1 : -1];
typedef unsigned char FiByte;
typedef short     FiHInt;
typedef long      FiSInt;

/*
 * AldorHash32 canonical-word combine.
 *
 * Interpret both operands by their low 32-bit bit patterns, perform the
 * FNV-1a-derived xor/multiply in uint32_t arithmetic, and return the same
 * 32-bit pattern in canonical signed form.  The conversion below avoids
 * implementation-defined uint32_t -> int32_t conversion for values with
 * bit 31 set.
 */
static inline FiSInt
fiAldorHash32Combine(FiSInt word, FiSInt hash)
{
        uint32_t u = (uint32_t) hash ^ (uint32_t) word;
        u *= UINT32_C(16777619);
        if (u <= UINT32_C(0x7fffffff))
                return (FiSInt) u;
        return -(FiSInt) (UINT32_C(0xffffffff) - u) - (FiSInt) 1;
}

typedef unsigned char     FiChar;
typedef Ptr       FiArr;
typedef Ptr       FiRec;
typedef Ptr       FiRRec;
typedef Ptr       FiTR;
typedef Ptr       FiBInt;
typedef float   FiSFlo;
typedef double    FiDFlo;
typedef Ptr       (*FiFun)(void);

/* Build 36.3 uninterpreted scalar carriers. No pointer/root ABI is changed. */
#include "foamc_types.h"
#define FOAM_BOX_NO_LEGACY_TYPE_ALIAS 1
#include "foam_box.h"
#undef FOAM_BOX_NO_LEGACY_TYPE_ALIAS
typedef FoamBoxWord FiBox;
/* B41.0a: the target C compiler checks the selected physical Box adapter.
 * Current LoBox/NanBox encodings are 64-bit only; reject a mismatched Word
 * rather than silently declaring that every FOAM Box has that fixed width. */
typedef char FiBoxRequiresTargetWordStorage[(sizeof(FiBox) == sizeof(FiWord))
                                                    ? 1
                                                    : -1];

/* Milestone 4 integrates tagged references into the existing 64-bit BTree
 * conservative collector. Other Store backends and 32-bit targets retain the
 * explicit safety gate; this is not a user-selectable unsafe opt-in. */
#if UINTPTR_MAX == UINT64_MAX && (!defined(STO_USE) || STO_USE == 1)
# define FI_NATIVE_MANAGED_BOXES 1
#else
# define FI_NATIVE_MANAGED_BOXES 0
#endif
extern FiBool fiNativeManagedBoxesSupported(void);

#if FOAM_BOX_REP == FOAM_BOX_LOBOX
# define FI_BOX_FN_BOX(name)   fiBox##name##_LoBox
# define FI_BOX_FN_UNBOX(name) fiUnbox##name##_LoBox
# define FI_BOX_FN_IS(name)    fiIsBox##name##_LoBox
# define FI_BOX_CFN_BOX(name)   "fiBox" #name "_LoBox"
# define FI_BOX_CFN_UNBOX(name) "fiUnbox" #name "_LoBox"
# define FI_BOX_CFN_IS(name)    "fiIsBox" #name "_LoBox"
#else
# define FI_BOX_FN_BOX(name)   fiBox##name##_NanBoxU48
# define FI_BOX_FN_UNBOX(name) fiUnbox##name##_NanBoxU48
# define FI_BOX_FN_IS(name)    fiIsBox##name##_NanBoxU48
# define FI_BOX_CFN_BOX(name)   "fiBox" #name "_NanBoxU48"
# define FI_BOX_CFN_UNBOX(name) "fiUnbox" #name "_NanBoxU48"
# define FI_BOX_CFN_IS(name)    "fiIsBox" #name "_NanBoxU48"
#endif

/* REP1: target-dependent constants, not the historical binary32 FiSFlo size. */
#define fiSFixBits() ((FiSInt)FOAM_BOX_SFIX_BITC)
#define fiSFloBits() ((FiSInt)FOAM_BOX_SFLO_BITC)

#define FI_BOX_DECLARE(name, type) \
        extern FiBox   FI_BOX_FN_BOX(name)(type); \
        extern type    FI_BOX_FN_UNBOX(name)(FiBox); \
        extern FiBool  FI_BOX_FN_IS(name)(FiBox)
FI_BOX_DECLARE(Bits32, FiBits32);
FI_BOX_DECLARE(Int32, FiBits32);
FI_BOX_DECLARE(Flo32, FiSFlo);
FI_BOX_DECLARE(Bits128, FiBits128);
FI_BOX_DECLARE(Bits64, FiBits64);
FI_BOX_DECLARE(Int64, FiBits64);
FI_BOX_DECLARE(Nat64, FiBits64);
FI_BOX_DECLARE(Flo64, FiDFlo);
#define FI_BOX_DECLARE_BOUND(name, type) extern FiBox FI_BOX_FN_BOX(name)(type)
FI_BOX_DECLARE_BOUND(Box32Bits64, FiBits64);
FI_BOX_DECLARE_BOUND(Box32Int64, FiBits64);
FI_BOX_DECLARE_BOUND(Box32Nat64, FiBits64);
FI_BOX_DECLARE_BOUND(Box32Flo64, FiDFlo);
FI_BOX_DECLARE_BOUND(Box32Bits128, FiBits128);
FI_BOX_DECLARE_BOUND(Box64Bits128, FiBits128);
#undef FI_BOX_DECLARE_BOUND
/* FOAM_Rec with no format uses the existing FiWord carrier in generated C. */
FI_BOX_DECLARE(Rec, FiWord);
#undef FI_BOX_DECLARE
/* Generated C is selected by its compiler. Declare both ABIs so a mismatched
 * runtime reaches the linker's representation-suffixed symbol check. */
#define FI_BOX_DECLARE_BOTH(name, type) \
        extern FiBox fiBox##name##_LoBox(type); \
        extern type fiUnbox##name##_LoBox(FiBox); \
        extern FiBool fiIsBox##name##_LoBox(FiBox); \
        extern FiBox fiBox##name##_NanBoxU48(type); \
        extern type fiUnbox##name##_NanBoxU48(FiBox); \
        extern FiBool fiIsBox##name##_NanBoxU48(FiBox)
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
# define FI_PAIR_FN(name) fi##name##_LoBox
#else
# define FI_PAIR_FN(name) fi##name##_NanBoxU48
#endif
FI_BOX_DECLARE_BOTH(Bits32, FiBits32);
FI_BOX_DECLARE_BOTH(Int32, FiBits32);
FI_BOX_DECLARE_BOTH(Flo32, FiSFlo);
FI_BOX_DECLARE_BOTH(Bits128, FiBits128);
FI_BOX_DECLARE_BOTH(Bits64, FiBits64);
FI_BOX_DECLARE_BOTH(Int64, FiBits64);
FI_BOX_DECLARE_BOTH(Nat64, FiBits64);
FI_BOX_DECLARE_BOTH(Flo64, FiDFlo);
/* Generated modules using these visible primitive implementations retain an
 * existing representation-suffixed runtime reference in their initializer.
 * Invalid unboxing follows the same runtime error path as an ordinary call. */
static inline FiBox
fiBoxInt32Inline(FiBits32 value)
{
        FoamBoxWord box;
        if (foamBoxOfInt32Bits(value, &box) != FOAM_BOX_OK)
                return FI_BOX_FN_BOX(Int32)(value);
        return box;
}
static inline FiBits32
fiUnboxInt32Inline(FiBox box)
{
        uint32_t value;
        return foamBoxAsInt32Bits(box, &value) ? value
                                               : FI_BOX_FN_UNBOX(Int32)(box);
}
static inline FiBool
fiIsBoxInt32Inline(FiBox box)
{
        uint32_t value;
        return foamBoxAsInt32Bits(box, &value);
}
/* Signed immediate representation boundary. Native Box/Word are currently64
 * bits by the existing runtime contract. Word is a bit carrier, not Int64 Box. */
static inline void
fiTryBoxIDataInline(FiWord bits, FiBox *box, FiBool *valid)
{
        int64_t     value;
        FoamBoxWord result = 0;
        memcpy(&value, &bits, sizeof(value));
        *valid = foamBoxOfIData(value, &result) == FOAM_BOX_OK;
        *box = *valid ? result : 0;
}
static inline FiWord
fiUnboxIDataInline(FiBox box)
{
        int64_t value;
        if (foamBoxAsIData(box, &value))
                return (FiWord) (uint64_t) value;
        /* Non-IData always fails the established Int32 type-error path. */
        return (FiWord) FI_BOX_FN_UNBOX(Int32)(box);
}
static inline FiBool
fiIsBoxIDataInline(FiBox box)
{
        return foamBoxTag(box) == FOAM_BOX_IDATA;
}
#define FI_BOX_DECLARE_BOUND_BOTH(name, type) \
        extern FiBox fiBox##name##_LoBox(type); \
        extern FiBox fiBox##name##_NanBoxU48(type)
FI_BOX_DECLARE_BOUND_BOTH(Box32Bits64, FiBits64);
FI_BOX_DECLARE_BOUND_BOTH(Box32Int64, FiBits64);
FI_BOX_DECLARE_BOUND_BOTH(Box32Nat64, FiBits64);
FI_BOX_DECLARE_BOUND_BOTH(Box32Flo64, FiDFlo);
FI_BOX_DECLARE_BOUND_BOTH(Box32Bits128, FiBits128);
FI_BOX_DECLARE_BOUND_BOTH(Box64Bits128, FiBits128);
#undef FI_BOX_DECLARE_BOUND_BOTH

/* Pair references are directly represented by MNode/code-6 Box words. */
#define FI_PAIR_DECLARE_BOTH(name, result, args) \
        extern result fi##name##_LoBox args; \
        extern result fi##name##_NanBoxU48 args
FI_PAIR_DECLARE_BOTH(Pair_New, FiBox, (FiBox, FiBox));
FI_PAIR_DECLARE_BOTH(Pair_Car, FiBox, (FiBox));
FI_PAIR_DECLARE_BOTH(Pair_Cdr, FiBox, (FiBox));
FI_PAIR_DECLARE_BOTH(Pair_SetCar, void, (FiBox, FiBox));
FI_PAIR_DECLARE_BOTH(Pair_SetCdr, void, (FiBox, FiBox));
FI_PAIR_DECLARE_BOTH(BoxPair, FiBox, (FiBox));
FI_PAIR_DECLARE_BOTH(UnboxPair, FiBox, (FiBox));
FI_PAIR_DECLARE_BOTH(IsBoxPair, FiBool, (FiBox));
#undef FI_PAIR_DECLARE_BOTH
/* FOAM Arr references are directly represented by MNode/code-7 Box words. */
#define FI_ARRBOX_DECLARE(name, result, args) \
        extern result fi##name##_LoBox args; \
        extern result fi##name##_NanBoxU48 args
FI_ARRBOX_DECLARE(BoxArr, FiBox, (FiArr));
FI_ARRBOX_DECLARE(UnboxArr, FiArr, (FiBox));
FI_ARRBOX_DECLARE(IsBoxArr, FiBool, (FiBox));
#undef FI_ARRBOX_DECLARE
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
# define FI_ARRBOX_FN(name) fi##name##_LoBox
#else
# define FI_ARRBOX_FN(name) fi##name##_NanBoxU48
#endif
/* FOAM Het (historical RRec) references use MNode/code-4. */
#define FI_HETBOX_DECLARE(name, result, args) \
        extern result fi##name##_LoBox args; \
        extern result fi##name##_NanBoxU48 args
FI_HETBOX_DECLARE(BoxHet, FiBox, (FiRRec));
FI_HETBOX_DECLARE(UnboxHet, FiRRec, (FiBox));
FI_HETBOX_DECLARE(IsBoxHet, FiBool, (FiBox));
#undef FI_HETBOX_DECLARE
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
# define FI_HETBOX_FN(name) fi##name##_LoBox
#else
# define FI_HETBOX_FN(name) fi##name##_NanBoxU48
#endif
/* FOAM Gar (historical TR) references use MNode/code-3. */
#define FI_GARBOX_DECLARE(name, result, args) \
        extern result fi##name##_LoBox args; \
        extern result fi##name##_NanBoxU48 args
/* TR's format-specific C struct is erased to Word at an untyped BCall. */
FI_GARBOX_DECLARE(BoxGar, FiBox, (FiWord));
FI_GARBOX_DECLARE(UnboxGar, FiTR, (FiBox));
FI_GARBOX_DECLARE(IsBoxGar, FiBool, (FiBox));
#undef FI_GARBOX_DECLARE
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
# define FI_GARBOX_FN(name) fi##name##_LoBox
#else
# define FI_GARBOX_FN(name) fi##name##_NanBoxU48
#endif
FI_BOX_DECLARE_BOTH(Rec, FiWord);
#undef FI_BOX_DECLARE_BOTH
/* LLP64 needs an explicit legacy/native ABI adapter, not a typedef change. */
typedef char FiBitsRequiresBinaryStorage
        [(sizeof(float) == 4 && sizeof(double) == 8 && CHAR_BIT == 8) ? 1 : -1];
typedef char
        FiWordRequiresNativeWidth[(sizeof(FiWord) == sizeof(void *)) ? 1 : -1];

static inline FiBits128
fiBits128Make(uint64_t lo, uint64_t hi)
{
        FiBits128 v;
        v.lo = lo;
        v.hi = hi;
        return v;
}
static inline FiBits128 fiBitsFrom64(uint64_t x) { return fiBits128Make(x, 0); }
static inline FiBits128 fiBitsMask(unsigned width, FiBits128 v)
{
        if (width < 64) {
                v.lo &= (UINT64_C(1) << width) - 1;
                v.hi = 0;
        }
        else if (width == 64) v.hi = 0;
        return v;
}
/* op: and/or/xor/not/eq/sign-extension/zero-extension. Widths are checked in IR. */
static inline FiBits128
fiBitsOperation(unsigned width, unsigned op, unsigned sourceWidth, FiBits128 a,
                FiBits128 b)
{
        FiBits128 v = a;
        switch (op) {
        case 0:
                v.lo &= b.lo;
                v.hi &= b.hi;
                break;
        case 1:
                v.lo |= b.lo;
                v.hi |= b.hi;
                break;
        case 2:
                v.lo ^= b.lo;
                v.hi ^= b.hi;
                break;
        case 3:
                v.lo = ~v.lo;
                v.hi = ~v.hi;
                break;
        case 4:
                v = fiBitsFrom64(a.lo == b.lo && a.hi == b.hi);
                break;
        case 5:
                if (sourceWidth < 64 && ((a.lo >> (sourceWidth - 1)) & 1)) {
                        v.lo |= ~((UINT64_C(1) << sourceWidth) - 1);
                        v.hi = UINT64_MAX;
                }
                else if (sourceWidth == 64 && (a.lo >> 63))
                        v.hi = UINT64_MAX;
                break;
        case 6:
                break;
        }
        return fiBitsMask(width, v);
}
/* Local byte copy avoids importing libc string prototypes into generated C. */
static inline void
fiBitsCopyBytes(void *to, const void *from, unsigned n)
{
        unsigned char       *d = (unsigned char *) to;
        const unsigned char *s = (const unsigned char *) from;
        unsigned             i;
        for (i = 0; i < n; ++i)
                d[i] = s[i];
}
static inline FiBits32
fiBits32FromSFlo(FiSFlo f)
{
        FiBits32 v;
        fiBitsCopyBytes(&v, &f, sizeof(v));
        return v;
}
static inline FiSFlo
fiSFloFromBits32(FiBits32 v)
{
        FiSFlo f;
        fiBitsCopyBytes(&f, &v, sizeof(f));
        return f;
}
static inline FiBits64
fiBits64FromDFlo(FiDFlo f)
{
        FiBits64 v;
        fiBitsCopyBytes(&v, &f, sizeof(v));
        return v;
}
static inline FiDFlo
fiDFloFromBits64(FiBits64 v)
{
        FiDFlo f;
        fiBitsCopyBytes(&f, &v, sizeof(f));
        return f;
}
static inline FiBits1
fiBits1Value(uint64_t v)
{
        return (FiBits1) (v & 1);
}
static inline FiBits2
fiBits2Value(uint64_t v)
{
        return (FiBits2) (v & 3);
}
static inline FiBits4
fiBits4Value(uint64_t v)
{
        return (FiBits4) (v & 15);
}
static inline FiWord
fiBitsBooleanValue(FiBool v)
{
        return v != 0;
}
static inline FiBool
fiBitsNonzero(FiBits128 v)
{
        return v.lo != 0 || v.hi != 0;
}
static inline FiHInt
fiBitsToHInt(uint64_t bits)
{
        unsigned short v = (unsigned short) bits;
        return v <= SHRT_MAX ? (FiHInt) v
                             : (FiHInt) (-1 - (FiHInt) (unsigned short) ~v);
}
/* Sign interpretation without implementation-defined unsigned-to-signed casts. */
static inline FiSInt
fiBitsToSInt(uint64_t v)
{
        FiWord w = (FiWord) v;
        return w <= (FiWord) LONG_MAX ? (FiSInt) w : -1 - (FiSInt) (~w);
}

/*
 * Word-sized adapters used explicitly by the Aldor runtime interface.
 * Implementations live in foam_c.cpp so this generated-C ABI header does not
 * import stdio/POSIX names into user translation units.
 */
extern FiWord fiFopen      (FiWord, FiWord);
extern FiWord fiFclose     (FiWord);
extern void   fiFflush (FiWord);
extern FiWord fiFgetc      (FiWord);
extern FiWord fiFgets      (FiWord, FiWord, FiWord);
extern FiWord fiFputc      (FiWord, FiWord);
extern FiWord fiFputs      (FiWord, FiWord);
extern FiWord fiFseek      (FiWord, FiWord, FiWord);
extern FiWord fiFtell      (FiWord);

extern FiWord fiPowf  (FiWord, FiWord);
extern void   fiSystemVoid(FiWord);

/* When adding FiInt8 etc, please implement fiArrNew_Int8 too! */

typedef unsigned short    FiBIntS; /* For fiBIntFrPlacev */

/* If you change this then change StoFiProg as well */
typedef struct _FiProg {
        FiFun   fun;
        FiFun   fcall;
        FiWord  progInfo;
        FiWord  data;
} *FiProg;

typedef struct _FiEnv {
        Ptr     level;
        struct _FiEnv   *next;
        FiWord  info;
} *FiEnv;

/* Experimental generic closure entry: one environment and N word slots. */
typedef FiWord (*FiGenericEntry)(FiEnv, FiWord, FiWord, FiWord);

/* If you change this then change StoFiClos as well */
struct _FiClos {
        FiEnv   env;
        FiProg  prog;
};

struct progInfo;
struct fintUnit;
struct mFmt;

/* Canonical slot type for experimental shared captured environments.  Its
 * size and alignment intentionally match the interpreter's dataObj union;
 * generated C environment levels use arrays/records of these cells instead
 * of narrower scalar fields when -Qmusttail is enabled. */
typedef union FiEnvCell FiEnvCell;
union FiEnvCell {
        FiNil           _fiNil;
        FiWord          fiWord;
        FiBox           fiBox;
        FiBits1         fiBits1;
        FiBits2         fiBits2;
        FiBits4         fiBits4;
        FiBits8         fiBits8;
        FiBits16        fiBits16;
        FiBits32        fiBits32;
        FiBits64        fiBits64;
        FiBits128       fiBits128;
        FiArb           fiArb;
        FiPtr           fiPtr;
        FiBool          fiBool;
        FiByte          fiByte;
        FiHInt          fiHInt;
        FiSInt          fiSInt;
        FiChar          fiChar;
        FiArr           fiArr;
        FiRec           fiRec;
        FiTR            fiTR;
        FiWord          fiProgPos;
        FiClos          fiClos;
        FiEnv           fiEnv;
        FiBInt          fiBInt;
        FiSFlo          fiSFlo;
        FiDFlo          fiDFlo;
        FiProg          fiProg;
        FiPtr           fiFluid;
        FiEnvCell      *ptr;
        FiWord         *labels;
        struct progInfo *progInfo;
        struct fintUnit *fiUnit;
        struct mFmt     *mFmt;
};

/* Bounded DataType temporaries reuse the established interpreter/environment
 * cell. No allocation, pointer to a temporary, or closure-layout change. The
 * canonical payload is low word first, with unused high bits cleared. */
typedef FiEnvCell FiRepCell;
#define FI_REP_CELL_SCALAR(name, type, encode, decode) \
static inline FiRepCell fiRepCellFrom##name(type value) { \
        FiRepCell cell; \
        cell.fiBits128.lo = (encode); \
        cell.fiBits128.hi = 0; \
        return cell; \
} \
static inline type fiRepCellTo##name(FiRepCell cell) { return (decode); }
FI_REP_CELL_SCALAR(Word, FiWord, value, (FiWord)cell.fiBits128.lo)
FI_REP_CELL_SCALAR(Box, FiBox, value, (FiBox)cell.fiBits128.lo)
FI_REP_CELL_SCALAR(Bool, FiBool, value != 0, cell.fiBits128.lo != 0)
FI_REP_CELL_SCALAR(Char, FiChar, (unsigned char)value, (FiChar)cell.fiBits128.lo)
FI_REP_CELL_SCALAR(Byte, FiByte, value, (FiByte)cell.fiBits128.lo)
FI_REP_CELL_SCALAR(HInt, FiHInt, (unsigned short)value, fiBitsToHInt(cell.fiBits128.lo))
FI_REP_CELL_SCALAR(SInt, FiSInt, (FiWord)value, fiBitsToSInt(cell.fiBits128.lo))
FI_REP_CELL_SCALAR(SFlo, FiSFlo, fiBits32FromSFlo(value), fiSFloFromBits32((FiBits32)cell.fiBits128.lo))
FI_REP_CELL_SCALAR(DFlo, FiDFlo, fiBits64FromDFlo(value), fiDFloFromBits64(cell.fiBits128.lo))
FI_REP_CELL_SCALAR(Bits1, FiBits1, fiBits1Value(value), fiBits1Value(cell.fiBits128.lo))
FI_REP_CELL_SCALAR(Bits2, FiBits2, fiBits2Value(value), fiBits2Value(cell.fiBits128.lo))
FI_REP_CELL_SCALAR(Bits4, FiBits4, fiBits4Value(value), fiBits4Value(cell.fiBits128.lo))
FI_REP_CELL_SCALAR(Bits8, FiBits8, value, (FiBits8)cell.fiBits128.lo)
FI_REP_CELL_SCALAR(Bits16, FiBits16, value, (FiBits16)cell.fiBits128.lo)
FI_REP_CELL_SCALAR(Bits32, FiBits32, value, (FiBits32)cell.fiBits128.lo)
FI_REP_CELL_SCALAR(Bits64, FiBits64, value, cell.fiBits128.lo)
#undef FI_REP_CELL_SCALAR
static inline FiRepCell fiRepCellFromBits128(FiBits128 value)
{
        FiRepCell cell;
        cell.fiBits128 = value;
        return cell;
}
static inline FiBits128 fiRepCellToBits128(FiRepCell cell)
{ return cell.fiBits128; }

/* New DataType entries use these operations; existing N3V2 entries keep
 * their original slot/overflow contract. Extent, never allocated capacity,
 * selects fixed versus expandable storage. Offsets are in transport words. */
static inline FiWord fiRepCellLow(FiRepCell cell)
{ return (FiWord)cell.fiBits128.lo; }
static inline FiWord fiRepCellHigh(FiRepCell cell)
{ return (FiWord)cell.fiBits128.hi; }
static inline FiRepCell fiRepCellJoin(FiWord low, FiWord high)
{
        FiRepCell cell;
        cell.fiBits128.lo = low;
        cell.fiBits128.hi = high;
        return cell;
}
static inline FiWord *fiDataBuffer(FiSInt extent)
{ return extent <= FI_GENERIC_TRANSFER_WORDS ? fiThreadState.argBuffer : fiThreadState.exceptionalBuffer; }
static inline FiWord fiDataBufferGet(FiSInt extent, FiSInt index)
{ return fiDataBuffer(extent)[index]; }
static inline void fiDataBufferSet(FiSInt extent, FiSInt index, FiWord value)
{ fiDataBuffer(extent)[index]=value; }
/* Destination is caller-owned activation storage, never the shared buffer.
 * The compiler supplies room for twice the scalar argument count. */
extern void fiDataBufferExtentError(void);
static inline FiArr fiDataBufferCapture(FiWord *destination, FiWord mode, FiSInt count)
{
        FiSInt extent=mode ? (FiSInt)mode : (count>2 ? count-2 : 0);
        if (count<0 || count>LONG_MAX/2 || (FiWord)extent>(FiWord)count*2 ||
            (mode && extent<=count)) {
                fiDataBufferExtentError();
                abort();
        }
        /* The formal count is a C constant at generated entry sites.  Keep
         * small captures as fixed-offset transfers, including mode-zero
         * overflow arguments when count > 2.  With no incoming buffer words
         * the decoder uses only registers: none of this array is read.
         * Buffered entries still initialize every unused local slot before
         * activation allocation or nested calls can collect or overwrite TLS.
         */
        if (count<=4) {
                FiWord *source;
                if (!extent) return (FiArr)destination;
                source=fiDataBuffer(extent);
                switch (count) {
                case 4:
                        destination[7]=extent>7 ? source[7] : 0;
                        destination[6]=extent>6 ? source[6] : 0;
                        /* fall through */
                case 3:
                        destination[5]=extent>5 ? source[5] : 0;
                        destination[4]=extent>4 ? source[4] : 0;
                        /* fall through */
                case 2:
                        destination[3]=extent>3 ? source[3] : 0;
                        destination[2]=extent>2 ? source[2] : 0;
                        /* fall through */
                case 1:
                        destination[1]=extent>1 ? source[1] : 0;
                        destination[0]=source[0];
                }
                return (FiArr)destination;
        }
        if (extent) memcpy(destination,fiDataBuffer(extent),extent*sizeof(FiWord));
        if (extent<count*2) memset(destination+extent,0,(count*2-extent)*sizeof(FiWord));
        return (FiArr)destination;
}
/* Only new C/D calls have this exact Word3 typed ABI. Reuse the existing
 * typed/uniform call macros, with an already captured closure operand just
 * as for fiCall_*. No extra header-level function-pointer cast is needed. */
#define fiDataCall(fn,mode,a,b) \
        ((fn)->prog->fun ? fiCall_3(FiWord,fn,mode,a,b) : \
                          fiCallUniform3(FiWord,fn,mode,a,b))

/* Interpreter embedding boundary for mixed-mode hosts. Prepare before loading
 * FOAM so closure-referenced procedure metadata remains alive. */
void fintBridgePrepare(void);
FiClos fintBridgeMakeClosure(char *procedureName);
FiClos fintBridgeMakeClosureInEnv(char *procedureName, FiEnv captured);
void fintBridgeSetActive(int active);

typedef struct _FiComplexSF {
        float real;
        float imag;
} FiComplexSF;

typedef struct _FiComplexDF {
        double real;
        double imag;
} FiComplexDF;


typedef struct _FiList
{
        FiWord          data;
        struct _FiList  *next;
} FiList;


enum fiDbgTag
{
        FI_DBG_START,

                FI_DBG_Init = FI_DBG_START,
                FI_DBG_Enter,
                FI_DBG_Inside,
                FI_DBG_Return,
                FI_DBG_Exit,
                FI_DBG_Assign,
                FI_DBG_Throw,
                FI_DBG_Catch,
                FI_DBG_Step,
                FI_DBG_Call,

        FI_DBG_LIMIT
};

typedef enum fiDbgTag   FiDbgTag;

#define         fiCProg(cl)             ((cl)->prog)
#define         fiRawCProg(cl)          ((cl)->prog->fun)
/* Legacy erased function view.  New generated C must use fiCall/fiProtoCFun.
 * Calling a fixed-parameter function through this variadic type is not ABI
 * correct on Apple arm64. */
#define         fiCFun(t, fn)           (*((t (*)(FiEnv, ...))(fn)->prog->fun))
#define         fiProtoCFun(t, at, fn)  (*((t (*) at)(fn)->prog->fun))
#define         fiCFcall(cl)            ((cl)->prog->fcall)
#define         fiCProgInfo(cl)         ((cl)->prog->progInfo)
#define         fiCData(cl)             ((cl)->prog->data)

/*
 * Generic closure calls use fixed C prototypes.  __VA_ARGS__ is used only
 * by the preprocessor; it never creates a C variadic function call.
 * Arity 0 is separate so the generated C remains strict C99.
 */
#define fiCall0(t,fn) \
        (fiProtoCFun(t,(FiEnv),fn)((fn)->env))
#define fiCall_1(t,fn,a1) \
        (fiProtoCFun(t,(FiEnv,FiWord),fn)((fn)->env,(FiWord)(a1)))
#define fiCall_2(t,fn,a1,a2) \
        (fiProtoCFun(t,(FiEnv,FiWord,FiWord),fn)((fn)->env,(FiWord)(a1),(FiWord)(a2)))
#define fiCall_3(t,fn,a1,a2,a3) \
        (fiProtoCFun(t,(FiEnv,FiWord,FiWord,FiWord),fn)((fn)->env,(FiWord)(a1),(FiWord)(a2),(FiWord)(a3)))
/* Uniform opt-in generated-C closure entry; legacy calls continue through .fun. */
#define fiCallUniform3(t,fn,a0,a1,a2) \
        (((FiGenericEntry)(fn)->prog->fcall)((fn)->env,(FiWord)(a0),(FiWord)(a1),(FiWord)(a2)))
#define fiCallUniform3_0(t,fn,a0,a1,a2) \
        ((fn)->prog->fcall ? (t)fiCallUniform3(FiWord,fn,a0,a1,a2) : fiCall0(t,fn))
#define fiCallUniform3_1(t,fn,a0,a1,a2) \
        ((fn)->prog->fcall ? (t)fiCallUniform3(FiWord,fn,a0,a1,a2) : fiCall_1(t,fn,a0))
#define fiCallUniform3_2(t,fn,a0,a1,a2) \
        ((fn)->prog->fcall ? (t)fiCallUniform3(FiWord,fn,a0,a1,a2) : fiCall_2(t,fn,a0,a1))
#define fiCallUniform3_3(t,fn,a0,a1,a2) \
        ((fn)->prog->fcall ? (t)fiCallUniform3(FiWord,fn,a0,a1,a2) : fiCall_3(t,fn,a0,a1,a2))
#define fiCall_4(t,fn,a1,a2,a3,a4) \
        (fiProtoCFun(t,(FiEnv,FiWord,FiWord,FiWord,FiWord),fn)((fn)->env,(FiWord)(a1),(FiWord)(a2),(FiWord)(a3),(FiWord)(a4)))
#define fiCall_5(t,fn,a1,a2,a3,a4,a5) \
        (fiProtoCFun(t,(FiEnv,FiWord,FiWord,FiWord,FiWord,FiWord),fn)((fn)->env,(FiWord)(a1),(FiWord)(a2),(FiWord)(a3),(FiWord)(a4),(FiWord)(a5)))
#define fiCall_6(t,fn,a1,a2,a3,a4,a5,a6) \
        (fiProtoCFun(t,(FiEnv,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord),fn)((fn)->env,(FiWord)(a1),(FiWord)(a2),(FiWord)(a3),(FiWord)(a4),(FiWord)(a5),(FiWord)(a6)))
#define fiCall_7(t,fn,a1,a2,a3,a4,a5,a6,a7) \
        (fiProtoCFun(t,(FiEnv,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord),fn)((fn)->env,(FiWord)(a1),(FiWord)(a2),(FiWord)(a3),(FiWord)(a4),(FiWord)(a5),(FiWord)(a6),(FiWord)(a7)))
#define fiCall_8(t,fn,a1,a2,a3,a4,a5,a6,a7,a8) \
        (fiProtoCFun(t,(FiEnv,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord),fn)((fn)->env,(FiWord)(a1),(FiWord)(a2),(FiWord)(a3),(FiWord)(a4),(FiWord)(a5),(FiWord)(a6),(FiWord)(a7),(FiWord)(a8)))
#define fiCall_9(t,fn,a1,a2,a3,a4,a5,a6,a7,a8,a9) \
        (fiProtoCFun(t,(FiEnv,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord),fn)((fn)->env,(FiWord)(a1),(FiWord)(a2),(FiWord)(a3),(FiWord)(a4),(FiWord)(a5),(FiWord)(a6),(FiWord)(a7),(FiWord)(a8),(FiWord)(a9)))
#define fiCall_10(t,fn,a1,a2,a3,a4,a5,a6,a7,a8,a9,a10) \
        (fiProtoCFun(t,(FiEnv,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord,FiWord),fn)((fn)->env,(FiWord)(a1),(FiWord)(a2),(FiWord)(a3),(FiWord)(a4),(FiWord)(a5),(FiWord)(a6),(FiWord)(a7),(FiWord)(a8),(FiWord)(a9),(FiWord)(a10)))

#define fiCallArgN_( \
        _1,_2,_3,_4,_5,_6,_7,_8, \
        _9,_10,_11,_12,_13,_14,_15,_16, \
        _17,_18,_19,_20,_21,_22,_23,_24, \
        _25,_26,_27,_28,_29,_30,_31,_32, \
        _33,_34,_35,_36,_37,_38,_39,_40, \
        _41,_42,_43,_44,_45,_46,_47,_48, \
        _49,_50,_51,_52,_53,_54,_55,_56, \
        _57,_58,_59,_60,_61,_62,_63,_64, \
        N,...) N
#define fiCallNArg_(...) fiCallArgN_(__VA_ARGS__)
#define fiCallNArg(...) \
        fiCallNArg_(__VA_ARGS__, \
        64,63,62,61,60,59,58,57, \
        56,55,54,53,52,51,50,49, \
        48,47,46,45,44,43,42,41, \
        40,39,38,37,36,35,34,33, \
        32,31,30,29,28,27,26,25, \
        24,23,22,21,20,19,18,17, \
        16,15,14,13,12,11,10,9, \
        8,7,6,5,4,3,2,1,0)
#define fiCallCat0_(a,b) a##b
#define fiCallCat_(a,b) fiCallCat0_(a,b)
#define fiCall(t,fn,...) \
        fiCallCat_(fiCall_,fiCallNArg(__VA_ARGS__))(t,fn,__VA_ARGS__)

#define fiCCall0(t,fn) fiCall0(t,fn)
#define fiCCall1(t,fn,a1) fiCall_1(t,fn,a1)
#define fiCCall2(t,fn,a1,a2) fiCall_2(t,fn,a1,a2)
#define fiCCall3(t,fn,a1,a2,a3) fiCall_3(t,fn,a1,a2,a3)
#define fiCCall4(t,fn,a1,a2,a3,a4) fiCall_4(t,fn,a1,a2,a3,a4)
#define fiCCall5(t,fn,a1,a2,a3,a4,a5) fiCall_5(t,fn,a1,a2,a3,a4,a5)
#define         fiEnvLevel(e)           ((FiEnv) (e)->level)
#define         fiEnvNext(e)            ((FiEnv) (e)->next)
#define         fiEnvPush(a,e)          fiEnvPushFun((FiPtr) (a), e)
#define         fiEnvInfo(e)            (((FiEnv) (e))->info)
extern FiEnv    fiEnvPushFun            (FiPtr, FiEnv);

extern void     fiEnvEnsureFun          (FiEnv);
/* Preserve forcing in the out-of-line ABI function, while making the common
 * already-initialized test visible to ordinary C optimization. Evaluate the
 * environment once; do not classify forcing as pure or hoist it in FOAM. */
static inline void fiEnvEnsureInline(FiEnv e)
{
        if (e->info != (FiWord)0) fiEnvEnsureFun(e);
}
#define         fiEnvEnsure(e)          fiEnvEnsureInline(e)

#define         fiEnvLevel0(e)          (((FiEnv)(e))->level)
#define         fiEnvLevel1(e)          (((FiEnv)(e))->next->level)
#define         fiEnvLevel2(e)          (((FiEnv)(e))->next->next->level)
#define         fiEnvLevel3(e)          (((FiEnv)(e))->next->next->next->level)
#define         fiEnvLevel4(e)          (((FiEnv)(e))->next->next->next\
                                                         ->next->level)
#define         fiEnvLevel5(e)          (((FiEnv)(e))->next->next->next\
                                                         ->next->next->level)

#define         fiNew(T)                ((T *) fiAlloc(sizeof(T)))
#define         fi0New(T,O)             ((T *) fi0Alloc(sizeof(T), O))
#define         fi0RecNew(T,O)          ((T *) fi0RecAlloc(sizeof(T), O))

#define         fiClosMake(e,p)         fiClosMakeFun(e, (FiProg) (p))
extern FiClos   fiClosMakeFun           (FiEnv, FiProg);

#define fiProgHashCode(prog)    ((prog)->data)

/*****************************************************************************
 *
 * :: Sundry machine-specific optimisations
 *
 ****************************************************************************/

#include "optcfg.h"
#include "foamopt.h"

/*****************************************************************************
 *
 * :: Hack for experimental store census taking
 *
 ****************************************************************************/

#define CENSUS_Unknown          ( 0) /* Must be the same as OB_Other */
#define CENSUS_Bogus            ( 1) /* Must be the same as OB_Bogus */
#define CENSUS_BInt             ( 2) /* Must be the same as OB_BInt */
#define CENSUS_DFlo             ( 3)
#define CENSUS_Clos             ( 4)
#define CENSUS_Rec              ( 5)
#define CENSUS_RRec             ( 6)
#define CENSUS_RRFmt            ( 7)
#define CENSUS_CharArray        ( 8)
#define CENSUS_BoolArray        ( 9)
#define CENSUS_ByteArray        (10)
#define CENSUS_HIntArray        (11)
#define CENSUS_SIntArray        (12)
#define CENSUS_SFloArray        (13)
#define CENSUS_DFloArray        (14)
#define CENSUS_WordArray        (15)
#define CENSUS_PtrArray         (16) /* Includes NilArray, ArbArray etc */
#define CENSUS_TrailingArray    (17)
#define CENSUS_EnvInfo          (18)
#define CENSUS_EnvLevel         (19)
#define CENSUS_Fluid            (20)
#define CENSUS_GlobalInfo       (21)
#define CENSUS_SaveState        (22)
#define CENSUS_BoxCell          (23) /* Pointer-free 128-bit Box payload. */
#define CENSUS_ScalarStorage    (28) /* Shared reserved pointer-free payload kind. */
/*      CENSUS_Limit            (31) [OB_Max] */

/*****************************************************************************
 *
 * :: Helpers for TrailingArrays
 *
 ****************************************************************************/

#define fiNARY  5
#define fiNARYNew(type, itype, n)                                       \
        ((type *)fi0Alloc(                                              \
                sizeof(type)+(n)*sizeof(itype)-fiNARY*sizeof(itype),    \
                CENSUS_TrailingArray))

/* Same extent/alignment and single evaluation as traced trailing allocation. */
#define fiNARYNewScalar(type, itype, n)                                \
        ((type *)fi0AllocScalar(                                      \
                sizeof(type)+(n)*sizeof(itype)-fiNARY*sizeof(itype)))

/*****************************************************************************
 *
 * :: FOAM operations -- expression versions
 *
 ****************************************************************************/

extern double *fiAlloc          (unsigned long);
extern double *fi0Alloc         (unsigned long, int);
extern double *fi0AllocScalar   (unsigned long);
extern double *fi0RecAlloc      (unsigned long, int);
extern void    fiFree           (Ptr);
/* Newly generated scalar arrays select their class explicitly. Legacy Byte
 * entry points remain traced: older Box/Env wrappers also call them. */
static inline void *fiArrNewScalar(unsigned long bytes)
{
        void *array = fi0AllocScalar(bytes);
        if (bytes) memset(array, 0, bytes);
        return array;
}
#define fiARRNEW_Scalar(r,t,e,n) ((r) = (t)fiArrNewScalar((n)*sizeof(e)))

extern FiChar *fiArrNew_Char    (unsigned long);
extern FiBool *fiArrNew_Bool    (unsigned long);
extern FiByte *fiArrNew_Byte    (unsigned long);
extern FiHInt *fiArrNew_HInt    (unsigned long);
extern FiSInt *fiArrNew_SInt    (unsigned long);
extern FiSFlo *fiArrNew_SFlo    (unsigned long);
extern FiDFlo *fiArrNew_DFlo    (unsigned long);
extern FiWord *fiArrNew_Word    (unsigned long);
static inline FiBox *fiArrNew_Box(unsigned long n) { return (FiBox *)fiArrNew_Byte(n * sizeof(FiBox)); }
#define fiARRNEW_Box(r,t,n) ((r) = (t)fiArrNew_Box(n))
static inline FiEnv *fiArrNew_Env(unsigned long n) { return (FiEnv *)fiArrNew_Byte(n * sizeof(FiEnv)); }
#define fiARRNEW_Env(r,t,n) ((r) = (t)fiArrNew_Env(n))
static inline FiBits1 *fiArrNew_Bits1(unsigned long n) { return (FiBits1 *)fiArrNew_Byte(n * sizeof(FiBits1)); }
#define fiARRNEW_Bits1(r,t,n) ((r) = (t)fiArrNew_Bits1(n))
static inline FiBits2 *fiArrNew_Bits2(unsigned long n) { return (FiBits2 *)fiArrNew_Byte(n * sizeof(FiBits2)); }
#define fiARRNEW_Bits2(r,t,n) ((r) = (t)fiArrNew_Bits2(n))
static inline FiBits4 *fiArrNew_Bits4(unsigned long n) { return (FiBits4 *)fiArrNew_Byte(n * sizeof(FiBits4)); }
#define fiARRNEW_Bits4(r,t,n) ((r) = (t)fiArrNew_Bits4(n))
static inline FiBits8 *fiArrNew_Bits8(unsigned long n) { return (FiBits8 *)fiArrNew_Byte(n * sizeof(FiBits8)); }
#define fiARRNEW_Bits8(r,t,n) ((r) = (t)fiArrNew_Bits8(n))
#define fiArrNew_Int8 fiArrNew_Bits8
#define fiARRNEW_Int8 fiARRNEW_Bits8
static inline FiBits16 *fiArrNew_Bits16(unsigned long n) { return (FiBits16 *)fiArrNew_Byte(n * sizeof(FiBits16)); }
#define fiARRNEW_Bits16(r,t,n) ((r) = (t)fiArrNew_Bits16(n))
#define fiArrNew_Int16 fiArrNew_Bits16
#define fiARRNEW_Int16 fiARRNEW_Bits16
static inline FiBits32 *fiArrNew_Bits32(unsigned long n) { return (FiBits32 *)fiArrNew_Byte(n * sizeof(FiBits32)); }
#define fiARRNEW_Bits32(r,t,n) ((r) = (t)fiArrNew_Bits32(n))
#define fiArrNew_Int32 fiArrNew_Bits32
#define fiARRNEW_Int32 fiARRNEW_Bits32
static inline FiBits64 *fiArrNew_Bits64(unsigned long n) { return (FiBits64 *)fiArrNew_Byte(n * sizeof(FiBits64)); }
#define fiARRNEW_Bits64(r,t,n) ((r) = (t)fiArrNew_Bits64(n))
#define fiArrNew_Int64 fiArrNew_Bits64
#define fiARRNEW_Int64 fiARRNEW_Bits64
static inline FiBits128 *fiArrNew_Bits128(unsigned long n) { return (FiBits128 *)fiArrNew_Byte(n * sizeof(FiBits128)); }
#define fiARRNEW_Bits128(r,t,n) ((r) = (t)fiArrNew_Bits128(n))
#define fiArrNew_Int128 fiArrNew_Bits128
#define fiARRNEW_Int128 fiARRNEW_Bits128

extern FiPtr  *fiArrNew_Ptr     (unsigned long);
extern FiNil  *fiArrNew_Nil     (unsigned long);
extern FiRec  *fiArrNew_Rec     (unsigned long);
extern FiArr  *fiArrNew_Arr     (unsigned long);
extern FiArb  *fiArrNew_Arb     (unsigned long);
extern FiRRec *fiArrNew_RRec    (unsigned long);
extern FiTR   *fiArrNew_TR      (unsigned long);
extern FiBInt *fiArrNew_BInt    (unsigned long);
extern FiClos *fiArrNew_Clos    (unsigned long);

#define         fiNil           ((Ptr) 0)
#define         fiPtrIsNil(p)   ((p) == 0)
#define         fiPtrMagicEQ(p,q) ((p) == (q))

extern FiChar   fiCharMin       (void);
extern FiChar   fiCharMax       (void);
extern FiBool   fiCharIsDigit   (FiChar);
extern FiBool   fiCharIsLetter  (FiChar);
extern FiChar   fiCharLower     (FiChar);
extern FiChar   fiCharUpper     (FiChar);


extern FiSFlo   fiSFloMin       (void);
extern FiSFlo   fiSFloMax       (void);
extern FiSFlo   fiSFloEpsilon   (void);
extern FiSFlo   fiSFloPrev      (FiSFlo);
extern FiSFlo   fiSFloNext      (FiSFlo);
extern FiSFlo   fiSFloTimesPlus (FiSFlo, FiSFlo, FiSFlo);
extern FiSFlo   fiSFloRPlus     (FiSFlo, FiSFlo, FiSInt);
extern FiSFlo   fiSFloRMinus    (FiSFlo, FiSFlo, FiSInt);
extern FiSFlo   fiSFloRTimes    (FiSFlo, FiSFlo, FiSInt);
extern FiSFlo   fiSFloRTimesPlus (FiSFlo,FiSFlo, FiSFlo, FiSInt);
extern FiSFlo   fiSFloRDivide   (FiSFlo, FiSFlo, FiSInt);
extern FiBInt   fiSFloTruncate  (FiSFlo);
extern FiSFlo   fiSFloFraction  (FiSFlo);
extern FiBInt   fiSFloRound     (FiSFlo, FiSInt);
extern void     fiSFloDissemble (FiSFlo, FiBool *, FiSInt *, FiWord *);
extern FiSFlo   fiSFloAssemble  (FiBool, FiSInt, FiWord);
extern FiBInt   fiSFloExponent  (FiSFlo);
extern FiBInt   fiSFloMantissa  (FiSFlo);

extern FiDFlo   fiDFloMin       (void);
extern FiDFlo   fiDFloMax       (void);
extern FiDFlo   fiDFloEpsilon   (void);
extern FiDFlo   fiDFloPrev      (FiDFlo);
extern FiDFlo   fiDFloNext      (FiDFlo);
extern FiDFlo   fiDFloTimesPlus (FiDFlo, FiDFlo, FiDFlo);
extern FiDFlo   fiDFloRPlus     (FiDFlo, FiDFlo, FiSInt);
extern FiDFlo   fiDFloRMinus    (FiDFlo, FiDFlo, FiSInt);
extern FiDFlo   fiDFloRTimes    (FiDFlo, FiDFlo, FiSInt);
extern FiDFlo   fiDFloRTimesPlus (FiDFlo,FiDFlo, FiDFlo, FiSInt);
extern FiDFlo   fiDFloRDivide   (FiDFlo, FiDFlo, FiSInt);
extern FiBInt   fiDFloTruncate  (FiDFlo);
extern FiDFlo   fiDFloFraction  (FiDFlo);
extern FiBInt   fiDFloRound     (FiDFlo, FiSInt);
extern void     fiDFloDissemble (FiDFlo,FiBool*,FiSInt*,FiWord*,FiWord*);
extern FiDFlo   fiDFloAssemble  (FiBool, FiSInt, FiWord, FiWord);
extern FiBInt   fiDFloExponent  (FiDFlo);
extern FiBInt   fiDFloMantissa  (FiDFlo);

extern FiByte   fiByteMin       (void);
extern FiByte   fiByteMax       (void);

extern FiHInt   fiHIntMin       (void);
extern FiHInt   fiHIntMax       (void);

extern FiSInt   fiSIntMin       (void);
extern FiSInt   fiSIntMax       (void);
#define         fiSIntTimesPlus(a,b,c) ((a)*(b)+(c))
#define         fiSIntQuo(a,b)  ((a)/(b))
#define         fiSIntRem(a,b)  ((a)%(b))
extern FiSInt   fiSIntMod       (FiSInt, FiSInt);
extern void     fiSIntDivide    (FiSInt, FiSInt, FiSInt *, FiSInt *);
extern FiSInt   fiSIntGcd       (FiSInt, FiSInt);
extern FiSInt   fiSIntTimesMod  (FiSInt, FiSInt, FiSInt);
extern FiSInt   fiSIntTimesModInv (FiSInt, FiSInt, FiSInt, FiDFlo);
extern FiSInt   fiSIntLength    (FiSInt);
#define         fiSIntBit(n,i)  (!!((n) & (1L << (i))))

#ifndef OPT_NoDoubleOps

extern void     fiWordTimesDouble  (FiWord, FiWord,
                                         FiWord *, FiWord *);
extern void     fiWordDivideDouble (FiWord, FiWord, FiWord,
                                         FiWord *, FiWord *, FiWord *);
#endif


extern void     fiWordPlusStep     (FiWord, FiWord, FiWord,
                                         FiWord *, FiWord *);
extern void     fiWordTimesStep    (FiWord, FiWord, FiWord, FiWord,
                                         FiWord *, FiWord *);
extern FiBInt   fiBIntFrPlacev  (int, unsigned long, FiBIntS *);
extern FiBInt   fiBIntFrInt     (long);
extern FiBInt   fiBInt0         (void);
extern FiBInt   fiBInt1         (void);
extern FiBInt   fiBIntNew       (long);
extern FiBool   fiBIntIsSingle  (FiBInt);
extern FiBool   fiBIntIsZero    (FiBInt);
extern FiBool   fiBIntIsNeg     (FiBInt);
extern FiBool   fiBIntIsPos     (FiBInt);
extern FiBool   fiBIntIsEven    (FiBInt);
extern FiBool   fiBIntIsOdd     (FiBInt);
extern FiBool   fiBIntEQ        (FiBInt, FiBInt);
extern FiBool   fiBIntNE        (FiBInt, FiBInt);
extern FiBool   fiBIntLT        (FiBInt, FiBInt);
extern FiBool   fiBIntLE        (FiBInt, FiBInt);
extern FiBInt   fiBIntNegate    (FiBInt);
extern FiBInt   fiBIntPlus      (FiBInt, FiBInt);
extern FiBInt   fiBIntMinus     (FiBInt, FiBInt);
extern FiBInt   fiBIntTimes     (FiBInt, FiBInt);
extern FiBInt   fiBIntTimesPlus (FiBInt, FiBInt, FiBInt);
extern FiSInt   fiBIntLength    (FiBInt);
extern FiBInt   fiBIntShiftUp   (FiBInt, FiSInt);
extern FiBInt   fiBIntShiftDn   (FiBInt, FiSInt);
extern FiBInt   fiBIntShiftRem  (FiBInt, FiSInt);
extern FiBool   fiBIntBit       (FiBInt, FiSInt);
extern FiBInt   fiBIntMod       (FiBInt, FiBInt);
extern FiBInt   fiBIntQuo       (FiBInt, FiBInt);
extern FiBInt   fiBIntRem       (FiBInt, FiBInt);
extern void     fiBIntDivide    (FiBInt, FiBInt, FiBInt *, FiBInt *);
extern FiBInt   fiBIntGcd       (FiBInt, FiBInt);
extern FiBInt   fiBIntSIPower   (FiBInt, FiSInt);
extern FiBInt   fiBIntBIPower   (FiBInt, FiBInt);
extern FiBInt   fiBIntPowerMod  (FiBInt, FiBInt, FiBInt);
extern void     fiBIntFree      (FiBInt);
extern char *   fiBIntToString  (FiBInt);
extern void     fiBIntInit      (void);

#define         fiSFloToDFlo(v) ((FiDFlo)(v))
#define         fiDFloToSFlo(v) ((FiSFlo)(v))
#define         fiByteToSInt(v) ((FiSInt)(v))
#define         fiSIntToByte(v) ((FiByte)(v))
#define         fiHIntToSInt(v) ((FiSInt)(v))
#define         fiSIntToHInt(v) ((FiHInt)(v))
extern FiBInt   fiSIntToBInt    (FiSInt);
extern FiSInt   fiBIntToSInt    (FiBInt);
#define         fiSIntToSFlo(v) ((FiSFlo)(v))
#define         fiSIntToDFlo(v) ((FiDFlo)(v))
extern FiSFlo   fiBIntToSFlo    (FiBInt);
extern FiDFlo   fiBIntToDFlo    (FiBInt);
#define         fiPtrToSInt(v)  ((FiSInt)(v))
#define         fiSIntToPtr(v)  ((FiPtr) (v))
#define         fiPtrNil        ((FiPtr) 0)

extern FiSInt   fiFormatSFlo    (FiSFlo, FiArr, FiSInt);
extern FiSInt   fiFormatDFlo    (FiDFlo, FiArr, FiSInt);
extern FiSInt   fiFormatSInt    (FiSInt, FiArr, FiSInt);
extern FiSInt   fiFormatBInt    (FiBInt, FiArr, FiSInt);

extern void     fiScanSFlo      (FiArr, FiSInt, FiSFlo *, FiSInt *);
extern void     fiScanDFlo      (FiArr, FiSInt, FiDFlo *, FiSInt *);
extern void     fiScanSInt      (FiArr, FiSInt, FiSInt *, FiSInt *);
extern void     fiScanBInt      (FiArr, FiSInt, FiBInt *, FiSInt *);

extern FiSFlo   fiArrToSFlo     (FiArr);
extern FiDFlo   fiArrToDFlo     (FiArr);
extern FiSInt   fiArrToSInt     (FiArr);
extern FiBInt   fiArrToBInt     (FiArr);
extern FiWord   fiScanSmallIntFrString  (const char *, FiWord, FiWord);

/* Immutable link/build capabilities, independent of host backend identity.
 * Explicit GMP adapters supply fiGmpProviderAvailable and retain a real GMP
 * dependency; merely installed headers/libraries do not enable the capability.
 * The provider returns canonical Bool0/1; this boundary does not normalize a
 * noncanonical foreign Boolean payload. */
extern FiBool   fiHostHasGmpProvider(void);
extern FiBool   fiHostUsesBdwGc(void);
extern FiBool   fiGmpProviderAvailable(void);
extern FiWord   fiPlatformRTE   (void);
extern FiWord   fiPlatformOS    (void);

extern FiWord   fiHalt          (FiSInt); /* Does not return. */

extern void     fiSetDebugVar   (FiWord);
extern FiWord   fiGetDebugVar   (void);
extern void     fiSetDebugger   (FiWord event, FiWord v);
extern FiWord   fiGetDebugger   (FiWord event);

extern FiWord   fiStrHash       (FiWord);

extern FiPtr    fiListNil       (void);
extern FiBool   fiListEmptyP    (FiPtr);
extern FiWord   fiListHead      (FiPtr);
extern FiPtr    fiListTail      (FiPtr);
extern FiPtr    fiListCons      (FiWord, FiPtr);

/*****************************************************************************
 *
 * :: FOAM operations -- statement versions
 *
 ****************************************************************************/

#define fi_ALLOC(r,t,a)              ((r) = (t) fiAlloc((unsigned long) (a)))
#define fiARRNEW_Char(r,t,i)         ((r) = (t) fiArrNew_Char(i))
#define fiARRNEW_Bool(r,t,i)         ((r) = (t) fiArrNew_Bool(i))
#define fiARRNEW_Byte(r,t,i)         ((r) = (t) fiArrNew_Byte(i))
#define fiARRNEW_HInt(r,t,i)         ((r) = (t) fiArrNew_HInt(i))
#define fiARRNEW_SInt(r,t,i)         ((r) = (t) fiArrNew_SInt(i))
#define fiARRNEW_SFlo(r,t,i)         ((r) = (t) fiArrNew_SFlo(i))
#define fiARRNEW_DFlo(r,t,i)         ((r) = (t) fiArrNew_DFlo(i))
#define fiARRNEW_Word(r,t,i)         ((r) = (t) fiArrNew_Word(i))
#define fiARRNEW_Ptr(r,t,i)          ((r) = (t) fiArrNew_Ptr(i))
#define fiARRNEW_Nil(r,t,i)          ((r) = (t) fiArrNew_Nil(i))
#define fiARRNEW_Rec(r,t,i)          ((r) = (t) fiArrNew_Rec(i))
#define fiARRNEW_Arr(r,t,i)          ((r) = (t) fiArrNew_Arr(i))
#define fiARRNEW_Arb(r,t,i)          ((r) = (t) fiArrNew_Arb(i))
#define fiARRNEW_RRec(r,t,i)         ((r) = (t) fiArrNew_RRec(i))
#define fiARRNEW_TR(r,t,i)           ((r) = (t) fiArrNew_TR(i))
#define fiARRNEW_BInt(r,t,i)         ((r) = (t) fiArrNew_BInt(i))
#define fiARRNEW_Clos(r,t,i)         ((r) = (t) fiArrNew_Clos(i))

#define fiPTR_IS_NIL(r,t,p)          ((r) = (t)((FiPtr) (p) == (FiPtr) 0))
#define fiPTR_MAGIC_EQ(r,t,p,q)      ((r) = (t)((FiPtr) (p) == (FiPtr) (q)))

#define fiCHAR_MIN(r,t)              ((r) = (t) fiCharMin())
#define fiCHAR_MAX(r,t)              ((r) = (t) fiCharMax())
#define fiCHAR_IS_DIGIT(r,t,c)       ((r) = (t) fiCharIsDigit(c))
#define fiCHAR_IS_LETTER(r,t,c)      ((r) = (t) fiCharIsLetter(c))
#define fiCHAR_LOWER(r,t,c)          ((r) = (t) fiCharLower(c))
#define fiCHAR_UPPER(r,t,c)          ((r) = (t) fiCharUpper(c))

#define fiSFLO_MIN(r,t)              ((r) = (t) fiSFloMin())
#define fiSFLO_MAX(r,t)              ((r) = (t) fiSFloMax())
#define fiSFLO_EPSILON(r,t)          ((r) = (t) fiSFloEpsilon())
#define fiSFLO_PREV(r,t,a)           ((r) = (t) fiSFloPrev(a))
#define fiSFLO_NEXT(r,t,a)           ((r) = (t) fiSFloNext(a))
#define fiSFLO_TIMES_PLUS(r,t,a,b,c) ((r) = (t) fiSFloTimesPlus(a,b,c))
#define fiSFLO_R_PLUS(r,t,a,b,d)     ((r) = (t) fiSFloRPlus(a,b,d))
#define fiSFLO_R_MINUS(r,t,a,b,d)    ((r) = (t) fiSFloRMinus(a,b,d))
#define fiSFLO_R_TIMES(r,t,a,b,d)    ((r) = (t) fiSFloRTimes(a,b,d))
#define fiSFLO_R_TIMES_PLUS(r,t,a,b,c,d)((r) = (t) fiSFloRTimesPlus(a,b,c,d))
#define fiSFLO_R_DIVIDE(r,t,a,b,d)   ((r) = (t) fiSFloRDivide(a,b,d))

#define fiWORD_FR_SFLO(r,a)   {FiSFlo fi_tmp = (a); (r) = *(FiWord *)(&fi_tmp); }
#define fiSFLO_FR_WORD(r,a)   {FiWord fi_tmp = (a); (r) = *(FiSFlo *)(&fi_tmp);}

#define fiDFLO_MIN(r,t)              ((r) = (t) fiDFloMin())
#define fiDFLO_MAX(r,t)              ((r) = (t) fiDFloMax())
#define fiDFLO_EPSILON(r,t)          ((r) = (t) fiDFloEpsilon())
#define fiDFLO_PREV(r,t,a)           ((r) = (t) fiDFloPrev(a))
#define fiDFLO_NEXT(r,t,a)           ((r) = (t) fiDFloNext(a))
#define fiDFLO_TIMES_PLUS(r,t,a,b,c) ((r) = (t) fiDFloTimesPlus(a,b,c))
#define fiDFLO_R_PLUS(r,t,a,b,d)     ((r) = (t) fiDFloRPlus(a,b,d))
#define fiDFLO_R_MINUS(r,t,a,b,d)    ((r) = (t) fiDFloRMinus(a,b,d))
#define fiDFLO_R_TIMES(r,t,a,b,d)    ((r) = (t) fiDFloRTimes(a,b,d))
#define fiDFLO_R_TIMES_PLUS(r,t,a,b,c,d)((r) = (t) fiDFloRTimesPlus(a,b,c,d))
#define fiDFLO_R_DIVIDE(r,t,a,b,d)   ((r) = (t) fiDFloRDivide(a,b,d))

#define fiBYTE_MIN(r,t)              ((r) = (t) fiByteMin())
#define fiBYTE_MAX(r,t)              ((r) = (t) fiByteMax())

#define fiHINT_MIN(r,t)              ((r) = (t) fiHIntMin())
#define fiHINT_MAX(r,t)              ((r) = (t) fiHIntMax())

#define fiSINT_MIN(r,t)              ((r) = (t) fiSIntMin())
#define fiSINT_MAX(r,t)              ((r) = (t) fiSIntMax())
#define fiSINT_TIMES_PLUS(r,t,a,b,c) ((r) = (t) fiSIntTimesPlus(a,b,c))
#define fiSINT_MOD(r,t,a,b)          ((r) = (t) fiSIntMod(a,b))
#define fiSINT_QUO(r,t,a,b)          ((r) = (t) fiSIntQuo(a,b))
#define fiSINT_REM(r,t,a,b)          ((r) = (t) fiSIntRem(a,b))
#define fiSINT_GCD(r,t,a,b)          ((r) = (t) fiSIntGcd(a,b))
#define fiSINT_LENGTH(r,t,si)        ((r) = (t) fiSIntLength(si))
#define fiSINT_BIT(r,t,a,b)          ((r) = (t) fiSIntBit(a,b))
#define fiSINT_TIMES_MOD(r,t,a,b,n)  ((r) = (t) fiSIntTimesMod(a,b,n))
#define fiSINT_TIMES_MOD_INV(r,t,a,b,n,ni)\
                                     ((r) = (t) fiSIntTimesModInv(a,b,n,ni))

#define fiBINT_FR_PLACEV(r,t,b,l,s)  ((r) = (t) fiBIntFrPlacev(b,l,s))
#define fiBINT_FR_INT(r,t,i)         ((r) = (t) fiBIntFrInt(i))
#define fiBINT_0(r,t)                ((r) = (t) fiBInt0())
#define fiBINT_1(r,t)                ((r) = (t) fiBInt1())
#define fiBINT_NEW(r,t,i)            ((r) = (t) fiBIntNew(i))
#define fiBINT_IS_ZERO(r,t,b)        ((r) = (t) fiBIntIsZero(b))
#define fiBINT_IS_NEG(r,t,b)         ((r) = (t) fiBIntIsNeg(b))
#define fiBINT_IS_POS(r,t,b)         ((r) = (t) fiBIntIsPos(b))
#define fiBINT_IS_EVEN(r,t,b)        ((r) = (t) !fiBIntBit(b, (FiSInt) 0))
#define fiBINT_IS_ODD(r,t,b)         ((r) = (t) fiBIntBit(b, (FiSInt) 0))
#define fiBINT_IS_SINGLE(r,t,b)      ((r) = (t) fiBIntIsSingle(b))
#define fiBINT_LE(r,t,a,b)           ((r) = (t) fiBIntLE(a,b))
#define fiBINT_EQ(r,t,a,b)           ((r) = (t) fiBIntEQ(a,b))
#define fiBINT_LT(r,t,a,b)           ((r) = (t) fiBIntLT(a,b))
#define fiBINT_NE(r,t,a,b)           ((r) = (t) fiBIntNE(a,b))
#define fiBINT_NEGATE(r,t,b)         ((r) = (t) fiBIntNegate(b))
#define fiBINT_PLUS1(r,t,a)          fiBINT_PLUS(r, t, a, fiBInt1())
#define fiBINT_MINUS1(r,t,a)         fiBINT_MINUS(r, t, a, fiBInt1())
#define fiBINT_PLUS(r,t,a,b)         ((r) = (t) fiBIntPlus(a,b))
#define fiBINT_MINUS(r,t,a,b)        ((r) = (t) fiBIntMinus(a,b))
#define fiBINT_TIMES(r,t,a,b)        ((r) = (t) fiBIntTimes(a,b))
#define fiBINT_TIMES_PLUS(r,t,a,b,c) ((r) = (t) fiBIntTimesPlus(a,b,c))
#define fiBINT_LENGTH(r,t,b)         ((r) = (t) fiBIntLength(b))
#define fiBINT_SHIFT_UP(r,t,a,i)     ((r) = (t) fiBIntShiftUp(a,i))
#define fiBINT_SHIFT_DN(r,t,a,i)     ((r) = (t) fiBIntShiftDn(a,i))
#define fiBINT_BIT(r,t,a,i)          ((r) = (t) fiBIntBit(a,i))
#define fiBINT_MOD(r,t,a,b)          ((r) = (t) fiBIntMod(a,b))
#define fiBINT_QUO(r,t,a,b)          ((r) = (t) fiBIntQuo(a,b))
#define fiBINT_REM(r,t,a,b)          ((r) = (t) fiBIntRem(a,b))
#define fiBINT_GCD(r,t,a,b)          ((r) = (t) fiBIntGcd(a,b))
#define fiBINT_SI_POWER(r,t,a,b)     ((r) = (t) fiBIntSIPower(a,b))
#define fiBINT_BI_POWER(r,t,a,b)     ((r) = (t) fiBIntBIPower(a,b))
#define fiBINT_POWER_MOD(r,t,a,b,c)  ((r) = (t) fiBIntPowerMod(a,b,c))

#define fiSFLO_TO_DFLO(r,t,l)        ((r) = (t) fiSFloToDFlo(l))
#define fiDFLO_TO_SFLO(r,t,l)        ((r) = (t) fiDFloToSFlo(l))
#define fiBYTE_TO_SINT(r,t,l)        ((r) = (t) fiByteToSInt(l))
#define fiSINT_TO_BYTE(r,t,l)        ((r) = (t) fiSIntToByte(l))
#define fiHINT_TO_SINT(r,t,l)        ((r) = (t) fiHIntToSInt(l))
#define fiSINT_TO_HINT(r,t,l)        ((r) = (t) fiSIntToHInt(l))
#define fiSINT_TO_BINT(r,t,l)        ((r) = (t) fiSIntToBInt(l))
#define fiBINT_TO_SINT(r,t,l)        ((r) = (t) fiBIntToSInt(l))
#define fiSINT_TO_SFLO(r,t,l)        ((r) = (t) fiSIntToSFlo(l))
#define fiSINT_TO_DFLO(r,t,l)        ((r) = (t) fiSIntToDFlo(l))
#define fiBINT_TO_SFLO(r,t,l)        ((r) = (t) fiBIntToSFlo(l))
#define fiBINT_TO_DFLO(r,t,l)        ((r) = (t) fiBIntToDFlo(l))
#define fiPTR_TO_SINT(r,t,l)         ((r) = (t) fiPtrToSInt(l))
#define fiSINT_TO_PTR(r,t,l)         ((r) = (t) fiSIntToPtr(l))

#define fiFORMAT_SFLO(r,t,s,w,si)    ((r) = (t) fiFormatSFlo(s,(FiArr)w,si))
#define fiFORMAT_DFLO(r,t,d,w,si)    ((r) = (t) fiFormatDFlo(d,(FiArr)w,si))
#define fiFORMAT_SINT(r,t,a,w,b)     ((r) = (t) fiFormatSInt(a,(FiArr)w,b))
#define fiFORMAT_BINT(r,t,b,w,si)    ((r) = (t) fiFormatBInt(b,(FiArr)w,si))

#define fiARR_TO_SFLO(r,t,v)         ((r) = (t) fiArrToSFlo((FiArr)v))
#define fiARR_TO_DFLO(r,t,v)         ((r) = (t) fiArrToDFlo((FiArr)v))
#define fiARR_TO_SINT(r,t,v)         ((r) = (t) fiArrToSInt((FiArr)v))
#define fiARR_TO_BINT(r,t,v)         ((r) = (t) fiArrToBInt((FiArr)v))

#define fiHALT(r,t,i)                ((r) = (t) fiHalt(i))

#define fiLIST_NIL(r,t)              ((r) = (t) ((FiPtr)0))
#define fiLIST_EMPTYP(r,t,l)         ((r) = (t) !(l))
#define fiLIST_HEAD(r,t,l)           ((r) = (t) (((FiList *)l)->data))
#define fiLIST_TAIL(r,t,l)           ((r) = (t) ((((FiList *)l)->next)))

/******************************************************************************
 *
 * :: [S|D]Float Rounding Directions.
 *
 *****************************************************************************/

#define fiRoundZero()           0
#define fiRoundNearest()        1
#define fiRoundUp()             2
#define fiRoundDown()           3
#define fiRoundDontCare()       4

#define FI_ROUND_ZERO(x,t)      ((x) = (t) fiRoundZero())
#define FI_ROUND_NEAREST(x,t)   ((x) = (t) fiRoundNearest())
#define FI_ROUND_UP(x,t)        ((x) = (t) fiRoundUp())
#define FI_ROUND_DOWN(x,t)      ((x) = (t) fiRoundDown())
#define FI_ROUND_DONT_CARE(x,t) ((x) = (t) fiRoundDontCare())

#define fiSFLO_TRUNC(x)         (fiSFloTruncate(x))
#define fiSFLO_ROUND_DOWN(x)    (fiSFloRound((x), fiRoundDown()))
#define fiSFLO_ROUND_UP(x)      (fiSFloRound((x), fiRoundUp()))
#define fiSFLO_ROUND_ZERO(x)    (fiSFloRound((x), fiRoundZero()))
#define fiSFLO_ROUND_NEAREST(x) (fiSFloRound((x), fiRoundNearest()))
#define fiSFLO_ROUND(x)         (fiSFloRound((x), fiRoundDontCare()))

#define fiDFLO_TRUNC(x)         (fiDFloTruncate(x))
#define fiDFLO_ROUND_DOWN(x)    (fiDFloRound((x), fiRoundDown()))
#define fiDFLO_ROUND_UP(x)      (fiDFloRound((x), fiRoundUp()))
#define fiDFLO_ROUND_ZERO(x)    (fiDFloRound((x), fiRoundZero()))
#define fiDFLO_ROUND_NEAREST(x) (fiDFloRound((x), fiRoundNearest()))
#define fiDFLO_ROUND(x)         (fiDFloRound((x), fiRoundDontCare()))

/* Here lieth the ieee754 stuff */
void   fiInitialiseFpu            (void);
FiWord fiIeeeGetRoundingMode      (void);
FiWord fiIeeeSetRoundingMode      (FiWord s);
FiWord fiIeeeGetEnabledExceptions (void);
FiWord fiIeeeSetEnabledExceptions (FiWord s);
FiWord fiIeeeGetExceptionStatus   (void);
FiWord fiIeeeSetExceptionStatus   (FiWord s);
FiWord fiDoubleHexPrintToString   (FiWord f);

/******************************************************************************
 *
 * :: Raw-record type tags.
 *
 *****************************************************************************/

#define fiTypeInt8()            (-1)
#define fiTypeInt16()           (-2)
#define fiTypeInt32()           (-3)
#define fiTypeInt64()           (-4)
#define fiTypeInt128()          (-5)

#define fiTypeNil()             ( 0)
#define fiTypeChar()            ( 1)
#define fiTypeBool()            ( 2)
#define fiTypeByte()            ( 3)
#define fiTypeHInt()            ( 4)
#define fiTypeSInt()            ( 5)
#define fiTypeBInt()            ( 6)
#define fiTypeSFlo()            ( 7)
#define fiTypeDFlo()            ( 8)
#define fiTypeWord()            ( 9)
#define fiTypeClos()            (10)
#define fiTypePtr()             (11)
#define fiTypeRec()             (12)
#define fiTypeArr()             (14)
#define fiTypeTR()              (15)

/* Fixed-width compatibility queries use the implemented BitsN storage. */
#define fiSizeOfInt8()          1
#define fiSizeOfInt16()         2
#define fiSizeOfInt32()         4
#define fiSizeOfInt64()         8
#define fiSizeOfInt128()        16

#define fiSizeOfNil()           sizeof(FiNil)
#define fiSizeOfChar()          sizeof(FiChar)
#define fiSizeOfBool()          sizeof(FiBool)
#define fiSizeOfByte()          sizeof(FiByte)
#define fiSizeOfHInt()          sizeof(FiHInt)
#define fiSizeOfSInt()          sizeof(FiSInt)
#define fiSizeOfBInt()          sizeof(FiBInt)
#define fiSizeOfSFlo()          sizeof(FiSFlo)
#define fiSizeOfDFlo()          sizeof(FiDFlo)
#define fiSizeOfWord()          sizeof(FiWord)
#define fiSizeOfClos()          sizeof(FiClos)
#define fiSizeOfPtr()           sizeof(FiPtr)
#define fiSizeOfRec()           sizeof(FiRec)
#define fiSizeOfArr()           sizeof(FiArr)
#define fiSizeOfTR()            sizeof(FiTR)

/******************************************************************************
 *
 * :: Fluids
 *
 *****************************************************************************/

struct fiFluidStack {
        FiWord value;
        char *tag;
        struct fiFluidStack *prev;
};

enum { FI_DYN_FLUID = 1, FI_DYN_CATCH = 2, FI_DYN_PROTECT = 3,
       FI_DYN_ACTION = 4 };
enum { FI_DYN_ACTION_NONE = 0, FI_DYN_ACTION_PENDING = 1,
       FI_DYN_ACTION_RUNNING = 2, FI_DYN_ACTION_DONE = 3 };
struct _FiDynamicScope {
        FiDynamicScope previous;
        FiFluidStack savedFluid;
        FiState owner;
        /* Optional nullary uniform closure executed before savedFluid is
         * restored. The closure remains reachable through this heap record. */
        FiClos action;
        int kind;
        int actionStatus;
        bool linked;
        bool finalizerPending;
};
extern FiDynamicScope fiDynamicScopeEnter(int kind);
extern void fiDynamicScopeRegisterAction(FiDynamicScope scope, FiClos action);
extern void fiDynamicScopeLeave(FiDynamicScope scope);
extern void fiDynamicScopeUnwindTo(FiDynamicScope scope);
extern void fiRestoreProtectState0(FiState state);
extern void fiDynamicScopeDetachFinalizer(FiDynamicScope scope);
extern void fiDynamicScopeRunFinalizer(FiDynamicScope scope);

typedef FiFluidStack FiFluid;

#define fiGlobalFluidStack (fiThreadState.fluidStack)

#define fiOpenFluidLevel() \
        FiFluidStack local = fiGlobalFluidStack;

#define fiCloseFluidLevel() \
        fiGlobalFluidStack = local;

extern  FiFluid fiAddFluid (char *);
extern  FiWord  fiFluidCell(FiWord);
extern  void    fiSetFluid      (FiFluid, FiWord);
extern  void    fiKillFluid     (FiFluid);
FiWord  fiFluidValue    (FiFluid);

FiFluid fiGetFluid      (char *);

/* Only wide typed bindings need an indirect value. The canonical fluid
 * remains a Word, name and previous-binding pointer; readers and ordinary
 * calls acquire no allocation or scope bookkeeping. Reuse the existing
 * managed, aligned Bits128 storage, one cell per binding (not per write). */
static inline FiFluid fiAddFluidBits128(char *name)
{
        FiFluid binding = fiAddFluid(name);
        binding->value = (FiWord)fiArrNew_Bits128(1);
        return binding;
}


/******************************************************************************
 *
 * :: Interface to the store management
 *
 *****************************************************************************/

/* Taken from store.h: move into axlobs.h or similar */
extern  void    fiStoForceGC            (void);
extern  FiBool  fiStoInHeap             (FiPtr);
extern  FiSInt  fiStoIsWritable         (FiPtr);
extern  FiSInt  fiStoMarkObject         (FiPtr);
extern  FiWord  fiStoRecode             (FiPtr, FiSInt);
extern  void    fiStoNewObject          (FiSInt, FiBool);
extern  void    fiStoATracer            (FiSInt, FiClos);
extern  void    fiStoCTracer            (FiSInt, FiWord);
extern  void    fiStoShow               (FiSInt);
extern  int     fiStoShowArgs           (FiPtr);


/******************************************************************************
 *
 * :: State Mangler...
 *
 *****************************************************************************/

#if 1

#include <setjmp.h>

struct _FiState {
        FiWord          tag;

        struct _FiState *next;
        /* Temporary --- used while jumping */
        FiWord          target;
        FiWord          value;

        /* "State" */
        /* Could think about making this a list of foam closures.
         *  This way, people could write their own dynamic scope
         *  manipulators.  Rome wasn't burnt in a day...
         */
        int             nStates;
        void          **states;
        FiDynamicScope dynamicScope;
        jmp_buf         machineState;

};
typedef struct _FiState FiStateBox;

#define fiGlobStates (fiThreadState.stateChain)
extern void         fiJump (FiWord tag);
extern void         fiRestoreState0 (FiState state);
extern void         fiSaveState0 (FiState state);
extern void         fiSaveStateKind0 (FiState state, int kind);
extern void         fiUnwind (FiWord, FiWord);
extern void         fiUnhandledException _of_ ((FiWord));
extern void         fiRegisterStateFns _of_ ((void *(*)(void), void (*)(void *)));

#define fiRestoreState(x) fiRestoreState0(x)
#define fiSaveState(state) \
        (fiSaveState0(state), setjmp(state->machineState))
#define fiSaveStateKind(state, kind) \
        (fiSaveStateKind0(state, kind), setjmp(state->machineState))

#define fiDeclareNewState(name) \
        FiStateBox frobnitz; \
        FiState name = &frobnitz;

#define fiProtectDo(expr, prot) \
{                                                       \
        fiDeclareNewState(state);                       \
        FiDynamicScope __fiProtectScope;                \
/**/                                                    \
        if (!fiSaveStateKind(state, FI_DYN_PROTECT)) {  \
                /* 1st time through */                  \
                __fiProtectScope = state->dynamicScope; \
                expr;                                   \
                fiRestoreProtectState0(state);          \
                fiDynamicScopeRunFinalizer(__fiProtectScope); \
                prot;                                   \
        }                                               \
        else { /* boing */                              \
                __fiProtectScope = state->dynamicScope; \
                fiRestoreProtectState0(state);          \
                fiDynamicScopeRunFinalizer(__fiProtectScope); \
                prot;                                   \
                fiUnwind(state->target, state->value);  \
        }                                               \
}

#define fiProtect(res, expr, prot) fiProtectDo((res) = (expr), prot)

#define fiBlock(ok, val, exn, expr)                             \
{                                                               \
        fiDeclareNewState(state);                               \
                                                                \
        if (!fiSaveStateKind(state, FI_DYN_CATCH)) {            \
                /* 1st time through */                          \
                val = expr;                                     \
                fiRestoreState(state);                          \
                ok = 1;                                         \
        }                                                       \
        else {  /* should look for additional protects  */      \
                fiRestoreState(state);                          \
                if (state->target != (FiWord) state) {          \
                        fiUnwind(state->target, state->value);  \
                }                                               \
                exn = state->value;                             \
                ok = 0;                                         \
        }                                                       \
}

#define fiVoidBlock(ok, exn, expr)                              \
{                                                               \
        fiDeclareNewState(state);                               \
                                                                \
        if (!fiSaveStateKind(state, FI_DYN_CATCH)) {            \
                /* 1st time through */                          \
                expr;                                           \
                fiRestoreState(state);                          \
                ok = 1;                                         \
        }                                                       \
        else {  /* should look for additional protects  */      \
                fiRestoreState(state);                          \
                if (state->target != (FiWord) state) {          \
                        fiUnwind(state->target, state->value);  \
                }                                               \
                exn = state->value;                             \
                ok = 0;                                         \
        }                                                       \
}

/* Use this for reporting errors - Word argument means we can import {<name>:MutString->()} */
extern void fiRaiseException (FiWord);

#endif

/******************************************************************************
 *
 * :: Callbacks to error routines, etc.
 *
 *****************************************************************************/

void fiRuntimeError  (char *, char *);

/******************************************************************************
 *
 * :: Globals linking
 *
 *****************************************************************************/

void    fiExportGlobalFun       (const char *, Ptr, int);
void    fiImportGlobalFun       (const char *, Ptr *);

#define fiExportGlobal(name, x) fiExportGlobalFun(name, (Ptr) &x, sizeof(x))
#define fiImportGlobal(name, x) fiImportGlobalFun(name, (Ptr *) &x)

/******************************************************************************
 *
 * :: Dynamic linking and files initialization
 *
 *****************************************************************************/

#define         fiInitModulePrefix      "INIT_"

extern  void    (* fiFileInitializer) (char *);

/******************************************************************************
 *
 * :: Miscellaneous utilities
 *
 *****************************************************************************/

extern FiArb    fiBoxDFlo       (FiDFlo);
extern FiDFlo   fiUnBoxDFlo     (FiArb);

extern FiSFlo   fiWordToSFlo    (FiWord);
extern FiWord   fiSFloToWord    (FiSFlo);

/******************************************************************************
 *
 * :: Raw record operations
 *
 *****************************************************************************/

#define fiRawRecordNew(n,f) \
        (FiRRec)fi0Alloc(((FiSInt *)f)[(FiSInt)n], CENSUS_RRec)

/* Assumes we can perform address arithmetic like this ... */
#define fiRawRecordElt(r,e,f) \
        (FiWord)(((FiSInt)(r)) + ((FiSInt *)f)[(FiSInt)e])

extern FiSInt   fiRawRepSize            (FiSInt);
extern FiPtr    fiRawRecordValues       (FiSInt, ...);

#ifdef __cplusplus
}
#endif

#include "foamc_adapter.h"

/* Guard for native block scheduling, not a claim of complete disjointness.
 * Equal starts with equal element size/stride permit pointwise exact aliasing
 * only when the compiler has separately proved read-before-corresponding-write.
 * Otherwise require disjoint byte envelopes. Actual C lvalue sizeof/address
 * expressions supply layout; no FOAM/header-offset approximation is involved.
 * Integer differences avoid undefined ordering/subtraction of unrelated C
 * pointers. Reject overflowing envelopes conservatively. This routine neither
 * touches managed storage nor allocates; fixed sizes inline into native tests.
 */
static inline int
fiScheduleIndependent(const void *destination,size_t destinationStride,size_t destinationSize,
                      const void *source,size_t sourceStride,size_t sourceSize,
                      uint64_t count,int sourceMetadata,int allowExact)
{
        uintptr_t a=(uintptr_t)destination,b=(uintptr_t)source,as,bs;
        uint64_t sourceCount=sourceMetadata?1:count;
        if (!count || !destinationSize || !sourceSize || !destinationStride || !sourceStride ||
            destinationSize>destinationStride || sourceSize>sourceStride ||
            count-1>(UINTPTR_MAX-destinationSize)/destinationStride ||
            sourceCount-1>(UINTPTR_MAX-sourceSize)/sourceStride) return 0;
        as=(uintptr_t)(count-1)*destinationStride+destinationSize;
        bs=(uintptr_t)(sourceCount-1)*sourceStride+sourceSize;
        if (a>UINTPTR_MAX-as || b>UINTPTR_MAX-bs) return 0;
        if (allowExact && !sourceMetadata && a==b &&
            destinationStride==sourceStride && destinationSize==sourceSize) return 1;
        return a<=b ? as<=b-a : bs<=a-b;
}

#endif
