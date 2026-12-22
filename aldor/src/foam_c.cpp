///////////////////////////////////////////////////////////////////////////////
//
// foam_c.cpp: Run time support for C version of abstract machine.
//
///////////////////////////////////////////////////////////////////////////////

// This file is part of Aldor.
//
// Aldor is licensed under the Apache License, Version 2.0.
//
//
// See legal/LICENSE in the Aldor distribution for details.
//
// Copyright (C) 1990-2026 Stephen M. Watt.

/*
 * Fi is the acronym for Foam Implementation
 */

/*
 * The include of "foam_c.h" must come last.
 */
# include "axlgen.h"
# include <stdlib.h>
# include <string.h>
# include "foam_c.h"
# include <stdlib.h>

ALDOR_C_BEGIN

/* C-linkage TLS shared by every generated C object in this native thread. */
__thread FiThreadState fiThreadState = {};
/* Capacity-policy state is transport metadata, outside canonical FOAM data
 * and outside the existing FiThreadState layout. Fixed calls never access it. */
__thread unsigned long fiMustTailExtraLowDemandCount = 0;

/* Versioned link-time contract for generated opt-in generic C objects. */
static void
fiThreadRoots(void)
{
        static __thread int registered;
        if (!registered) {
                stoRootRegion(&fiThreadState, &fiThreadState + 1);
                registered = 1;
        }
}
void
FI_GENERIC_ABI_GUARD_NAME(void)
{
        fiThreadRoots();
}

/* Keep stdio declarations out of the generated-C ABI header. */
void
fiDataBufferExtentError(void)
{
        fputs("invalid DataType incoming transfer extent\n", stderr);
}

#ifdef ALDOR_SPILL_TESTING
static __thread FiSpillTestStats fiSpillTestStats = {};
static __thread int              fiSpillTestFailNext = 0;
static __thread int              fiSpillTestForceMoving = 0;

void
fiMustTailSpillTestReset(void)
{
        if (fiThreadState.exceptionalBuffer)
                stoRemoveRootRegion(fiThreadState.exceptionalBuffer,
                                    fiThreadState.exceptionalBuffer +
                                            fiThreadState.exceptionalCapacity);
        free(fiThreadState.exceptionalBuffer);
        fiThreadState.exceptionalBuffer = NULL;
        fiThreadState.exceptionalCapacity = 0;
        fiMustTailExtraLowDemandCount = 0;
        memset(&fiSpillTestStats, 0, sizeof(fiSpillTestStats));
        fiSpillTestFailNext = fiSpillTestForceMoving = 0;
}
void
fiMustTailSpillTestGetStats(FiSpillTestStats *stats)
{
        *stats = fiSpillTestStats;
        stats->capacity = fiThreadState.exceptionalCapacity;
        stats->lowDemandCount = fiMustTailExtraLowDemandCount;
}
void
fiMustTailSpillTestFailNextAllocation(void)
{
        fiSpillTestFailNext = 1;
}
void
fiMustTailSpillTestForceMovingAllocation(int enable)
{
        fiSpillTestForceMoving = enable;
}
#endif

/* The C allocator cannot collect or reenter Aldor. Publish pointer/capacity
 * only after success; allocation failure retains the established abort policy.
 * Callers must have copied all transient contents before requesting a resize. */
static void
fiMustTailResizeExceptionalBuffer(unsigned long capacity)
{
        FiWord *buffer;
        if (capacity > SIZE_MAX / sizeof(FiWord))
                abort();
#ifdef ALDOR_SPILL_TESTING
        ++fiSpillTestStats.allocationAttempts;
        if (fiSpillTestFailNext) {
                fiSpillTestFailNext = 0;
                abort();
        }
        if (fiSpillTestForceMoving) {
                buffer = (FiWord *) malloc(capacity * sizeof(FiWord));
                if (buffer && fiThreadState.exceptionalBuffer) {
                        unsigned long old = fiThreadState.exceptionalCapacity;
                        memcpy(buffer, fiThreadState.exceptionalBuffer,
                               (old < capacity ? old : capacity) *
                                       sizeof(FiWord));
                        free(fiThreadState.exceptionalBuffer);
                }
        }
        else
#endif
                buffer = (FiWord *) realloc(fiThreadState.exceptionalBuffer,
                                            capacity * sizeof(FiWord));
        if (!buffer)
                abort();
#ifdef ALDOR_SPILL_TESTING
        ++fiSpillTestStats.allocations;
        if (capacity > fiThreadState.exceptionalCapacity)
                ++fiSpillTestStats.growths;
        else
                ++fiSpillTestStats.shrinks;
        if (capacity > fiSpillTestStats.peakCapacity)
                fiSpillTestStats.peakCapacity = capacity;
#endif
        if (fiThreadState.exceptionalBuffer)
                stoRemoveRootRegion(fiThreadState.exceptionalBuffer,
                                    fiThreadState.exceptionalBuffer +
                                            fiThreadState.exceptionalCapacity);
        stoRootRegion(buffer, buffer + capacity);
        fiThreadState.exceptionalBuffer = buffer;
        fiThreadState.exceptionalCapacity = capacity;
}

/* Grow-only operation also available to specialized compatibility callers.
 * Capacities are powers of two starting at 128. Reject a request if rounding
 * it up cannot be represented in bytes; never overflow capacity * sizeof. */
void
fiMustTailEnsureExceptionalBuffer(unsigned long words)
{
        unsigned long capacity;
        unsigned long maxWords = ULONG_MAX / sizeof(FiWord);
#ifdef ALDOR_SPILL_TESTING
        ++fiSpillTestStats.growOnlyCalls;
#endif

        if (words <= fiThreadState.exceptionalCapacity)
                return;
        if (words > maxWords)
                abort();
        capacity = fiThreadState.exceptionalCapacity
                           ? fiThreadState.exceptionalCapacity
                           : FI_GENERIC_SPILL_MIN_WORDS;
        while (capacity < words) {
                if (capacity > maxWords / 2)
                        abort();
                capacity *= 2;
        }
        fiMustTailResizeExceptionalBuffer(capacity);
        /* Return publication may restore capacity after arbitrary nested
         * calls. It must not participate in caller hysteresis, even on growth. */
}

/* Only caller preparation participates in hysteresis. A defensive fixed-size
 * request is a no-op before any dynamic-capacity/counter access. Generated
 * fixed-area calls omit this helper entirely. */
void
fiMustTailPrepareExtraBuffer(unsigned long words)
{
        unsigned long capacity;
        if (words <= FI_GENERIC_TRANSFER_WORDS)
                return;
#ifdef ALDOR_SPILL_TESTING
        ++fiSpillTestStats.prepareCalls;
#endif
        capacity = fiThreadState.exceptionalCapacity;
        if (words > capacity) {
                fiMustTailEnsureExceptionalBuffer(words);
                fiMustTailExtraLowDemandCount = 0;
                return;
        }
        if (words > capacity / 2) {
                fiMustTailExtraLowDemandCount = 0;
                return;
        }
        if (fiMustTailExtraLowDemandCount <
            FI_GENERIC_SPILL_SHRINK_INTERVAL - 1) {
                ++fiMustTailExtraLowDemandCount;
                return;
        }
        capacity /= 2;
        if (capacity < FI_GENERIC_SPILL_MIN_WORDS)
                capacity = FI_GENERIC_SPILL_MIN_WORDS;
        fiMustTailResizeExceptionalBuffer(capacity);
        fiMustTailExtraLowDemandCount = 0;
}

local Hash      localStrHash    (String);
/*****************************************************************************
 *
 * :: Things only used for the FOAM run-time system.
 *    These should not be used when foam_c.cpp is linked into the Aldor compiler.
 *
 *****************************************************************************/

#ifdef FOAM_RTS
int
strLength(char *s)
{
        return strlen(s);
}
#endif /* FOAM_RTS */

/******************************************************************************
 *
 * :: Generic Macros
 *
 *****************************************************************************/

#define FiSIntBits      (int)bitsizeof(FiSInt)
#define FiSFloBits      (int)bitsizeof(FiSFlo)
#define FiDFloBits      (int)bitsizeof(FiDFlo)
#define FiWord_UByte(px, i) \
        (((UByte *) (px))[TixPart(FiWord, UByte, i)])


/*****************************************************************************
 *
 * :: Machine-specific optimisations
 *
 *****************************************************************************/

/*#include "foamopt.c"*/

/******************************************************************************
 *
 * :: C library word adapters
 *
 * These are part of the generated-C/FOAM ABI.  Keep them here rather than in
 * cport so the portability layer remains independent of FOAM.
 *
 *****************************************************************************/

FiWord
fiFopen(FiWord name, FiWord mode)
{
        return (FiWord) (uintptr_t) fopen((const char *) (uintptr_t) name,
                                          (const char *) (uintptr_t) mode);
}

FiWord
fiFclose(FiWord stream)
{
        return (FiWord) fclose((FILE *) (uintptr_t) stream);
}

void
fiFflush(FiWord stream)
{
        (void) fflush((FILE *) (uintptr_t) stream);
}

FiWord
fiFgetc(FiWord stream)
{
        return (FiWord) fgetc((FILE *) (uintptr_t) stream);
}

FiWord
fiFgets(FiWord string, FiWord count, FiWord stream)
{
        return (FiWord) (uintptr_t) fgets((char *) (uintptr_t) string,
                                          (int) count,
                                          (FILE *) (uintptr_t) stream);
}

FiWord
fiFputc(FiWord character, FiWord stream)
{
        return (FiWord) fputc((int) character, (FILE *) (uintptr_t) stream);
}

FiWord
fiFputs(FiWord string, FiWord stream)
{
        return (FiWord) fputs((const char *) (uintptr_t) string,
                              (FILE *) (uintptr_t) stream);
}

FiWord
fiFseek(FiWord stream, FiWord offset, FiWord whence)
{
        return (FiWord) fseek((FILE *) (uintptr_t) stream, (long) offset,
                              (int) whence);
}

FiWord
fiFtell(FiWord stream)
{
        return (FiWord) ftell((FILE *) (uintptr_t) stream);
}

/*****************************************************************************
 *
 * :: Command line support
 *
 *****************************************************************************/

static char dashArg[] = "-";
char *x[] = {dashArg, NULL};
char **mainArgv = x;
FiWord mainArgc = 1;

/*****************************************************************************
 *
 * :: Storage management
 *
 *****************************************************************************/

#ifdef STO_CENSUS
# define  FI_ALLOC(n,t)         stoAlloc(t, (unsigned long) (n))
#else
# define  FI_ALLOC(n,t)         stoAlloc(OB_Other, (unsigned long) (n))
#endif
# define  FI_FREE(d)            stoFree(d)

double *
fiAlloc(unsigned long n)
{
        return (double *) FI_ALLOC(n, CENSUS_Unknown);
}

double *
fi0Alloc(unsigned long n, int t)
{
        return (double *) FI_ALLOC(n, t);
}

/* This kind conveys scalar contents, not an optional census label. Normal
 * Store checks its reserved mapping; alternate allocators may ignore the kind
 * and conservatively trace the storage. */
double *
fi0AllocScalar(unsigned long n)
{
#ifdef STO_SCALAR_CODE
        static_assert(CENSUS_ScalarStorage == STO_SCALAR_CODE);
#endif
#ifdef STO_STRING_FORMAT_CODE
        static_assert(CENSUS_RRFmt == STO_STRING_FORMAT_CODE);
#endif
        return (double *) stoAlloc(CENSUS_ScalarStorage, n);
}

/*
 * This function exists to allow the source of record
 * allocations to be determined from gprof output. With
 * the exception of big integers, FiRec values are one
 * of the most common method of store allocation.
 */
double *
fi0RecAlloc(unsigned long n, int t)
{
        return (double *) FI_ALLOC(n, t);
}

void
fiFree(Ptr p)
{
        FI_FREE(p);
}

/*****************************************************************************
 *
 * :: Closures and functions
 *
 *****************************************************************************/

FiPtr
fiEnvMake(FiSInt size)
{
        /* Never used */
        return (FiPtr) FI_ALLOC(size, CENSUS_EnvLevel);
}

FiEnv
fiEnvPushFun(FiPtr a, FiEnv b)
{
        FiEnv   e;

        e = (FiEnv) FI_ALLOC(sizeof(*e), CENSUS_EnvInfo);
        e->level = a;
        e->next = b;
        e->info = (FiWord) NULL;
        return e;
}

FiClos
fiClosMakeFun(FiEnv e, FiProg p)
{
        FiClos  c;

        c = (FiClos) FI_ALLOC(sizeof(*c), CENSUS_Clos);
        c->prog = p;
        c->env = e;
        return c;
}

void
fiEnvEnsureFun(FiEnv e)
{
        FiWord tmp = (e)->info;
        if ((FiClos) tmp != NULL) {
                FiClos initializer = (FiClos)tmp;
                if (initializer->prog->fcall)
                        (void)((FiGenericEntry)initializer->prog->fcall)(
                                initializer->env, 0, 0, 0);
                else fiCCall0(FiWord, initializer);
        }
}

/*****************************************************************************
 *
 * :: Char operations
 *
 *****************************************************************************/

FiChar
fiCharMin(void)
{
        return (FiChar) 0;
}

FiChar
fiCharMax(void)
{
        return (FiChar) UCHAR_MAX;
}

FiBool
fiCharIsDigit(FiChar c)
{
        return (isdigit(c) != 0);
}

FiBool
fiCharIsLetter(FiChar c)
{
        return (isalpha(c) != 0);
}

FiChar
fiCharLower(FiChar c)
{
        return (FiChar) tolower(c);
}

FiChar
fiCharUpper(FiChar c)
{
        return (FiChar) toupper(c);
}

/*****************************************************************************
 *
 * :: SFlo operations
 *
 *****************************************************************************/

FiSFlo
fiSFloMin(void)
{
        return (FiSFlo) FLT_MIN;
}

FiSFlo
fiSFloMax(void)
{
        return (FiSFlo) FLT_MAX;
}

FiSFlo
fiSFloEpsilon(void)
{
        return (FiSFlo) FLT_EPSILON;
}

/* -- Next / Prev --*/

FiSFlo
fiSFloTimesPlus(FiSFlo a, FiSFlo b, FiSFlo c)
{
        return fmaf(a, b, c);
}

FiDFlo
fiDFloTimesPlus(FiDFlo a, FiDFlo b, FiDFlo c)
{
        return foamc_f64_fma(a, b, c);
}

FiSFlo
fiSFloNext(FiSFlo sf)
{
        int     i, expon;
        CBool    sign;
        UByte   pb[sizeof(FiSFlo)];

        if (sf < 0.0)
                return - fiSFloPrev(-sf);

        sfDissemble(&sf, &sign, &expon, pb,NULL);

#ifdef SF_NoDenorms
        if (sf == 0.0) {
                sfAssemble(&sf, int0, 1, pb);
                return sf;
        }
#endif

        expon += SF_FracOff;

        bfShiftDn(sizeof(FiSFlo), pb, SF_FracOff, pb, int0, SF_HasNorm1);

        for (i = sizeof(FiSFlo)-1;; i--) {
                pb[i] += 1;
                if (pb[i]) break;
        }

        fracNormalize(&expon, sizeof(FiSFlo), pb);

        if (expon < -SF_Excess) return 0.0;

        sfAssemble(&sf, int0, expon, pb);

        return sf;
}

FiSFlo
fiSFloPrev(FiSFlo sf)
{
        int     i, expon;
        CBool    sign;
        UByte   pb[sizeof(FiSFlo)];

        if (sf <= 0.0)
                return - fiSFloNext(-sf);

        sfDissemble(&sf, &sign, &expon, pb,NULL);

        expon += SF_FracOff;

        bfShiftDn(sizeof(FiSFlo), pb, SF_FracOff, pb, int0, SF_HasNorm1);

        for (i = sizeof(FiSFlo)-1;; i--) {
                pb[i] -= 1;
                if (pb[i] != 0xff) break;
        }

        fracNormalize(&expon, sizeof(FiSFlo), pb);

#ifdef SF_NoDenorms
        if (expon == -SF_Excess) return 0.0;
#endif
        if (expon < -SF_Excess) return 0.0;

        sfAssemble(&sf, int0, expon, pb);

        return sf;
}

/* -- Rounded operations. "d" is the rounding direction (see foam_c.h) --*/

local FiSFlo
fiSFloRId(FiSFlo sf, FiSInt direction)
{
        FiSFlo res;
        switch ((int)direction) {
        case fiRoundZero():
                res = (sf > 0? fiSFloPrev(sf) : fiSFloNext(sf));
                break;
        case fiRoundNearest():
                res =  sf;
                break;
        case fiRoundUp():
                res = fiSFloNext(sf);
                break;
        case fiRoundDown():
                res = fiSFloPrev(sf);
                break;
        default:
                res =  sf;
                break;
        }
        return res;
}

FiSFlo
fiSFloRPlus(FiSFlo x,FiSFlo y,FiSInt d)
{
        FiSFlo res = x + y;

        return fiSFloRId(res, d);
}

FiSFlo
fiSFloRMinus(FiSFlo x,FiSFlo y,FiSInt d)
{
        return fiSFloRId(x - y, d);
}

FiSFlo
fiSFloRTimes(FiSFlo x,FiSFlo y,FiSInt d)
{
        return fiSFloRId(x * y, d);
}

FiSFlo
fiSFloRTimesPlus(FiSFlo x,FiSFlo y,FiSFlo z,FiSInt d)
{
        /* Retain cancellation in the higher-precision sum before applying
         * the legacy rounding bound, independently of compiler contraction. */
        return fiSFloRId(fmaf(x, y, z), d);
}

FiSFlo
fiSFloRDivide(FiSFlo x,FiSFlo y,FiSInt d)
{

        return fiSFloRId(x / y, d);
}

/* --- SFloTruncate, SFloFraction, SFloNearest --- */
FiBInt
fiSFloTruncate(FiSFlo sf)
{
        int     i, j, expon;
        CBool    sign, sfHasNorm1 = SF_HasNorm1;
        long    res;
        FiBInt  result = NULL;
        long    tmp = 0;
        UByte   pb[sizeof(FiSFlo)];

        sfDissemble(&sf, &sign, &expon, pb,NULL);


        /* NOTE: the mantissa in `pb' is the same on little/big endian hw. */
        if (expon == 0) {
                if (sfHasNorm1)
                        result = (FiBInt) (sign ? fiBIntNew(-1) : fiBInt1());
                else
                        result = (FiBInt) fiBInt0();
        }
        else if (expon < 0)
                result = (FiBInt) fiBInt0();


        /* Does the value fit in an immediate bigint? (`-1' is for the sign) */
        else if (expon < bitsizeof(FiSFlo) - 1) {

                bfShiftDn(sizeof(FiSFlo), pb, (FiSFloBits - expon),
                          pb, int0, SF_HasNorm1);

                if (sizeof(long) > sizeof(FiSFlo)) {
                        for (i = sizeof(long) - sizeof(FiSFlo),
                             j = 0;
                             j < sizeof(FiSFlo);
                             i++, j++)
                                FiWord_UByte(&tmp, i) = pb[j];
                }
                else {
                        for (i = 0, j = (int)sizeof(FiSFlo) - (int)sizeof(long);
                             i < sizeof(FiSFlo); i++, j++)
                                FiWord_UByte(&tmp, i) = pb[j];
                }

                res = (sign ? -tmp : tmp);

                result = (FiBInt) fiBIntNew(res);
        }
        else /* expon => FiSIntBits -1 */ {

                /* PI: Don't use fiBInt0()! "bres" is assigned to "btmp2"
                 * and then released.
                 */
                FiBInt  bres = fiBIntNew(int0);
                FiBInt  btmp0, btmp1, btmp2;

                for (i = 0, j = (sizeof(FiSFlo)-1) * CHAR_BIT;
                     i < sizeof(FiSFlo); i++,j -= CHAR_BIT) {

                        btmp0 = fiBIntNew(pb[i]);
                        btmp1 = fiBIntShiftUp(btmp0, j);
                        btmp2 = bres;
                        bres  = fiBIntPlus(btmp2, btmp1);

                        fiBIntFree(btmp0);
                        fiBIntFree(btmp1);
                        fiBIntFree(btmp2);
                }

                if (sfHasNorm1) {
                        btmp0 = fiBIntShiftUp(fiBInt1(), FiSFloBits);
                        btmp2 = bres;
                        bres = fiBIntPlus(btmp2, btmp0);
                        fiBIntFree(btmp0);
                        fiBIntFree(btmp2);
                }

                btmp0 = bres;
                if (expon > FiSFloBits)
                        bres = fiBIntShiftUp(btmp0, expon - FiSFloBits);
                else
                        bres = fiBIntShiftDn(btmp0, FiSFloBits - expon);

                fiBIntFree(btmp0);

                if (sign)   {
                        btmp0 = bres;
                        bres = fiBIntNegate(btmp0);
                        fiBIntFree(btmp0);
                }

                result = (FiBInt) bres;
        }

        return result;
}

FiSFlo
fiSFloFraction(FiSFlo sf)
{
        int     i, j, expon;
        CBool    sign;
        UByte   pb[sizeof(FiSFlo)];

        sfDissemble(&sf, &sign, &expon, pb,NULL);

        if (expon >= (int) (FiSFloBits - SF_FracOff))
                return 0.0;

        else if (expon == -SF_Excess)
                return sf == 0.0f ? 0.0f : sf;

        else if (expon < 0)
                return sf;

        else /* 0 <= expon <= sizeof(Mantissa) */ {

                UByte   mask = 0x7f;
                int     nbytes = expon / CHAR_BIT;
                int     nbits  = expon % CHAR_BIT;
                int     ix1;

                for (i = 0; i < nbytes; i++)
                        pb[i] = 0;

                for (j = 0; j < nbits; j++) {
                        pb[i] &= mask;
                        mask >>= 1;
                }

                ix1 = bfFirst1(sizeof(FiSFlo), pb);

                if (ix1 == -1) return 0.0;

                /* Shift first explicit 1 out the most significant end. */
                bfShiftUp(sizeof(FiSFlo), pb, ix1 + 1, pb, int0);
                expon -= ix1 + 1;

                sfAssemble(&sf, sign, expon, pb);

                return sf;
        }
        return sf;
}

/* Round the exact integer and fractional parts separately. Adding a unit
 * to the floating operand can round a value just below an integer twice. */
local FiBInt
fiRoundIntegerParts(FiBInt integer, double fraction, FiSInt direction)
{
        int adjustment = 0;
        switch ((int) direction) {
        case fiRoundNearest():
                adjustment = fraction > 0.5 ? 1 : fraction < -0.5 ? -1 : 0;
                break;
        case fiRoundUp(): adjustment = fraction > 0.0 ? 1 : 0; break;
        case fiRoundDown(): adjustment = fraction < 0.0 ? -1 : 0; break;
        default: break;
        }
        if (!adjustment) return integer;
        FiBInt result = adjustment > 0 ? fiBIntPlus(integer, fiBInt1()) :
                                         fiBIntMinus(integer, fiBInt1());
        fiBIntFree(integer);
        return result;
}

FiBInt
fiSFloRound(FiSFlo sf, FiSInt direction)
{
        return fiRoundIntegerParts(fiSFloTruncate(sf), fiSFloFraction(sf), direction);
}

/* -- Dissemble, Assemble: box and unbox a FiSFlo -- */

void
fiSFloDissemble(FiSFlo sf, FiBool *psign, FiSInt *pexpon, FiWord *psig0)
{
        CBool    sign;
        int     expon;

        // SFlo has fewer bytes than FiWord on LP64. Publish a complete Word,
        // including deterministic zero padding outside its fraction bytes.
        *psig0 = 0;
        sfDissemble(&sf, &sign, &expon, (UByte *)psig0, NULL);

        /* FiBool and Bool are not equivalent, nor are FiSInt and int. */
        *psign  = (FiBool)sign;
        *pexpon = (FiSInt)expon;
}

FiSFlo
fiSFloAssemble(FiBool sign,FiSInt  exponent,FiWord sig0)
{
        FiSFlo res;

        sfAssemble(&res, sign,(int) exponent, (UByte *) &sig0);

        return res;
}

/*****************************************************************************
 *
 * :: DFlo operations
 *
 *****************************************************************************/

FiDFlo
fiDFloMin(void)
{
        return (FiDFlo) DBL_MIN;
}

FiDFlo
fiDFloMax(void)
{
        return (FiDFlo) DBL_MAX;
}

FiDFlo
fiDFloEpsilon(void)
{
        return (FiDFlo) DBL_EPSILON;
}

/* -- Next / Prev --*/

FiDFlo
fiDFloNext(FiDFlo df)
{
        int     i, expon;
        CBool    sign;
        UByte   pb[sizeof(FiDFlo)];

        if (df < 0.0)
                return - fiDFloPrev(-df);

        dfDissemble(&df, &sign, &expon, pb,NULL);

        expon += DF_FracOff;

        bfShiftDn(sizeof(FiDFlo), pb, DF_FracOff, pb, int0, DF_HasNorm1);

        for (i = sizeof(FiDFlo)-1;; i--) {
                pb[i] += 1;
                if (pb[i]) break;
        }

        fracNormalize(&expon, sizeof(FiDFlo), pb);

        if (expon < -DF_Excess) return 0.0;

        dfAssemble(&df, int0, expon, pb);

        return df;
}

FiDFlo
fiDFloPrev(FiDFlo df)
{
        int     i, expon;
        CBool    sign;
        UByte   pb[sizeof(FiDFlo)];

        if (df <= 0.0)
                return - fiDFloNext(-df);

        dfDissemble(&df, &sign, &expon, pb,NULL);

        expon += DF_FracOff;

        bfShiftDn(sizeof(FiDFlo), pb, DF_FracOff, pb, int0, DF_HasNorm1);

        for (i = sizeof(FiDFlo)-1;; i--) {
                pb[i] -= 1;
                if (pb[i] != 0xff) break;
        }

        fracNormalize(&expon, sizeof(FiDFlo), pb);

        if (expon < -DF_Excess) return 0.0;

        dfAssemble(&df, int0, expon, pb);

        return df;
}

/* -- Rounded operations. "d" is the rounding direction (see foam_c.h) --*/

local FiDFlo
fiDFloRId(FiDFlo df,FiSInt  direction)
{
        FiDFlo res;
        switch ((int)direction) {
        case fiRoundZero():
                res = (df > 0? fiDFloPrev(df) : fiDFloNext(df));
                break;
        case fiRoundNearest():
                res = df;
                break;
        case fiRoundUp():
                res = fiDFloNext(df);
                break;
        case fiRoundDown():
                res = fiDFloPrev(df);
                break;
        default:
                res = df;
                break;
        }
        return res;
}

FiDFlo
fiDFloRPlus(FiDFlo x,FiDFlo y,FiSInt d)
{
        return fiDFloRId(x + y, d);
}

FiDFlo
fiDFloRMinus(FiDFlo x,FiDFlo y,FiSInt d)
{
        return fiDFloRId(x - y, d);
}

FiDFlo
fiDFloRTimes(FiDFlo x,FiDFlo y,FiSInt d)
{
        return fiDFloRId(x * y, d);
}

FiDFlo
fiDFloRTimesPlus(FiDFlo x,FiDFlo y,FiDFlo z,FiSInt d)
{
        return fiDFloRId(fiDFloTimesPlus(x, y, z), d);
}

FiDFlo
fiDFloRDivide(FiDFlo x,FiDFlo y,FiSInt d)
{
        return fiDFloRId(x / y, d);
}

/* --- DFloTruncate, DFloFraction, DFloNearest --- */

FiBInt
fiDFloTruncate(FiDFlo df)
{
        int     i, j, expon;
        CBool    sign, dfHasNorm1 = DF_HasNorm1;
        FiSInt  res;
        FiBInt  result = NULL;
        FiSInt  tmp = 0;
        UByte   pb[sizeof(FiDFlo)];

        dfDissemble(&df, &sign, &expon, pb,NULL);


        /* NOTE: the mantissa in `pb' is the same on little/big endian hw. */
        if (expon == 0) {
                if (dfHasNorm1)
                        result = (FiBInt) (sign ? fiBIntNew(-1) : fiBInt1());
                else
                        result = (FiBInt) fiBInt0();
        }
        else if (expon < 0)
                result = (FiBInt) fiBInt0();

        /* Does the value fit in a FiSInt? (`-1' is for the sign) */
        else if (expon < FiSIntBits - 1) {

                bfShiftDn(sizeof(FiDFlo), pb, (FiDFloBits - expon),
                          pb, int0, DF_HasNorm1);

                for (i = 0, j = sizeof(FiDFlo) - sizeof(FiSInt);
                     i < sizeof(FiSInt); i++, j++)
                        FiWord_UByte(&tmp, i) = pb[j];

                res = (sign ? -tmp : tmp);

                result = (FiBInt) fiBIntNew(res);
        }
        else /* expon => FiSIntBits -1 */ {

                /* PI: Don't use fiBInt0()! "bres" is assigned to "btmp2"
                 * and then released.
                 */
                FiBInt  bres = fiBIntNew(int0);
                FiBInt  btmp0, btmp1, btmp2;

                for (i = 0, j = (sizeof(FiDFlo)-1) * CHAR_BIT;
                     i < sizeof(FiDFlo); i++,j -= CHAR_BIT) {

                        btmp0 = fiBIntNew(pb[i]);
                        btmp1 = fiBIntShiftUp(btmp0, j);
                        btmp2 = bres;
                        bres  = fiBIntPlus(btmp2, btmp1);

                        fiBIntFree(btmp0);
                        fiBIntFree(btmp1);
                        fiBIntFree(btmp2);
                }

                if (dfHasNorm1) {
                        btmp0 = fiBIntShiftUp(fiBInt1(), FiDFloBits);
                        btmp2 = bres;
                        bres = fiBIntPlus(btmp2, btmp0);
                        fiBIntFree(btmp0);
                        fiBIntFree(btmp2);
                }

                btmp0 = bres;
                if (expon > FiDFloBits)
                        bres = fiBIntShiftUp(btmp0, expon - FiDFloBits);
                else
                        bres = fiBIntShiftDn(btmp0, FiDFloBits - expon);
                fiBIntFree(btmp0);

                if (sign)   {
                        btmp0 = bres;
                        bres = fiBIntNegate(btmp0);
                        fiBIntFree(btmp0);
                }

                result = (FiBInt) bres;
        }

        return result;
}


FiDFlo
fiDFloFraction(FiDFlo df)
{
        int i, j, expon;
        CBool sign;
        UByte  pb[sizeof(FiDFlo)];
        dfDissemble(&df, &sign, &expon, pb,NULL);

        if (expon >= (int) (FiDFloBits - DF_FracOff))
                return 0.0;

        else if (expon == -DF_Excess)
                return df == 0.0 ? 0.0 : df;

        else if (expon < 0)
                return df;

        else /* 0 <= expon <= sizeof(Mantissa) */ {

                UByte   mask = 0x7f;
                int     nbytes = expon / CHAR_BIT;
                int     nbits  = expon % CHAR_BIT;
                int     ix1;

                for (i = 0; i < nbytes; i++)
                        pb[i] = 0;

                for (j = 0; j < nbits; j++) {
                        pb[i] &= mask;
                        mask >>= 1;
                }

                ix1 = bfFirst1(sizeof(FiDFlo), pb);

                if (ix1 == -1) return 0.0;

                /* Shift first explicit 1 out the most significant end. */
                bfShiftUp(sizeof(FiDFlo), pb, ix1 + 1, pb, int0);
                expon -= ix1 + 1;

                dfAssemble(&df, sign, expon, pb);

                return df;
        }
        return df;
}

FiBInt
fiDFloRound(FiDFlo df, FiSInt direction)
{
        return fiRoundIntegerParts(fiDFloTruncate(df), fiDFloFraction(df), direction);
}

/* -- Dissemble, Assemble: box and unbox a FiDFlo -- */

void
fiDFloDissemble(FiDFlo df, FiBool *psign, FiSInt *pexpon, FiWord *psig0, FiWord *psig1)
{
        CBool    sign;
        int     expon;
        // The byte fraction occupies one Word on LP64, two on ILP32.
        // Preserve that ABI while defining every returned carrier byte.
        FiWord  fracb[2] = {0, 0};

        dfDissemble(&df, &sign, &expon, (UByte *)fracb, NULL);

        /* FiBool and Bool are not equivalent, nor are FiSInt and int. */
        *psign  = (FiBool)sign;
        *pexpon = (FiSInt)expon;
        *psig0  = fracb[0];
        *psig1  = fracb[1];
}

FiDFlo
fiDFloAssemble(FiBool sign, FiSInt expon,FiWord  sig0,FiWord  sig1)
{
        FiDFlo  res;
        FiWord  fracb[2];

        fracb[0] = sig0;
        fracb[1] = sig1;

        dfAssemble(&res, sign,(int) expon, (UByte *) fracb);

        return res;
}

FiBInt
fiDFloExponent(FiDFlo df)
{
        int exp;
        CBool iszero;
        dfDissemble(&df, NULL, &exp, NULL,&iszero);

        if (iszero) return fiBIntNew(exp);
        return fiBIntNew(exp - 64);
}

FiBInt
fiDFloMantissa(FiDFlo df)
{
        CBool   sign,iszero;
        int    exp;
        UByte  mantissa[sizeof(FiDFlo)];
        FiBInt bint;
        int    i;

        dfDissemble(&df, &sign, &exp, mantissa,&iszero);

        if(iszero) {
                bint = fiBIntNew((long) 0);
                return bint;
                }

        bint = fiBIntNew(1);
        for (i=0; i<sizeof(FiDFlo); i++)
                bint = fiBIntPlus(fiBIntTimes(fiBIntNew(256), bint), fiBIntNew(mantissa[i]));

        return sign?fiBIntNegate(bint):bint;
}

FiBInt
fiSFloExponent(FiSFlo sf)
{
        int exp;
        CBool iszero;
        sfDissemble(&sf, NULL, &exp, NULL,&iszero);

        if (iszero) return fiBIntNew(exp);
        return fiBIntNew(exp - 8*sizeof(FiSFlo));
}

FiBInt
fiSFloMantissa(FiSFlo sf)
{
        CBool   sign,iszero;
        int    exp;
        UByte  mantissa[sizeof(FiSFlo)];
        FiBInt bint;
        int    i;

        sfDissemble(&sf, &sign, &exp, mantissa,&iszero);

        if(iszero) {
                bint = fiBIntNew((long) 0);
                return bint;
                }
        bint = fiBIntNew(1);
        for (i=0; i<sizeof(FiSFlo); i++)
                bint = fiBIntPlus(fiBIntTimes(fiBIntNew(256), bint), fiBIntNew(mantissa[i]));

        return sign?fiBIntNegate(bint):bint;
}

/*****************************************************************************
 *
 * :: (Unsigned) Byte operations
 *
 *****************************************************************************/

#if AXL_EDIT_1_1_12p6_19
FiByte
fiByteMin(void)
{
        return (FiByte)0; /*SCHAR_MIN;*/
}

FiByte
fiByteMax(void)
{
        return (FiByte)UCHAR_MAX; /*SCHAR_MAX;*/
}
#else
FiByte
fiByteMin(void)
{
        return (FiByte) SCHAR_MIN;
}

FiByte
fiByteMax(void)
{
        return (FiByte) SCHAR_MAX;
}
#endif

/*****************************************************************************
 *
 * :: HInt operations
 *
 *****************************************************************************/

FiHInt
fiHIntMin(void)
{
        return (FiHInt) SHRT_MIN;
}

FiHInt
fiHIntMax(void)
{
        return (FiHInt) SHRT_MAX;
}

/*****************************************************************************
 *
 * :: SInt operations
 *
 *****************************************************************************/

FiSInt
fiSIntMin(void)
{
        return (FiSInt) LONG_MIN;
}

FiSInt
fiSIntMax(void)
{
        return (FiSInt) LONG_MAX;
}

void
fiSIntDivide(FiSInt a,FiSInt b,FiSInt *  r0,FiSInt * r1)
{
        *r0 = (FiSInt) a / b;
        *r1 = (FiSInt) a % b;
        return;
}

FiSInt
fiSIntMod(FiSInt a, FiSInt b)
{
        /* Unsigned magnitudes also represent |LONG_MIN|.  The Euclidean
         * result is always representable as FiSInt, even for b == LONG_MIN.
         * No division-by-zero or signed quotient-overflow contract is added.
         */
        FiWord ua = a < 0 ? (FiWord) 0 - (FiWord) a : (FiWord) a;
        FiWord ub = b < 0 ? (FiWord) 0 - (FiWord) b : (FiWord) b;
        FiWord r = ua % ub;
        if (a < 0 && r != 0)
                r = ub - r;
        return (FiSInt) r;
}

FiSInt
fiSIntGcd(FiSInt a,FiSInt b)
{
        if (a < 0) a = -a;
        if (b < 0) b = -b;

        while (b != 0) {
                FiSInt t = a;
                a = b;
                b = t % b;
        }
        return a;
}

FiSInt
fiSIntLength(FiSInt i)
{
        unsigned long x=(unsigned long)i;
        if(i<0) x=(unsigned long)0-x;
        return (FiSInt)(64-machine_clz64((uint64_t)x));
}

FiSInt
fiSIntTimesMod(FiSInt a, FiSInt b, FiSInt m)
{
        /* Compute (a*b) % m without overflowing FiSInt.  Work with unsigned
         * magnitudes so LONG_MIN is handled without signed negation, and use
         * subtraction-based modular doubling/addition to avoid wraparound.
         */
        typedef unsigned long UFiSInt;
        UFiSInt um, ua, ub, acc = 0;
        bool neg;

        if (m == 0) return 0;

        um = (m < 0) ? (UFiSInt) (-(m + 1)) + 1 : (UFiSInt) m;
        ua = (a < 0) ? (UFiSInt) (-(a + 1)) + 1 : (UFiSInt) a;
        ub = (b < 0) ? (UFiSInt) (-(b + 1)) + 1 : (UFiSInt) b;
        ua %= um;
        neg = ((a < 0) != (b < 0));

        while (ub != 0) {
                if (ub & 1)
                        acc = (acc >= um - ua) ? acc - (um - ua) : acc + ua;
                ub >>= 1;
                if (ub != 0)
                        ua = (ua >= um - ua) ? ua - (um - ua) : ua + ua;
        }

        if (!neg || acc == 0) return (FiSInt) acc;
        if (acc == ((UFiSInt) 1 << (sizeof(FiSInt) * CHAR_BIT - 1)))
                return (FiSInt) acc;
        return -(FiSInt) acc;
}

FiSInt
fiSIntTimesModInv(FiSInt a,FiSInt  b,FiSInt  m,FiDFlo  mi)
{
        /*!! Not yet implemented */
        return 0;
}

/*****************************************************************************
 *
 * :: Word operations
 *
 *****************************************************************************/

#ifndef OPT_NoDoubleOps
void
fiWordTimesDouble(FiWord a,FiWord  b,FiWord * pnhi,FiWord * pnlo)
{
        ULong p0, p1;

        xxTimesDouble(&p0, &p1, a, b);

        *pnhi = (FiWord) p0;
        *pnlo = (FiWord) p1;

        return;
}

void
fiWordDivideDouble(FiWord nhi,FiWord nlo,FiWord d,FiWord * pqhi,FiWord * pqlo,FiWord * pr)
{
        ULong p0, p1, p2;

        xxDivideDouble(&p0, &p1, &p2, nhi, nlo, d);

        *pqhi = (FiWord) p0;
        *pqlo = (FiWord) p1;
        *pr   = (FiWord) p2;

        return;
}
#endif

void
fiWordPlusStep(FiWord a,FiWord  b,FiWord kin,FiWord * pkout,FiWord * pr)
{
        ULong   p0, p1;

        xxPlusStep(&p0, &p1, (ULong) a, (ULong) b, (ULong) kin);

        *pkout = (FiWord) p0;
        *pr    = (FiWord) p1;

        return;
}

void
fiWordTimesStep(FiWord a,FiWord  b,FiWord  c,FiWord kin,FiWord * pkout,FiWord * pr)
{
        ULong   p0, p1;

        xxTimesStep(&p0, &p1, (ULong) a, (ULong) b, (ULong) c, (ULong) kin);

        *pkout = (FiWord) p0;
        *pr    = (FiWord) p1;

        return;
}


/*****************************************************************************
 *
 * :: Arr operations
 *
 *****************************************************************************/

/* Retain historical zero-length native allocation behavior. BoxArr preserves
 * the canonical null identity directly; it never requires a backing byte. */
#define FI_ARR_ALLOC(n, census) FI_ALLOC(n, census)

FiChar *
fiArrNew_Char(unsigned long arrSize)
{
        int     i;
        FiChar  *array;

        array = (FiChar *) fi0AllocScalar(sizeof(FiChar)*arrSize);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiChar)0;
        return array;
}

FiBool *
fiArrNew_Bool(unsigned long  arrSize)
{
        int     i;
        FiBool  *array;

        array = (FiBool *) FI_ARR_ALLOC(sizeof(FiBool)*arrSize, CENSUS_BoolArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiBool) 0;
        return array;
}

FiByte *
fiArrNew_Byte(unsigned long arrSize)
{
        int     i;
        FiByte  *array;

        array = (FiByte *) FI_ARR_ALLOC(sizeof(FiByte)*arrSize, CENSUS_ByteArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiByte) 0;
        return array;
}

FiHInt *
fiArrNew_HInt(unsigned long arrSize)
{
        int     i;
        FiHInt  *array;

        array = (FiHInt *) FI_ARR_ALLOC(sizeof(FiHInt)*arrSize, CENSUS_HIntArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiHInt) 0;
        return array;
}

FiSInt *
fiArrNew_SInt(unsigned long arrSize)
{
        int     i;
        FiSInt  *array;

        array = (FiSInt *) FI_ARR_ALLOC(sizeof(FiSInt)*arrSize, CENSUS_SIntArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiSInt) 0;
        return array;
}

FiSFlo *
fiArrNew_SFlo(unsigned long arrSize)
{
        int     i;
        FiSFlo  *array;

        array = (FiSFlo *) FI_ARR_ALLOC(sizeof(FiSFlo)*arrSize, CENSUS_SFloArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiSFlo) 0.0;
        return array;
}

FiDFlo *
fiArrNew_DFlo(unsigned long arrSize)
{
        int     i;
        FiDFlo  *array;

        array = (FiDFlo *) FI_ARR_ALLOC(sizeof(FiDFlo)*arrSize, CENSUS_DFloArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiDFlo) 0.0;
        return array;
}

FiWord *
fiArrNew_Word(unsigned long arrSize)
{
        int     i;
        FiWord  *array;

        array = (FiWord *) FI_ARR_ALLOC(sizeof(FiWord)*arrSize, CENSUS_WordArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiWord) 0;
        return array;
}

FiPtr *
fiArrNew_Ptr(unsigned long arrSize)
{
        int     i;
        FiPtr   *array;

        array = (FiPtr *) FI_ARR_ALLOC(sizeof(FiPtr)*arrSize, CENSUS_PtrArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiPtr) 0;
        return array;
}

/*
 * A number of these fiArrNew_*() functions can never be invoked. However,
 * bug fixes and future extensions to the compiler may need them. Thus we
 * define them now to avoid yet more trivial bug reports later. Please do
 * not create more CENSUS_*Array types for them: use CENSUS_PtrArray.
 */
FiNil *
fiArrNew_Nil(unsigned long arrSize)
{
        int     i;
        FiNil   *array;

        array = (FiNil *) FI_ARR_ALLOC(sizeof(FiNil)*arrSize, CENSUS_PtrArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiNil) 0;
        return array;
}

FiRec *
fiArrNew_Rec(unsigned long arrSize)
{
        int     i;
        FiRec   *array;

        array = (FiRec *) FI_ARR_ALLOC(sizeof(FiRec)*arrSize, CENSUS_PtrArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiRec) 0;
        return array;
}

FiArr *
fiArrNew_Arr(unsigned long arrSize)
{
        int     i;
        FiArr   *array;

        array = (FiArr *) FI_ARR_ALLOC(sizeof(FiArr)*arrSize, CENSUS_PtrArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiArr) 0;
        return array;
}

FiArb *
fiArrNew_Arb(unsigned long arrSize)
{
        int     i;
        FiArb   *array;

        array = (FiArb *) FI_ARR_ALLOC(sizeof(FiArb)*arrSize, CENSUS_PtrArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiArb) 0;
        return array;
}

FiRRec *
fiArrNew_RRec(unsigned long arrSize)
{
        int     i;
        FiRRec  *array;

        array = (FiRRec *) FI_ARR_ALLOC(sizeof(FiRRec)*arrSize, CENSUS_PtrArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiRRec) 0;
        return array;
}

FiTR *
fiArrNew_TR(unsigned long arrSize)
{
        int     i;
        FiTR    *array;

        array = (FiTR *) FI_ARR_ALLOC(sizeof(FiTR)*arrSize, CENSUS_PtrArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiTR) 0;
        return array;
}

FiBInt *
fiArrNew_BInt(unsigned long arrSize)
{
        int     i;
        FiBInt  *array;

        array = (FiBInt *) FI_ARR_ALLOC(sizeof(FiBInt)*arrSize, CENSUS_PtrArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiBInt) 0;
        return array;
}

FiClos *
fiArrNew_Clos(unsigned long arrSize)
{
        int     i;
        FiClos  *array;

        array = (FiClos *) FI_ARR_ALLOC(sizeof(FiClos)*arrSize, CENSUS_PtrArray);
        for (i = 0; i < arrSize; i++)
                array[i] = (FiClos) 0;
        return array;
}

#undef FI_ARR_ALLOC

/*****************************************************************************
 *
 * :: Format operations
 *
 *****************************************************************************/

# define  MAX_SINT_TEXT 200
# define  MAX_SFLO_TEXT 200
# define  MAX_DFLO_TEXT 200

/*fixes the differences in the exponent output between windows and linux*/
local void
fixFloat(char *buf)
{
        int i, j;
        int len = strlen(buf);
        for (i = j = 0; i < len+1; i++, j++) {
                if ((buf[i] == 'e' || buf[i] == 'E')
                    && buf[i+2] == '0'
                    && buf[i+3] != '\0'
                    && buf[i+4] != '\0'
                    && buf[i+5] == '\0') {
                        i = i + 2;
                        j = j + 3;
                }
                if (i != j) buf[i] = buf[j];
        }
}

FiSInt
fiFormatSFlo(FiSFlo sf,FiArr s,FiSInt i)
{
        char    buf[MAX_SFLO_TEXT];
        unsigned long   l;

        (void)snprintf(buf, sizeof buf, "%.9g", sf);
        l   = strlen(buf);
        if (l+i > strlen((MutString) s)) {
                fiRaiseException((FiWord)"FormatSFlo: the array given is not big enough");
                exit(1);
        }
        fixFloat(buf);
        (void)memmove((MutString) s + i, buf, l+1);
        return (FiSInt) l + i;
}

FiSInt
fiFormatDFlo(FiDFlo x,FiArr  s,FiSInt i)
{
        char    buf[MAX_DFLO_TEXT];
        unsigned long   l;

        (void)snprintf(buf, sizeof buf, "%.17g", x);
        l   = strlen(buf);
        if (l+i > strlen((MutString) s)) {
                fiRaiseException((FiWord)"FormatDFlo: the array given is not big enough");
                exit(1);
        }
        fixFloat(buf);
        (void)memmove((MutString) s + i, buf, l+1);
        return (FiSInt) l + i;
}

FiSInt
fiFormatSInt(FiSInt x,FiArr s,FiSInt  i)
{
        char    buf[MAX_SINT_TEXT];
        unsigned long   l;

        (void)snprintf(buf, sizeof buf, "%ld", x);
        l   = strlen(buf);
        if (l+i > strlen((MutString) s)) {
                fiRaiseException((FiWord)"FormatSInt: the array given is not big enough");
                exit(1);
        }
        (void) memmove((MutString) s + i, buf, l+1);
        return (FiSInt) l + i;
}

void
fiScanSFlo(FiArr s,FiSInt  i,FiSFlo * r0,FiSInt * r1)
{
        /*!!
        int     l;
        double  r;
        l = sscanf(((char *) s) + i, "%f", &r);
        *r0 = r;
        *r1  = l + i;
        */
        /*!! The following is wrong, but sscanf seems to be broken */
        /* MND: use the %n conversion to get scan position */
        *r0 = (FiSFlo) atof(((char *) s) + i);
        *r1 = strlen(((char *) s) + i) + i;
        return;
}


/*****************************************************************************
 *
 * :: Scan operations
 *
 *****************************************************************************/

void
fiScanDFlo(FiArr s,FiSInt i,FiDFlo * r0,FiSInt * r1)
{
        /*!!
        int     l;

        l = sscanf(((char *) s) + i, "%f", r0);
        *r1  = l + i;
        */
        /*!! The following is wrong, but sscanf seems to be broken */
        /* MND: use the %n conversion to get scan position */
        *r0 = atof(((char *) s) + i);
        *r1 = strlen(((char *) s) + i) + i;
        return;
}

void
fiScanSInt(FiArr s,FiSInt i,FiSInt * r0,FiSInt * r1)
{
        MutString rest;
        long int l;
        l = strtol((MutString) s + i, &rest, 10);
        *r0 = l;
        *r1  = rest - (MutString) s;
        return;
}


/*****************************************************************************
 *
 * :: Conversion operations
 *
 * They must be able to accept numbers using the Aldor number format since
 * the compiler doesn't perform any conversions. The standard number domains
 * simply pass the literal on to convert()$Machine which drops them here.
 *
 * General Aldor number format is RRrWW.FFeSXX where
 *
 *    RR  is the radix part.
 *    'r' is the radix character.
 *    WW  is the whole part.
 *    '.' is the point character.
 *    FF  is the fractional part.
 *    'e' is the exponent character.
 *    S   is the sign character.
 *    XX  is the exponent part.
 *
 *****************************************************************************/

#define fiRadixChar     ('r')
#define fiRadixBits     (sizeof(FiWord) << 3)
/* Note: << 3 assumes 8 bits per byte */


/*
 * Extract a small unsigned integer of specified radix from a
 * string. The first `ndigs' of the string represent a valid
 * number. On failure we return 0 and may update errno. Note
 * that this function is also used by the bigint scanners.
 */
FiWord
fiScanSmallIntFrString(const char * start,FiWord  ndigs,FiWord  radix)
{
        char    *junk;
        FiWord  ires;
        FiWord  slen;
        char    num[fiRadixBits + 1];

        /*
         * Copy out the number to be scanned. Since we know
         * that the number is small, we know the maximum bit
         * length. This means that we can allocate temporary
         * storage statically which is good. However, we can
         * never trust anyone to get things right so we have
         * a quick test to prevent buffer overflow.
         */
        assert(ndigs <= fiRadixBits);
        slen = (ndigs <= fiRadixBits) ? ndigs : fiRadixBits;
        (void) strncpy(num, start, slen);
        num[slen] = '\0';


        /* Convert the string into an integer */
        errno = 0;
        ires  = strtol(num, &junk, (int)radix);


        /* Were all the characters valid? */
        if (!errno && *junk) errno = EDOM;


        /* Return the result */
        return ires;
}


FiSFlo
fiArrToSFlo(FiArr s)
{
        return (FiSFlo) atof((MutString) s);
}


FiDFlo
fiArrToDFlo(FiArr s)
{
        return (FiDFlo) atof((MutString) s);
}


/*
 * Convert an integer literal of the form RRrWW into an integer. If
 * the literal didn't conform to our expectations then 0 is returned
 * and errno set to EDOM or a value determined by strtol. If the
 * result is too large then the largest possible number is returned
 * and errno will probably be set to ERANGE.
 */
FiSInt
fiArrToSInt(FiArr s)
{
        MutString num, rpos, rest;
        FiSInt retval;
        FiSInt rlen;
        int radix = 10;


        /* We want to work with MutString without coercions */
        num = (MutString)s;


        /* Reset errno */
        errno = 0;


        /* Does this number have an explicit radix? */
        rpos = strchr(num, (int)fiRadixChar);


        /* There must be something before the radix marker */
        if (rpos == num)
        {
                /* Bad number */
                errno = EDOM;
                return (FiSInt)0;
        }


        /* Extract the radix (if any) */
        if (rpos)
        {
                /* Are there any other radix markers? */
                if (strrchr(num, (int)fiRadixChar) != rpos)
                {
                        /* Yes - bad number */
                        errno = EDOM;
                        return (FiSInt)0;
                }


                /* Scan for the radix (a decimal number) */
                rlen = rpos - num;
                radix = (int)fiScanSmallIntFrString(num, rlen, 10);


                /* All okay so far? Valid radix: 2-36 inclusive */
                if (errno || (radix < 2) || (radix > 36))
                        return (FiSInt)0;


                /* Move to the start of the whole part */
                num = rpos + 1;
        }


        /* Convert the whole part using the specified base */
        retval = strtol(num, &rest, radix);


        /* Check for badly formatted input */
        if (retval == 0 && (errno != 0 || num == rest))
        {
                /* Some error - give 0 */
                if (!errno) errno = EDOM;
                retval = (FiSInt) 0;
        }


        /*
         * If an overflow has occurred then retval == LONG_MAX or
         * retval == LONG_MIN. We don't really care either way.
         */
        return (FiSInt) retval;
}

/******************************************************************************
 *
 * :: Conversion of floating point machine types
 *
 *****************************************************************************/

FiArb
fiBoxDFlo(FiDFlo d)
{
        FiDFlo  *ptr;

        ptr = (FiDFlo *) FI_ALLOC(sizeof(FiDFlo), CENSUS_DFlo);
        *ptr = d;
        return (FiArb) ptr;
}

FiDFlo
fiUnBoxDFlo(FiArb p)
{
        FiDFlo  d;

        d = *((FiDFlo *) p);
     /* FI_FREE((FiDFlo *) p); */
        return d;
}

FiWord
fiSFloToWord(FiSFlo sf)
{
        /*
        //  2006/Dec/20
        //
        //  BDS: On ia64 SMP machine silky.sharcnet.ca, the original cast
        //  gives incorrect results in some instances.  It isn't clear
        //  why a different result occurs, but returning the value as a
        //  FiWord in this manner appears to work correctly.
        */
        union {
                FiWord w;
                FiSFlo f;
        } temp;

        temp.f = sf;
        return temp.w;

        /*
        //  Original code before the modification:
        //
        //      return *((FiWord *) &sf);
        */
}

FiSFlo
fiWordToSFlo(FiWord i)
{
        /*
        //  2006/Dec/20
        //
        //  BDS: On ia64 SMP machine silky.sharcnet.ca, the original cast
        //  gives incorrect results in some instances.  It isn't clear
        //  why a different result occurs, but returning the value as a
        //  FiWord in this manner appears to work correctly.
        */
        union {
                FiWord w;
                FiSFlo f;
        } temp;

        temp.w = i;
        return temp.f;


        /*
        //  Original code before the modification:
        //
        //      return *((FiSFlo *) &i);
        */
}

/******************************************************************************
 *
 * :: Platform operations
 *
 *****************************************************************************/

FiWord
fiHalt(FiSInt i)
{
        /* These numbers must be the same as the foamHaltCode enum. */
        switch ((int)i) {
        case 101:
                fiRaiseException((FiWord)"(Aldor error) Bad use of a dependent type");
                exit((int)i);
        case 102:
                fiRaiseException((FiWord)"(Aldor error) Reached a \"never\"");
                exit((int)i);
        case 103:
                fiRaiseException((FiWord)"(Aldor error) Bad union branch.");
                exit((int)i);
        case 104:
                fiRaiseException((FiWord)"(Aldor error) Assertion failed.");
                exit((int)i);
        case 105:
                fiRaiseException((FiWord)"(Aldor error) Bad Fortran recursion.");
                exit((int)i);
        case 106:
                fiRaiseException((FiWord)"(Aldor error) Write to invalid pointer (read-only?).");
                exit((int)i);
        default:
                fiRaiseException((FiWord)"(Aldor error) Halt");
                exit((int)i);
        case -1:
                break;  /* To quiet compilers which think "exit" returns. */
        }
        return 0;
}

FiWord
fiPlatformRTE(void)
{
        return 1;
}

FiWord
fiPlatformOS(void)
{
        int     platno = 0;
        /* Report the environment seen by Aldor programs. */
#if defined(OS_UNIX) || defined(ENV_CYGWIN)
        platno = 1000;
#endif
        return (FiWord) platno;
}

/*****************************************************************************
 *
 * :: Old-style debugger support.
 *
 *****************************************************************************/

static FiWord fiDebugVar;

void
fiSetDebugVar(FiWord v)
{
        static CBool registered;
        fiDebugVar = v;
        if (!registered) {
                stoRootRegion(&fiDebugVar, &fiDebugVar + 1);
                registered = true;
        }
}

FiWord
fiGetDebugVar(void)
{
        return fiDebugVar;
}

/*****************************************************************************
 *
 * :: New-style debugger support.
 *
 *****************************************************************************/

static FiWord fiDebugger[FI_DBG_LIMIT];

void
fiSetDebugger(FiWord event, FiWord v)
{
        FiDbgTag tag = (FiDbgTag) event;
        if ((tag >= FI_DBG_START) && (tag < FI_DBG_LIMIT)) {
                static CBool registered;
                fiDebugger[tag] = v;
                if (!registered) {
                        stoRootRegion(fiDebugger, fiDebugger + FI_DBG_LIMIT);
                        registered = true;
                }
        }
}

FiWord
fiGetDebugger(FiWord event)
{
        FiDbgTag tag = (FiDbgTag) event;
        if ((tag >= FI_DBG_START) && (tag < FI_DBG_LIMIT))
                return fiDebugger[tag];
        else
                return (FiWord)0;
}

/******************************************************************************
 *
 * :: Useful functions
 *
 *****************************************************************************/

local Hash      localStrHash(String s);

FiWord
fiStrHash(FiWord s)
{
        return localStrHash(reinterpret_cast<String>(s));
}

/******************************************************************************
 *
 * :: Fluids
 *
 *****************************************************************************/

local FiFluid   fiPushFluid _of_((void));
FiFluid
fiAddFluid(char * name)
{
        FiFluid new_;

        new_ = fiPushFluid();
        new_->tag = name;
        new_->value = (FiWord) 0xdeadaabb;
        return new_;
}

/* Avoiding macros for debugging porpoises */
local FiFluid
fiPushFluid(void)
{
        FiFluidStack new_, tmp;

        tmp = fiGlobalFluidStack;
        new_ = (FiFluidStack)FI_ALLOC(sizeof(struct fiFluidStack), CENSUS_Fluid);
        fiGlobalFluidStack = new_;

        new_->prev = tmp;

        return (FiFluid) new_;
}

void
fiSetFluid(FiFluid obj,FiWord  val)
{
        obj->value = val;
}

void
fiKillFluid(FiFluid obj)
{
        FI_FREE(obj);
}

FiWord
fiFluidValue(FiFluid obj)
{
        return obj->value;
}

FiFluid
fiGetFluid(char * name)
{
        FiFluidStack s = fiGlobalFluidStack;

        while (s) {
                if (!strcmp(name, s->tag))
                        return (FiFluid) s;
                s = s->prev;
        }
        return NULL;
}

/* Word-carrier adapter used by generated lexical capture initializers. */
FiWord
fiFluidCell(FiWord name)
{
        return (FiWord) fiGetFluid((char *) name);
}

/******************************************************************************
 *
 * :: Fluid State Mangler...
 *
 *****************************************************************************/

/*
 * Dynamic "State" is something that can be extended by external
 * functions, so we make this nice and generic.
 * we need some way of unregistering state functions, but I guess
 * that isn't too important at the moment.
 * [NB: what about fluid.c? ]
 */

void *  fiSaveFIState   (void);
void    fiRestoreFIState(void *);

typedef struct {
        /* should be trying to avoid an alloc/free for each fn */
        int  nbytes;
        void *(*save)(void);
        void (*restore)(void *);
} stateFns;

static stateFns fiStateFns[10];
static int fiNStates;
static volatile int fiStateFnsLock;
static int fiFluidStateRegistered;

static void
fiLockStateFns(void)
{
        while (__sync_lock_test_and_set(&fiStateFnsLock, 1)) { }
}

static void
fiUnlockStateFns(void)
{
        __sync_lock_release(&fiStateFnsLock);
}

static void
fiRegisterStateFnsUnlocked(void *(*save)(void), void (*restore)(void *))
{
        if (fiNStates >= 10)
                bug("fiRegisterStateFns: no way!");
        fiStateFns[fiNStates].save = save;
        fiStateFns[fiNStates].restore = restore;
        fiNStates++;
}

#define firstState(x) x

void
fiRegisterStateFns(void *(*save)(void), void (*restore)(void *))
{
        fiLockStateFns();
        fiRegisterStateFnsUnlocked(save, restore);
        fiUnlockStateFns();
}

void
fiSaveState0(FiState state)
{
        fiSaveStateKind0(state, FI_DYN_CATCH);
}

FiDynamicScope
fiDynamicScopeEnter(int kind)
{
        FiDynamicScope scope = (FiDynamicScope) FI_ALLOC(sizeof(*scope), CENSUS_SaveState);
        scope->previous = fiThreadState.dynamicScopes;
        scope->savedFluid = fiGlobalFluidStack;
        scope->owner = NULL;
        scope->action = NULL;
        scope->kind = kind;
        scope->actionStatus = FI_DYN_ACTION_NONE;
        scope->linked = true;
        scope->finalizerPending = kind == FI_DYN_PROTECT;
        fiThreadState.dynamicScopes = scope;
        return scope;
}

void
fiDynamicScopeRegisterAction(FiDynamicScope scope, FiClos action)
{
        if (!scope || !scope->linked || !action || !action->prog ||
            !action->prog->fcall || scope->actionStatus != FI_DYN_ACTION_NONE ||
            scope->kind == FI_DYN_PROTECT)
                bug("fiDynamicScopeRegisterAction: invalid uniform cleanup action");
        scope->action = action;
        scope->actionStatus = FI_DYN_ACTION_PENDING;
}

static void
fiDynamicScopeExecuteAction(FiDynamicScope scope)
{
        if (scope->actionStatus != FI_DYN_ACTION_PENDING)
                return;
        /* Leave the scope linked while the action runs: it sees this scope's
         * fluid bindings, and a longjmp to an enclosing live handler will
         * revisit the record, observe RUNNING, restore the bindings, and
         * discard it without executing the action a second time. */
        scope->actionStatus = FI_DYN_ACTION_RUNNING;
        (void) ((FiGenericEntry) scope->action->prog->fcall)(scope->action->env,
                                                             0, 0, 0);
        if (fiThreadState.dynamicScopes != scope)
                bug("fiDynamicScopeExecuteAction: action changed its owning scope");
        scope->actionStatus = FI_DYN_ACTION_DONE;
}

static void
fiDynamicScopePop(FiDynamicScope scope)
{
        if (!scope || !scope->linked || fiThreadState.dynamicScopes != scope)
                bug("fiDynamicScopePop: scopes are not properly nested");
        fiGlobalFluidStack = scope->savedFluid;
        fiThreadState.dynamicScopes = scope->previous;
        scope->linked = false;
        FI_FREE(scope);
}

void
fiDynamicScopeLeave(FiDynamicScope scope)
{
        if (!scope || fiThreadState.dynamicScopes != scope)
                bug("fiDynamicScopeLeave: scopes are not properly nested");
        if (!scope->linked)
                bug("fiDynamicScopeLeave: scope is already detached");
        fiDynamicScopeExecuteAction(scope);
        fiDynamicScopePop(scope);
}

void
fiDynamicScopeUnwindTo(FiDynamicScope scope)
{
        while (fiThreadState.dynamicScopes != scope) {
                FiDynamicScope top = fiThreadState.dynamicScopes;
                if (!top)
                        bug("fiDynamicScopeUnwindTo: target scope not active");
                if (!top->linked)
                        bug("fiDynamicScopeUnwindTo: encountered detached scope");
                fiDynamicScopeExecuteAction(top);
                fiDynamicScopePop(top);
        }
}

void
fiSaveStateKind0(FiState state, int kind)
{
        int      count;
        stateFns callbacks[10];
        fiLockStateFns();
        if (!fiFluidStateRegistered) {
                fiRegisterStateFnsUnlocked(fiSaveFIState, fiRestoreFIState);
                fiFluidStateRegistered = 1;
        }
        count = fiNStates;
        memcpy(callbacks, fiStateFns, (size_t) count * sizeof(stateFns));
        fiUnlockStateFns();
        state->next = fiGlobStates;
        state->dynamicScope = fiDynamicScopeEnter(kind);
        state->dynamicScope->owner = state;
        state->nStates = count;
#if OLDWAY
        state->states = (void **)stoAlloc(OB_Other, count * sizeof(void*));
#else
        state->states = (void **)FI_ALLOC(count*sizeof(void*), CENSUS_SaveState);
#endif
        for (int i=0; i<count; i++) {
                state->states[i] = (*callbacks[i].save)();
        }
        fiGlobStates = state;
}

void
fiRestoreState0(FiState state)
{
        stateFns callbacks[10];
        fiLockStateFns();
        memcpy(callbacks, fiStateFns,
               (size_t)state->nStates * sizeof(stateFns));
        fiUnlockStateFns();
        fiDynamicScopeUnwindTo(state->dynamicScope);
        fiDynamicScopeLeave(state->dynamicScope);
        state->dynamicScope = NULL;
        fiGlobStates = state->next;

        for (int i=0; i<state->nStates; i++)
                (*callbacks[i].restore)(state->states[i]);
}

void
fiDynamicScopeDetachFinalizer(FiDynamicScope scope)
{
        if (!scope || scope->kind != FI_DYN_PROTECT ||
            !scope->finalizerPending || !scope->linked ||
            fiThreadState.dynamicScopes != scope)
                bug("fiDynamicScopeDetachFinalizer: invalid Protect scope");
        fiGlobalFluidStack = scope->savedFluid;
        fiThreadState.dynamicScopes = scope->previous;
        scope->previous = NULL;
        scope->linked = false;
}

void
fiDynamicScopeRunFinalizer(FiDynamicScope scope)
{
        if (!scope || scope->kind != FI_DYN_PROTECT || scope->linked ||
            !scope->finalizerPending)
                bug("fiDynamicScopeRunFinalizer: finalizer is not pending");
        /* The generated Protect body is lexically scoped C and can refer to
         * its activation locals, so C99 cannot store it as a generic callback.
         * Consume the pending marker before entering that reentrant body; an
         * exception from it must not schedule the same cleanup twice. */
        scope->finalizerPending = false;
        FI_FREE(scope);
}

void
fiRestoreProtectState0(FiState state)
{
        stateFns callbacks[10];
        if (!state || !state->dynamicScope ||
            state->dynamicScope->kind != FI_DYN_PROTECT ||
            state->dynamicScope->owner != state)
                bug("fiRestoreProtectState0: invalid Protect state");
        fiLockStateFns();
        memcpy(callbacks, fiStateFns,
               (size_t)state->nStates * sizeof(stateFns));
        fiUnlockStateFns();
        fiDynamicScopeUnwindTo(state->dynamicScope);
        fiDynamicScopeDetachFinalizer(state->dynamicScope);
        fiGlobStates = state->next;

        for (int i=0; i<state->nStates; i++)
                (*callbacks[i].restore)(state->states[i]);
}

void
fiUnwind(FiWord target, FiWord value)
{
        FiState state = firstState(fiGlobStates);
        if (target == 0) {
                /* Protect owns cleanup, not a matching exception handler.
                 * Keep routing through its live state, but select the nearest
                 * Catch as destination so each crossed Protect forwards once. */
                FiState handler = state;
                while (handler && handler->dynamicScope &&
                       handler->dynamicScope->kind == FI_DYN_PROTECT)
                        handler = handler->next;
                target = (FiWord)handler;
        }
        state->target = target;
        state->value  = value;
        longjmp(state->machineState, 1);
}

typedef struct {
        FiFluidStack chain;
} fintState;

void *
fiSaveFIState(void)
{
#if OLDWAY
        fintState *state = (fintState *) stoAlloc(OB_Other, sizeof(*state));
#else
        fintState *state = (fintState *)FI_ALLOC(sizeof(*state), CENSUS_SaveState);
#endif
        state->chain = fiGlobalFluidStack;

        return (void*) state;
}

void
fiRestoreFIState(void *state)
{
        fiGlobalFluidStack = ((fintState *) state)->chain;
#if OLDWAY
        stoFree(state);
#else
        FI_FREE(state);
#endif
}

#ifdef FOAM_RTS
#define exnHandler (fiThreadState.exceptionHandlers[0])
#define unhHandler (fiThreadState.exceptionHandlers[1])
#endif

void
fiUnhandledException(FiWord exn)
{
#ifdef FOAM_RTS
        extern FiClos G_LKR1B_aldorUnhandledExceptio;
        /* Call user code */
        Ptr foo = NULL;
        Ptr *pfoo = &foo;
        if (unhHandler == NULL) {
                fiImportGlobal("G_LKR1B_aldorUnhandledExceptio", pfoo);
                if (pfoo) unhHandler = (FiClos) *pfoo;
        }
        if (unhHandler)
                fiCCall1(FiWord, unhHandler, (FiWord) exn);
        else {
                printf("Aldor runtime: there is no exception handler installed.\nNote: There seems to be no aldorUnhandledException function defined\nso it is not possible to continue.\n");
                exit(2);
        }
#else
        /* Shouldn't happen */
#endif
}

void
fiRaiseException(FiWord problem)
{
#ifdef FOAM_RTS
        Ptr foo = NULL;
        Ptr *pfoo;
        pfoo = &foo;
        if (exnHandler == NULL) {
                fiImportGlobal("G_JSAWY_aldorRuntimeException", pfoo);
                if (pfoo) exnHandler = (FiClos) *pfoo;
        }
        if (exnHandler)
                fiCCall2(FiWord, exnHandler, (FiWord) problem, NULL);
        else {
                printf("Aldor runtime: An Aldor runtime error occurred : %s\n\
Note: there seems to be no aldorRuntimeException function defined\n\
so it is not possible to throw an exception.\n", (char *) problem);
                exit(2);
        }
#else
        /*fiExceptionHandler must have been set to fintRaiseException in fint.c */
        if ((void *)*fiExceptionHandler) (*fiExceptionHandler)((char *)problem, NULL);
        else {
                (void) printf("Aldor runtime (interpreter): should never happen : fiExceptionHandler corrupted\nExiting...");
                exit(2);
        }
#endif
}

/******************************************************************************
 *
 * :: Interface to the store management
 *
 *****************************************************************************/

/* Force a garbage collection */
void
fiStoForceGC(void)
{
        stoGc();
}


/* Is the object in the FOAM heap? */
FiBool
fiStoInHeap(FiPtr p)
{
        return (FiBool)stoIsPointer((void * *)p);
}


/* Is the object writable? */
FiSInt
fiStoIsWritable(FiPtr p)
{
        /* FIXME: takes (Pointer)p ... */
        return stoWritablePointer((void * *)p);
}


/* Mark from a pointer: may only be called during a GC */
FiSInt
fiStoMarkObject(FiPtr p)
{
        return stoMarkObject((void *)p);
}


/* Change the storage type of an object */
FiWord
fiStoRecode(FiPtr p, FiSInt t)
{
        /* FIXME: takes (Pointer)p ... */
        return (FiWord)stoRecode((void * *)p, t);
}


/* Introduce a new object type */
void
fiStoNewObject(FiSInt code, FiBool hasPtrs)
{
        stoRegister(code, hasPtrs);
}

/* D072B1 native MinBox helpers. The public BCalls and generated C use the
 * same runtime implementation; their symbol suffix is the selected physical
 * representation, making a compiler/runtime mismatch fail at link time.
 */
FiBool
fiNativeManagedBoxesSupported(void)
{
        return FI_NATIVE_MANAGED_BOXES;
}

static void
fiBoxRequireManagedGc(void)
{
#if !FI_NATIVE_MANAGED_BOXES
        fputs("Native managed Box references require the supported 64-bit BTree conservative collector.\n",
              stderr);
#ifdef FOAM_RTS
        (void) fiHalt((FiSInt) 7203);
        abort();
#else
        /* This is an unavailable native capability, not an interpreted
         * language exception. Do not enter lazy rtexns initialization while
         * rejecting it from an interpreter builtin. */
        exit(2);
#endif
#endif
}

static void
fiBoxRegisterCellClass(void)
{
        static int registered = 0;
        if (!registered) {
                stoRegister(CENSUS_BoxCell, 0);
                registered = 1;
        }
}

static void *
fiBoxAllocateCell(size_t bytes, int hasRef, void *closure)
{
        (void) hasRef;
        (void) closure;
        fiBoxRequireManagedGc();
        fiBoxRegisterCellClass();
        return (void *) fi0Alloc((unsigned long) bytes, CENSUS_BoxCell);
}

static void
fiBoxBadType(void)
{
        (void) fiHalt((FiSInt) 7201);
        abort();
}

static void
fiBoxBadEncoding(void)
{
        (void) fiHalt((FiSInt) 7202);
        abort();
}

static int
fiBoxCell(FiBox box, uint16_t type, size_t size, FoamBoxCell **out)
{
        uintptr_t pointer;
        if (!out || !foamBoxIsMPtr(box) || foamBoxCode(box) != (type & 7u))
                return 0;
        fiBoxRequireManagedGc();
        if (!foamBoxAsPointer(box, &pointer) || !pointer ||
            !fiStoInHeap((FiPtr) pointer) || !fiStoIsWritable((FiPtr) pointer))
                return 0;
        if (!foamBoxAsCell(box, out))
                return 0;
        return (*out)->type_code == type &&
               (*out)->payload_kind == FOAM_BOX_CELL_SCALAR &&
               (*out)->payload_size == size;
}

FiBox
FI_BOX_FN_BOX(Bits32)(FiBits32 value)
{
        FoamBoxWord box;
        if (foamBoxOfUData(value, &box) != FOAM_BOX_OK)
                fiBoxBadEncoding();
        return box;
}

FiBox
FI_BOX_FN_BOX(Int32)(FiBits32 value)
{
        FoamBoxWord box;
        if (foamBoxOfInt32Bits(value, &box) != FOAM_BOX_OK)
                fiBoxBadEncoding();
        return box;
}

FiBox
FI_BOX_FN_BOX(Flo32)(FiSFlo value)
{
        uint32_t    bits;
        FoamBoxWord box;
        memcpy(&bits, &value, sizeof(bits));
        if (foamBoxOfSData(bits, UINT16_C(3), &box) != FOAM_BOX_OK)
                fiBoxBadEncoding();
        return box;
}

FiBox
FI_BOX_FN_BOX(Bits128)(FiBits128 value)
{
        FoamBoxWord box;
        if (foamBoxOfCell(fiBoxAllocateCell, NULL, UINT16_C(4), &value,
                          sizeof(value), NULL, &box) != FOAM_BOX_OK)
                fiBoxBadEncoding();
        return box;
}
FiBox
FI_BOX_FN_BOX(Box32Bits64)(FiBits64 value)
{
        if (!foamBoxFitsUnsigned64(value, 32))
                fiBoxBadEncoding();
        return FI_BOX_FN_BOX(Bits64)(value);
}
FiBox
FI_BOX_FN_BOX(Box32Int64)(FiBits64 value)
{
        if (!foamBoxFitsSigned64(value, 32))
                fiBoxBadEncoding();
        return FI_BOX_FN_BOX(Int64)(value);
}
FiBox
FI_BOX_FN_BOX(Box32Nat64)(FiBits64 value)
{
        if (!foamBoxFitsUnsigned64(value, 32))
                fiBoxBadEncoding();
        return FI_BOX_FN_BOX(Nat64)(value);
}
FiBox
FI_BOX_FN_BOX(Box32Flo64)(FiDFlo value)
{
        (void) value;
        fiBoxBadEncoding();
        return 0;
}
FiBox
FI_BOX_FN_BOX(Box32Bits128)(FiBits128 value)
{
        FoamBoxWord box;
        if (value.hi != 0 || value.lo > UINT32_MAX)
                fiBoxBadEncoding();
        if (foamBoxOfSData((uint32_t) value.lo, UINT16_C(4), &box) !=
            FOAM_BOX_OK)
                fiBoxBadEncoding();
        return box;
}
FiBox
FI_BOX_FN_BOX(Box64Bits128)(FiBits128 value)
{
        FoamBoxWord box;
        if (value.hi != 0)
                fiBoxBadEncoding();
        if (value.lo <= UINT32_MAX) {
                if (foamBoxOfSData((uint32_t) value.lo, UINT16_C(4), &box) !=
                    FOAM_BOX_OK)
                        fiBoxBadEncoding();
                return box;
        }
        return FI_BOX_FN_BOX(Bits128)(value);
}

FiBox
FI_BOX_FN_BOX(Rec)(FiWord value)
{
        fiBoxRequireManagedGc();
        FoamBoxWord box;
        if (foamBoxOfPointer((uintptr_t) value, FOAM_BOX_MNODE, 5, &box) !=
            FOAM_BOX_OK)
                fiBoxBadEncoding();
        return box;
}

FiBits32
FI_BOX_FN_UNBOX(Bits32)(FiBox box)
{
        uint64_t value;
        if (!foamBoxAsUData(box, &value) || value > UINT32_MAX)
                fiBoxBadType();
        return (FiBits32) value;
}

FiBits32
FI_BOX_FN_UNBOX(Int32)(FiBox box)
{
        uint32_t value;
        if (!foamBoxAsInt32Bits(box, &value))
                fiBoxBadType();
        return value;
}

FiSFlo
FI_BOX_FN_UNBOX(Flo32)(FiBox box)
{
        uint32_t    bits;
        FoamBoxCode code;
        FiSFlo      value;
        if (!foamBoxAsSData(box, &bits, &code) || code != UINT16_C(3))
                fiBoxBadType();
        memcpy(&value, &bits, sizeof(value));
        return value;
}

FiBits128
FI_BOX_FN_UNBOX(Bits128)(FiBox box)
{
        FoamBoxCell *cell;
        FiBits128    value;
        uint32_t     data;
        FoamBoxCode  code;
        if (foamBoxAsSData(box, &data, &code) && code == UINT16_C(4)) {
                value.lo = data;
                value.hi = 0;
                return value;
        }
        if (!fiBoxCell(box, UINT16_C(4), sizeof(FiBits128), &cell))
                fiBoxBadType();
        memcpy(&value, cell->payload, sizeof(value));
        return value;
}

FiWord
FI_BOX_FN_UNBOX(Rec)(FiBox box)
{
        fiBoxRequireManagedGc();
        uintptr_t pointer;
        if (foamBoxTag(box) != FOAM_BOX_MNODE || foamBoxCode(box) != 5 ||
            !foamBoxAsPointer(box, &pointer))
                fiBoxBadType();
        return (FiWord) pointer;
}

FiBool
FI_BOX_FN_IS(Bits32)(FiBox box)
{
        uint64_t value;
        return foamBoxAsUData(box, &value) && value <= UINT32_MAX;
}
FiBool
FI_BOX_FN_IS(Int32)(FiBox box)
{
        uint32_t value;
        return foamBoxAsInt32Bits(box, &value);
}
FiBool
FI_BOX_FN_IS(Flo32)(FiBox box)
{
        return foamBoxTag(box) == FOAM_BOX_SDATA &&
               foamBoxCode(box) == UINT16_C(3);
}
FiBool
FI_BOX_FN_IS(Bits128)(FiBox box)
{
        FoamBoxCell *cell;
        uint32_t     data;
        FoamBoxCode  code;
        return (foamBoxAsSData(box, &data, &code) && code == UINT16_C(4)) ||
               fiBoxCell(box, UINT16_C(4), sizeof(FiBits128), &cell);
}
FiBool
FI_BOX_FN_IS(Rec)(FiBox box)
{
        return foamBoxTag(box) == FOAM_BOX_MNODE && foamBoxCode(box) == 5;
}

/* D073 Pair objects are two Box words in collector-scanned native storage.
 * The Pair itself is its MNode/code-6 Box reference; no second Box cell is
 * allocated when the Pair is boxed or unboxed.
 */
struct FiBoxPairFields {
        FiBox car;
        FiBox cdr;
};

static FiBoxPairFields *
fiBoxPairFields(FiBox pair)
{
        fiBoxRequireManagedGc();
        uintptr_t pointer;
        if (foamBoxTag(pair) != FOAM_BOX_MNODE || foamBoxCode(pair) != 6 ||
            !foamBoxAsPointer(pair, &pointer) || !pointer ||
            !fiStoInHeap((FiPtr) pointer) || !fiStoIsWritable((FiPtr) pointer))
                fiBoxBadType();
        return (FiBoxPairFields *) pointer;
}

FiBox
FI_PAIR_FN(Pair_New)(FiBox car, FiBox cdr)
{
        fiBoxRequireManagedGc();
        FiBoxPairFields *fields =
                (FiBoxPairFields *) FI_ALLOC(sizeof(*fields), CENSUS_PtrArray);
        FiBox result;
        if (!fields)
                fiBoxBadEncoding();
        if (foamBoxOfPointer((uintptr_t) fields, FOAM_BOX_MNODE, 6, &result) !=
            FOAM_BOX_OK)
                fiBoxBadEncoding();
        fields->car = car;
        fields->cdr = cdr;
        return result;
}

FiBox FI_PAIR_FN(Pair_Car)(FiBox pair) { return fiBoxPairFields(pair)->car; }
FiBox FI_PAIR_FN(Pair_Cdr)(FiBox pair) { return fiBoxPairFields(pair)->cdr; }
void FI_PAIR_FN(Pair_SetCar)(FiBox pair, FiBox car) { fiBoxPairFields(pair)->car = car; }
void FI_PAIR_FN(Pair_SetCdr)(FiBox pair, FiBox cdr) { fiBoxPairFields(pair)->cdr = cdr; }
FiBox FI_PAIR_FN(BoxPair)(FiBox pair)
{
        (void)fiBoxPairFields(pair);
        return pair;
}
FiBox
FI_PAIR_FN(UnboxPair)(FiBox box)
{
        (void) fiBoxPairFields(box);
        return box;
}
FiBool
FI_PAIR_FN(IsBoxPair)(FiBox box)
{
        return foamBoxTag(box) == FOAM_BOX_MNODE && foamBoxCode(box) == 6;
}

/* D075: native FOAM Arr pointers use the MNode/code-7 reference class. */
FiBox
FI_ARRBOX_FN(BoxArr)(FiArr array)
{
        fiBoxRequireManagedGc();
        FiBox result;
        /* Historical empty native arrays are null. Their existing typed
         * null-address Box preserves identity without a backing allocation. */
        if (foamBoxOfPointer((uintptr_t) array, FOAM_BOX_MNODE, 7, &result) !=
                    FOAM_BOX_OK ||
            (array && !fiStoInHeap((FiPtr) array)))
                fiBoxBadEncoding();
        return result;
}

FiArr
FI_ARRBOX_FN(UnboxArr)(FiBox box)
{
        fiBoxRequireManagedGc();
        uintptr_t pointer;
        if (foamBoxTag(box) != FOAM_BOX_MNODE || foamBoxCode(box) != 7 ||
            !foamBoxAsPointer(box, &pointer) ||
            (pointer && (!fiStoInHeap((FiPtr) pointer) ||
                         !fiStoIsWritable((FiPtr) pointer))))
                fiBoxBadType();
        return (FiArr) pointer;
}

FiBool
FI_ARRBOX_FN(IsBoxArr)(FiBox box)
{
        return foamBoxTag(box) == FOAM_BOX_MNODE && foamBoxCode(box) == 7;
}

/* D078: Het is the existing managed raw-record allocation, directly boxed
 * with its own MNode Code.  RRFmt remains size-only; tracing remains the
 * collector's established conservative scan. */
FiBox
FI_HETBOX_FN(BoxHet)(FiRRec record)
{
        fiBoxRequireManagedGc();
        FiBox result;
        /* A zero-byte RRNew returns null, just as an empty native Arr does.
         * Its typed null-address Box needs no backing allocation. */
        if (foamBoxOfPointer((uintptr_t) record, FOAM_BOX_MNODE, 4, &result) !=
                    FOAM_BOX_OK ||
            (record && !fiStoInHeap((FiPtr) record)))
                fiBoxBadEncoding();
        return result;
}

FiRRec
FI_HETBOX_FN(UnboxHet)(FiBox box)
{
        fiBoxRequireManagedGc();
        uintptr_t pointer;
        if (foamBoxTag(box) != FOAM_BOX_MNODE || foamBoxCode(box) != 4 ||
            !foamBoxAsPointer(box, &pointer) ||
            (pointer && (!fiStoInHeap((FiPtr) pointer) ||
                         !fiStoIsWritable((FiPtr) pointer))))
                fiBoxBadType();
        return (FiRRec) pointer;
}

FiBool
FI_HETBOX_FN(IsBoxHet)(FiBox box)
{
        return foamBoxTag(box) == FOAM_BOX_MNODE && foamBoxCode(box) == 4;
}

/* D079: Gar is the existing variable-length TR allocation, directly boxed
 * with its MNode Code.  The collector continues its conservative scan. */
FiBox
FI_GARBOX_FN(BoxGar)(FiWord recordWord)
{
        fiBoxRequireManagedGc();
        FiBox result;
        FiTR  record = (FiTR) (uintptr_t) recordWord;
        if (!record ||
            foamBoxOfPointer((uintptr_t) record, FOAM_BOX_MNODE, 3, &result) !=
                    FOAM_BOX_OK || !fiStoInHeap((FiPtr) record))
                fiBoxBadEncoding();
        return result;
}

FiTR
FI_GARBOX_FN(UnboxGar)(FiBox box)
{
        fiBoxRequireManagedGc();
        uintptr_t pointer;
        if (foamBoxTag(box) != FOAM_BOX_MNODE || foamBoxCode(box) != 3 ||
            !foamBoxAsPointer(box, &pointer) || !pointer ||
            !fiStoInHeap((FiPtr) pointer) || !fiStoIsWritable((FiPtr) pointer))
                fiBoxBadType();
        return (FiTR) pointer;
}

FiBool
FI_GARBOX_FN(IsBoxGar)(FiBox box)
{
        return foamBoxTag(box) == FOAM_BOX_MNODE && foamBoxCode(box) == 3;
}

/* D072C full-width scalar Boxes.  Codes 6..9 are appended logical identities.
 * Typed SData carries 32-bit-compatible integer values; wider integers and
 * colliding Flo64 NaNs use pointer-free collector cells. */
FiBox
FI_BOX_FN_BOX(Bits64)(FiBits64 value)
{
        FoamBoxWord box;
        if (value <= UINT32_MAX) {
                (void) foamBoxOfSData((uint32_t) value, 6, &box);
                return box;
        }
        if (foamBoxOfCell(fiBoxAllocateCell, NULL, 6, &value, sizeof(value),
                          NULL, &box) != FOAM_BOX_OK)
                fiBoxBadEncoding();
        return box;
}
FiBox
FI_BOX_FN_BOX(Int64)(FiBits64 value)
{
        FoamBoxWord box;
        if (value <= UINT32_C(0x7fffffff) ||
            value >= UINT64_C(0xffffffff80000000)) {
                (void) foamBoxOfSData((uint32_t) value, 7, &box);
                return box;
        }
        if (foamBoxOfCell(fiBoxAllocateCell, NULL, 7, &value, sizeof(value),
                          NULL, &box) != FOAM_BOX_OK)
                fiBoxBadEncoding();
        return box;
}
FiBox
FI_BOX_FN_BOX(Nat64)(FiBits64 value)
{
        FoamBoxWord box;
        if (value <= UINT32_MAX) {
                (void) foamBoxOfSData((uint32_t) value, 8, &box);
                return box;
        }
        if (foamBoxOfCell(fiBoxAllocateCell, NULL, 8, &value, sizeof(value),
                          NULL, &box) != FOAM_BOX_OK)
                fiBoxBadEncoding();
        return box;
}
FiBox
FI_BOX_FN_BOX(Flo64)(FiDFlo value)
{
        FiBits64    bits = fiBits64FromDFlo(value);
        FoamBoxWord box;
        if (foamBoxOfFlo64Bits(bits, &box) == FOAM_BOX_OK)
                return box;
        if (foamBoxOfCell(fiBoxAllocateCell, NULL, 9, &bits, sizeof(bits), NULL,
                          &box) != FOAM_BOX_OK)
                fiBoxBadEncoding();
        return box;
}
static FiBits64
fiBoxScalar64(FiBox box, uint16_t type, int signedData, int smallNat)
{
        FoamBoxCell *cell;
        uint64_t     u;
        int64_t      i;
        uint32_t     d;
        FoamBoxCode  c;
        if (fiBoxCell(box, type, sizeof(FiBits64), &cell)) {
                FiBits64 v;
                memcpy(&v, cell->payload, sizeof(v));
                return v;
        }
        if (foamBoxAsSData(box, &d, &c) && c == type)
                return type == 7 ? (uint64_t) foamBoxSignExtend(d, 32) : d;
        (void) u;
        (void) i;
        if (smallNat && foamBoxAsSData(box, &d, &c) && c == 8)
                return d;
        (void) signedData;
        fiBoxBadType();
        return 0;
}
FiBits64
FI_BOX_FN_UNBOX(Bits64)(FiBox box)
{
        return fiBoxScalar64(box, 6, 0, 0);
}

FiBits64
FI_BOX_FN_UNBOX(Int64)(FiBox box)
{
        return fiBoxScalar64(box, 7, 1, 0);
}

FiBits64
FI_BOX_FN_UNBOX(Nat64)(FiBox box)
{
        return fiBoxScalar64(box, 8, 0, 1);
}

FiDFlo
FI_BOX_FN_UNBOX(Flo64)(FiBox box)
{
        FoamBoxCell *cell;
        FiBits64 bits;
        if (foamBoxTag(box) == FOAM_BOX_QNAN)
                return fiDFloFromBits64(box);
        if (fiBoxCell(box, 9, sizeof(bits), &cell)) {
                memcpy(&bits, cell->payload, sizeof(bits));
                return fiDFloFromBits64(bits);
        }
        fiBoxBadType();
        return 0.0;
}

FiBool
FI_BOX_FN_IS(Bits64)(FiBox b)
{
        uint32_t d;
        FoamBoxCode c;
        FoamBoxCell *cell;
        return (foamBoxAsSData(b, &d, &c) && c == 6) ||
               fiBoxCell(b, 6, 8, &cell);
}

FiBool
FI_BOX_FN_IS(Int64)(FiBox b)
{
        uint32_t d;
        FoamBoxCode c;
        FoamBoxCell *cell;
        return (foamBoxAsSData(b, &d, &c) && c == 7) ||
               fiBoxCell(b, 7, 8, &cell);
}

FiBool
FI_BOX_FN_IS(Nat64)(FiBox b)
{
        uint32_t d;
        FoamBoxCode c;
        FoamBoxCell *cell;
        return (foamBoxAsSData(b, &d, &c) && c == 8) ||
               fiBoxCell(b, 8, 8, &cell);
}

FiBool
FI_BOX_FN_IS(Flo64)(FiBox b)
{
        FoamBoxCell *cell;
        if (foamBoxTag(b) == FOAM_BOX_QNAN)
                return 1;
        return fiBoxCell(b, 9, 8, &cell);
}


/*
 * This function adds a user-defined tracer function for the
 * specified object type. The tracer is an Aldor function.
 */
void
fiStoATracer(FiSInt code, FiClos clos)
{
        stoSetAldorTracer(code, clos);
}

/*
 * This function adds a user-defined tracer function for the
 * specified object type. The tracer is a C function.
 */
void
fiStoCTracer(FiSInt code, FiWord fun)
{
        stoSetTracer(code, (FiPtr)fun);
}


/* Detailed information about the store */
void
fiStoShow(FiSInt flags)
{
        stoShowDetail(flags);
}


/* Create suitable argument for fiStoShow (try "show") */
int
fiStoShowArgs(FiPtr args)
{
        return stoShowArgs((const char *) args);
}


/******************************************************************************
 *
 * :: fiListNil, fiListCons, fiListEmptyP, fiListHead, fiListTail
 *
 * This is an experiment to see if an intrinsic list type is useful
 *
 *****************************************************************************/

FiPtr   fiListNil(void)         { return (FiPtr) NULL; }
FiBool  fiListEmptyP(FiPtr lis) { return !lis; }
FiWord  fiListHead(FiPtr lis)   { return ((FiList *)lis)->data; }
FiPtr   fiListTail(FiPtr lis)   { return (FiPtr)(((FiList *)lis)->next); }


FiPtr
fiListCons(FiWord dat, FiPtr lis)
{
        FiList  *result = (FiList *)FI_ALLOC(sizeof(FiList), CENSUS_Unknown);

        result->data = dat;
        result->next = (FiList *)lis;

        return (FiPtr)result;
}


/******************************************************************************
 *
 * :: strEqual, strHash
 *
 *****************************************************************************/

local CBool
localStrEqual(String s1, String s2)
{
        return !strcmp(s1, s2);
}

local Hash
localStrHash(String s)
{
        Hash   h = 0;
        int    c;

        while ((c = *s++) != 0) {
                h ^= (h << 8);
                h += (charToAscii(c) + 200041);
                h &= 0x3FFFFFFF;
        }
        return h;
}

/******************************************************************************
 *
 * :: Globals linking...
 *
 * Globals linking is performed in this way:
 * 1) Globals are unique by name, so there is a table from names to
 *    GlobalLinkInfo objects (see below)
 * 2) Each module (typically an object file) has a set of globals exported and
 *    a set of globals imported. In the module initialization there is:
 *      - for each global EXPORTED: fiExportGlobal("globName", globName);
 *      - for each global IMPORTED: fiImportGlobal("globName", pGlobName);
 * 3) Follows from (2) that: a) exported globals are static or extern value
 *    provided by the file that exports them; b) imported globals are
 *    represented as pointers to the data in the file that exports them.
 * 4) If a global is imported before exported, then it is added to the list
 *    of unresolved references to that name; the first element of this list
 *    is pointed by the slot unresolved in the structure globalLinkInfo.
 * 5) When a global is exported, then:
 *      - globalLinkInfo.data is set to point to the address of the static
 *         location containing his value,
 *      - globalLinkInfo.size records his size
 *      - all the pointers in the list of unresolved globals are set pointing
 *         to the right location.
 *
 *****************************************************************************/

#define linkDEBUG(x)                            /* x */


/* FiLinkList is a local lists implementation. We need some basic operations on
 * a list of unresolved imports, but we don't want to add list.c to the runtime
 */
typedef struct _fiConsCell * FiLinkList;
typedef struct _fiConsCell {
        Ptr             * import;
        FiLinkList      next;

} fiConsCell;


typedef struct {
        Ptr             data; /* points to a glob once it has been exported */
        int             size;   /* -1 means that it hasn't been exported yet */
        FiLinkList      unresolved;  /* see above */

} * GlobalLinkInfo;


static Table<String, GlobalLinkInfo> tblGlobals;

static void
tblGlobalsInit(void)
{
        static CBool initialized = false;

        if (initialized)
                return;
        else
                initialized = true;
        /* Hack !! */
        osInit();
        fiThreadRoots();
        fiBIntInit();
        stoRegister(OB_BInt, false);

        stoRootRegion(&tblGlobals, &tblGlobals + 1);
        tblGlobals = Table<String, GlobalLinkInfo>::create<&localStrHash, &localStrEqual>();
}

void
fiExportGlobalFun(String name, Ptr p, int size)
{
        GlobalLinkInfo          glInfo;

        linkDEBUG(printf("Exporting %s %d %d\n", name, p, size);)

        tblGlobalsInit();

        glInfo = tblGlobals.get(name, nullptr);
        if (glInfo == 0) {
                glInfo = (GlobalLinkInfo) FI_ALLOC(sizeof(*glInfo), CENSUS_GlobalInfo);
                (void) tblGlobals.set(name, glInfo);
        }
        else if (glInfo->size == -1) {
                FiLinkList p0, next;

                for (p0 = glInfo->unresolved; p0; p0 = next) {
                        *(p0->import) = p;
                        next = p0->next;
                        FI_FREE(p0);
                }
        }
        else {
                linkDEBUG(printf("WARNING: %s already exported!\n", name);)
                assert(p == glInfo->data);
                return;
        }

        stoRootRegion(p, (char *)p + size);
        glInfo->data = p;
        glInfo->size = size;
        glInfo->unresolved = NULL;
}

void
fiImportGlobalFun(String name, Ptr * p)
{
        GlobalLinkInfo          glInfo;

        linkDEBUG(printf("Importing %s: ", name);)

        tblGlobalsInit();

        glInfo = tblGlobals.get(name, nullptr);
        if (glInfo == 0) {
                glInfo = (GlobalLinkInfo) FI_ALLOC(sizeof(*glInfo), CENSUS_GlobalInfo);
                (void) tblGlobals.set(name, glInfo);

                linkDEBUG(printf("unresolved (first time)\n");)

                glInfo->data = NULL;
                glInfo->size = -1;
                glInfo->unresolved = (FiLinkList) FI_ALLOC(sizeof(fiConsCell), CENSUS_GlobalInfo);
                glInfo->unresolved->next = NULL;
                glInfo->unresolved->import = p;
                *p = NULL;
        }
        else if (glInfo->size > -1)   {  /* already exported */
                *p = glInfo->data;
                linkDEBUG(printf("resolved with (%d) %d\n", glInfo, glInfo->data);)
        }
        else {
                FiLinkList      l = (FiLinkList) FI_ALLOC(sizeof(fiConsCell), CENSUS_GlobalInfo);
                linkDEBUG(printf("unresolved (NOT first time)\n");)

                l->next = glInfo->unresolved;
                l->import = p;
                *p = NULL;
                glInfo->unresolved = l;
        }
}

void    (* fiFileInitializer)(char *) = (void (*)(char *)) NULL;


/*****************************************************************************
 *
 * :: Raw record operations
 *
 *****************************************************************************/


/*
 * Create a raw record of the specified format.
 */
FiRRec
fiRawRecordNewFn(FiSInt fmtc, FiSInt *fmtv)
{
        return (FiRRec)fi0Alloc(fmtv[fmtc], CENSUS_RRec);
}


/*
 * Return a pointer to a field in a raw record. This pointer
 * can be viewed as an Aldor record by the caller. We assume
 * that `elt' is a valid field number (counting from 0).
 */
FiWord
fiRawRecordEltFn(FiPtr ptr, FiSInt elt, FiSInt *fmtv)
{
        return (FiWord)((FiSInt)ptr + fmtv[elt]);
}


/*
 * Convert a multi of field sizes into an array of field offsets.
 */
FiPtr
fiRawRecordValues(FiSInt num, ...)
{
        va_list argp;
        FiSInt  i, rsize;
        FiWord  *result;


        /* Allocate enough storage for the result */
        result = (FiWord *)fi0Alloc((num + 1)*sizeof(FiSInt), CENSUS_RRFmt);


        /* Compute record indices from field sizes */
        va_start(argp, num);
        for (i = rsize = 0; i < num; i++)
        {
                result[i] = rsize;
                rsize += va_arg(argp, FiSInt);
        }
        va_end(argp);


        /* Record the total size for the RRNew */
        result[num] = rsize;


        /* Return the array of values */
        return (FiPtr)result;
}


/*
 * Compute the size of a field whose format entry is `fmt'.
 * We assume that values are word-aligned.
 */
FiSInt
fiRawRepSize(FiSInt fmt) {
        FiSInt  extra, size = sizeof(FiWord);

        switch (fmt) {
                case fiTypeInt8() : size = sizeof(FiBits8); break;
                case fiTypeInt16() : size = sizeof(FiBits16); break;
                case fiTypeInt32() : size = sizeof(FiBits32); break;
                case fiTypeInt64() : size = sizeof(FiBits64); break;
                case fiTypeInt128() : size = sizeof(FiBits128); break;

                case fiTypeNil()    :   size = sizeof(FiNil); break;
                case fiTypeChar()   :   size = sizeof(FiChar); break;
                case fiTypeBool()   :   size = sizeof(FiBool); break;
                case fiTypeByte()   :   size = sizeof(FiByte); break;
                case fiTypeHInt()   :   size = sizeof(FiHInt); break;
                case fiTypeSInt()   :   size = sizeof(FiSInt); break;
                case fiTypeBInt()   :   size = sizeof(FiBInt); break;
                case fiTypeSFlo()   :   size = sizeof(FiSFlo); break;
                case fiTypeDFlo()   :   size = sizeof(FiDFlo); break;
                case fiTypeWord()   :   size = sizeof(FiWord); break;
                case fiTypeClos()   :   size = sizeof(FiClos); break;
                case fiTypePtr()    :   size = sizeof(FiPtr); break;
                case fiTypeRec()    :   size = sizeof(FiRec); break;
                case fiTypeArr()    :   size = sizeof(FiArr); break;
                case fiTypeTR()     :   size = sizeof(FiTR); break;

                /* Bad news if we reach this one */
                default           :     break;
        }


        /* Round to word boundary (assuming sizeof(word) = 2^N) */
        extra = size & (sizeof(FiWord) - 1);
        if (extra) size += sizeof(FiWord) - extra;


        /* Return the aligned size */
        return size;
}


/*****************************************************************************
 *
 * :: Runtime export hash code clash checking
 *
 *****************************************************************************/

#if EDIT_1_0_n1_06

/*
 * This code is invoked during domain initialisation and is used to detect
 * name and type code clashes. This check cannot be done a compile time as
 * we do not have concrete type codes for parameterised domains (we have
 * expressions which compute them).
 *
 * There are three kinds of clashes detected here: the first is where there
 * are two exports with precisely the same name and type. For example, two
 * foo exports with type %->%. We assume that the programmer is aware of
 * this and that the exports have the same implementation. We do not show
 * such clashes as they can be very frequent. The second kind of clash is
 * similar: a domain Foo(T) might have exports foo: T->() and foo: X->().
 * When instantiated as Foo(X) we get a clash. Again we assume that the
 * programmer is aware of this but since we cannot match parameters very
 * easily we show them. Future work is to remove these from the output.
 *
 * The third type of clash is due to limitations of the hash code system
 * or bugs in its implementation. Two exports with different names or with
 * different types share the same name and type hash code. We show these.
 */
typedef struct {
        char *dom;
        long got;
        FiSInt *nameh;  /* Name hash codes */
        FiSInt *typeh;  /* Type hash codes */
        char **name;    /* Names */
        char **type;    /* Types */
        FiSInt *arity;  /* Map arity, or -1 for non-map exports */
} ExpTable;

FiWord
fiNewExportTable(char *exporter, long nelts)
{
        ExpTable *result = (ExpTable *)fiAlloc(sizeof(*result));
        result->nameh = (long *)fiAlloc(nelts*sizeof(FiSInt));
        result->typeh = (long *)fiAlloc(nelts*sizeof(FiSInt));
        result->name = (char **)fiAlloc(nelts*sizeof(char *));
        result->type = (char **)fiAlloc(nelts*sizeof(char *));
        result->arity = (FiSInt *)fiAlloc(nelts*sizeof(FiSInt));
        result->dom = exporter;
        result->got = 0;
        return (FiWord)result;
}

static FiSInt
fiExportTypeArity(const char *typ)
{
        const char *arrow = strstr(typ, "->");
        const char *p;
        int         depth = 0;
        FiSInt      commas = 0;

        if (!arrow)
                return -1;
        for (p = typ; p < arrow; p++) {
                if (*p == '(' || *p == '[')
                        depth++;
                else if (*p == ')' || *p == ']')
                        depth--;
                else if (*p == ',' && depth == 1)
                        commas++;
        }
        /* tfPretty prints map arguments as (...) before the arrow. */
        p = typ;
        while (p < arrow && (*p == ' ' || *p == '\t'))
                p++;
        if (p < arrow && *p == '(') {
                const char *q = p + 1;
                while (q < arrow && (*q == ' ' || *q == '\t'))
                        q++;
                if (q < arrow && *q == ')')
                        return 0;
                return commas + 1;
        }
        return 1;
}

void
fiAddToExportTable(ExpTable *t, FiSInt namh, FiSInt typh, char *nam, char *typ)
{
        /* Linear search to see if there is a clash */
        long i;
        FiSInt arity = fiExportTypeArity(typ);
        for (i = 0; i < t->got; i++) {
                /* Check for a clash */
                if (t->nameh[i] != namh) continue;
                if (t->typeh[i] != typh) continue;

                /* Clash! Check for textual equality */
                if (!strcmp(nam, t->name[i]) && !strcmp(typ, t->type[i]))
                        continue; /* We assume they have the same impl */

                /* Display this clash.  A same-name/type-hash collision
                 * between maps of different arity cannot be a benign generic
                 * specialization: runtime dispatch could select a closure with
                 * the wrong calling convention.  Fail closed rather than
                 * continuing into an ABI-invalid call.
                 */
                (void)fprintf(stderr, "\n*** Clash in %s:\n", t->dom);
                (void)fprintf(stderr, "   %s: %s [hash %ld, slot %ld, arity %ld]\n",
                              nam, typ, typh, t->got, (long) arity);
                (void)fprintf(stderr, "   %s: %s [hash %ld, slot %ld, arity %ld]\n",
                              t->name[i], t->type[i], t->typeh[i], i,
                              (long) t->arity[i]);
                if (!strcmp(nam, t->name[i]) && arity >= 0 &&
                    t->arity[i] >= 0 && arity != t->arity[i]) {
                        (void)fprintf(stderr,
                                      "Fatal export hash collision: different map arities.\n");
                        exit(2);
                }
        }

        /* Add to the next free slot in the table */
        t->nameh[t->got] = namh;
        t->typeh[t->got] = typh;
        t->name[t->got] = nam;
        t->type[t->got] = typ;
        t->arity[t->got] = arity;
        t->got++;
}

void
fiFreeExportTable(ExpTable *t)
{
        fiFree((FiPtr)(t->nameh));
        fiFree((FiPtr)(t->typeh));
        fiFree((FiPtr)(t->name));
        fiFree((FiPtr)(t->type));
        fiFree((FiPtr)(t->arity));
        fiFree((FiPtr)t);
}
#endif

ALDOR_C_END

/* B41.7a: immutable link capability, independent of installed libraries.
 * An explicitly linked GMP adapter replaces the weak default and retains a
 * real GMP dependency. No provider registry, runtime dispatch or dlopen policy.
 * Weak *definitions* work without linker-option changes on Mach-O and ELF;
 * Mach-O unresolved weak imports alone do not link in the supported toolchain.
 */
#if defined(CC_HAS_GNU_ATTRIBUTES)
extern "C" __attribute__((weak)) FiBool
fiGmpProviderAvailable(void)
{
        return 0;
}
extern "C" FiBool
fiHostHasGmpProvider(void)
{
        return fiGmpProviderAvailable();
}
#else
extern "C" FiBool
fiHostHasGmpProvider(void)
{
        fputs("linked GMP capability requires supported weak-symbol binding\n",
              stderr);
        abort();
}
#endif
extern "C" FiBool
fiHostUsesBdwGc(void)
{
        return stoUsesBdw();
}
