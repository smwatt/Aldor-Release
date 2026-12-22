///////////////////////////////////////////////////////////////////////////////
//
// fint.cpp: foam interpreter.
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


#include "axlobs.h"

#include <cstring>
#include <limits>
#include <unordered_map>
#include <unordered_set>

#include "syscmd.h"
#include "foam_c.h"
#include "fint.h"
#include "foamc_fint.hpp"
#include "platform.h"

ALDOR_C void *gcTimer(void);
#include "cxxexcept.h"
#include "output.h"
#include "phase.h"
#include "cmdline.h"
#include "optfoam.h"
#include <alloca.h>
#if defined(ENV_POSIX) || defined(ENV_CYGWIN)
# include <sys/mman.h>
# include <unistd.h>
#endif

#if CC_HAS_C_MUSTTAIL
# define FINT_BRIDGE_MUSTTAIL __attribute__((musttail))
# define FINT_BRIDGE_HAS_MUSTTAIL 1
#else
# define FINT_BRIDGE_MUSTTAIL
# define FINT_BRIDGE_HAS_MUSTTAIL 0
#endif


/* #define FiBool               FiWord  */

int     fintMode = FINT_DONT;


/* Exception handling: format of the try-block. */
static int fintCurrentFormat = emptyFormatSlot;


/* Data Object Representation */

typedef Length          FiProgPos;     /* position in the buffer */

struct fmt {
        int                     type;
        MutString                  id;
        int                     protocol;
        int                     format;
        int                     offset;    /* used for lex vars */
};

typedef struct fmt      * Fmt;
typedef struct fintUnit * FintUnit;

struct progInfo {
        FintUnit        unit;                   /* unit in which is contained*/
        MutString          name;                   /* name of the const that defines prog */
        FiProgPos       fiProgPos;              /* pos. of Seq command */
        int             size;                   /* size */
        FiProgPos       * labels;               /* labels */
        int             nLabels;
        int             labelFmt;
        AInt            retType;                /* return type */
        int             mValFmt;
        UByte           bMask;
        Fmt             fmtLoc;                 /* locals */
        int             locsCount;
        Fmt             fmtPar;                 /* parameters */
        int             parsCount;
        UByte           * dfluid;               /* DFluid     */
        UByte           dfluidsCount;
        UByte           * denv;                 /* DEnv       */
        UByte           denvsCount;

        struct fintClosureEntry *bridge;     /* private invocation adapter */
        bool                     usesOwnEnv; /* includes elided chain links */
        int                      dataInputCount, dataInputLocal;
        FiProgPos                dataInputBody;
        FiWord          _progInfo;              /* $$ REMOVE when interfaced w/h C */
};

typedef struct progInfo * ProgInfo;
#define dataObj FiEnvCell
typedef union FiEnvCell * DataObj;
typedef struct mFmt     * MFmt;
typedef struct shDataObj* ShDataObj;

/* Copy exactly the scalar's storage width, including array-element references. */
static FiBits128 fintBitsGet(const void *v, int type)
{
        switch (foamFixedBitWidth(type)) {
        case 1: {
                FiBits1 raw;
                memcpy(&raw, v, sizeof(raw));
                return fiBitsFrom64(raw);
        }
        case 2: {
                FiBits2 raw;
                memcpy(&raw, v, sizeof(raw));
                return fiBitsFrom64(raw);
        }
        case 4: {
                FiBits4 raw;
                memcpy(&raw, v, sizeof(raw));
                return fiBitsFrom64(raw);
        }
        case 8: {
                FiBits8 raw;
                memcpy(&raw, v, sizeof(raw));
                return fiBitsFrom64(raw);
        }
        case 16: {
                FiBits16 raw;
                memcpy(&raw, v, sizeof(raw));
                return fiBitsFrom64(raw);
        }
        case 32: {
                FiBits32 raw;
                memcpy(&raw, v, sizeof(raw));
                return fiBitsFrom64(raw);
        }
        case 64: {
                FiBits64 raw;
                memcpy(&raw, v, sizeof(raw));
                return fiBitsFrom64(raw);
        }
        case 128: {
                FiBits128 raw;
                memcpy(&raw, v, sizeof(raw));
                return raw;
        }
        default:
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           strPrintf("unsupported scalar carrier %d", type));
                return fiBitsFrom64(0);
        }
}
static void fintBitsSet(void *v, int type, FiBits128 bits)
{
        bits = fiBitsMask(foamFixedBitWidth(type), bits);
        switch (foamFixedBitWidth(type)) {
        case 1: {
                FiBits1 raw = (FiBits1) bits.lo;
                memcpy(v, &raw, sizeof(raw));
                break;
        }
        case 2: {
                FiBits2 raw = (FiBits2) bits.lo;
                memcpy(v, &raw, sizeof(raw));
                break;
        }
        case 4: {
                FiBits4 raw = (FiBits4) bits.lo;
                memcpy(v, &raw, sizeof(raw));
                break;
        }
        case 8: {
                FiBits8 raw = (FiBits8) bits.lo;
                memcpy(v, &raw, sizeof(raw));
                break;
        }
        case 16: {
                FiBits16 raw = (FiBits16) bits.lo;
                memcpy(v, &raw, sizeof(raw));
                break;
        }
        case 32: {
                FiBits32 raw = (FiBits32) bits.lo;
                memcpy(v, &raw, sizeof(raw));
                break;
        }
        case 64: {
                FiBits64 raw = (FiBits64) bits.lo;
                memcpy(v, &raw, sizeof(raw));
                break;
        }
        case 128: memcpy(v, &bits, sizeof(bits)); break;
        default: comsgFatal(NULL, ALDOR_E_ExplicitMsg, strPrintf("unsupported scalar carrier %d", type));
        }
}
static int
fintBitsSize(int type)
{
        int n = foamFixedBitWidth(type);
        return (n + BYTE_BITS - 1) / BYTE_BITS;
}

struct mFmt {
        int     fmt;
        DataObj values;

};              /* for multiple values */

struct shDataObj {
        int             refCounter;
        union dataObj   dataObj;
};

# define fintDataSize   sizeof(union dataObj)

typedef DataObj         * Ref;
typedef AInt            dataType;
typedef dataType        * DataType;

/* Interpreter exit states are separate from FOAM types. The interpreted
 * trampoline consumes interpreted transfers; the bridge consumes compiled
 * transfers after the interpreter activation has been released. */
enum FintExitKind {
        FINT_EXIT_NORMAL_RETURN,
        FINT_EXIT_INTERPRETED_TAIL,
        FINT_EXIT_COMPILED_TAIL
};

#define FINT_TAIL_TRANSFER ((dataType) -1)

struct FintDataInput {
        const FiWord *words;
        int           count;
        FiSInt        extent;
};
static void
fintPublishDataInput(const FintDataInput *input)
{
        if (input->extent > FI_GENERIC_TRANSFER_WORDS)
                fiMustTailEnsureExceptionalBuffer(input->extent);
        if (input->extent)
                memcpy(fiDataBuffer(input->extent), input->words,
                       size_t(input->extent) * sizeof(FiWord));
}

struct fintTailCall {
        enum FintExitKind kind;
        ProgInfo          callee;
        FiClos            closure;
        FiEnv             env;
        dataType          returnType;
        int               resultFmt;
        int               resultCount;
        int               argc;
        DataObj           args;
        union dataObj localArgs[FI_GENERIC_ABI_N + FI_GENERIC_TRANSFER_WORDS];
        int          *argTypes;
        int     localArgTypes[FI_GENERIC_ABI_N + FI_GENERIC_TRANSFER_WORDS];
        DataObj argTypeStorage;
        FiWord  physical[FI_GENERIC_ABI_N];
        bool    stagedExceptional;
        FintDataInput dataInput;
};
typedef struct fintTailCall FintTailCall;

struct fintInterpreterExit {
        enum FintExitKind kind;
        FiClos            closure;
        FiEnv             env;
        dataType          returnType;
        int               resultCount;
        int               argc;
        FiWord            physical[FI_GENERIC_ABI_N];
        FiWord            overflow[FI_GENERIC_TRANSFER_WORDS];
        DataObj           args;
        bool              exceptionalPublished;
        bool              dataCall;
};
typedef struct fintInterpreterExit FintInterpreterExit;
typedef AInt            FintLabel;

/****************************************************************************
 *
 ***************************************************************************/


struct lexLevel {
        Fmt             fmtLex;
        int             fmtLexsCount;
        int             fmtSize;
        int             tailOffset;
        int             tailStride;

};

typedef struct lexLevel * LexLevels;
typedef struct lexLevel lexLevel;

struct fintUnit {
        unsigned        unitId;         /* Unique for every loaded unit */
        UByte           * tape;
        Buffer          buf;
        String     name;

        Fmt             fmtGlobs;
        ShDataObj       * globValues;
        int             globsCount;

        Fmt             fmtConsts;
        DataObj         constValues;
        int             constsCount;

        Fmt             fmtFluids;
        int             fluidsCount;

        LexLevels       lexLevels;
        int             lexLevelsCount;

};

typedef struct fintUnit fintUnit;

/* Private invocation metadata, owned/rooted by ProgInfo and retained with its
 * loaded unit. The separately allocated program has the unchanged FiProg representation;
 * captured FiEnv chains contain no adapter metadata. */
struct fintClosureEntry {
        FiProg   program;
        FiWord   tag;
        ProgInfo prog;
        FintUnit unit;
        FiEnv    emptyActivationEnv;
        bool     activationClassified;
        bool     activationCaptured;
};

static const FiWord fintClosureEntryTag = (FiWord) 0x46494e54434c4f53UL;
/* This lookup is used only by Fint, never by generated procedure calls.
 * Entries are rooted by their retained unit's ProgInfo, not this C++ table. */
static std::unordered_map<
        FiProg, struct fintClosureEntry *, std::hash<FiProg>,
        std::equal_to<FiProg>,
        StoRootAllocator<std::pair<const FiProg, struct fintClosureEntry *>>>
        fintBridgePrograms;
static std::unordered_set<ProgInfo, std::hash<ProgInfo>,
                          std::equal_to<ProgInfo>, StoRootAllocator<ProgInfo>>
                                             fintLoadedPrograms;
static thread_local struct fintClosureEntry *fintPendingEntry;
ALDOR_C FiWord  fintInterpreterEntry(FiEnv, FiWord, FiWord, FiWord);
static FiProg   fintInterpreterProgramFor(ProgInfo);
static ProgInfo fintClosureProgInfo(FiClos);
static FiEnv    fintClosureLexEnv(FiClos);
static bool     fintKnownProgInfo(ProgInfo);
static bool     fintCompiledUniformClosure(FiClos);
static bool     fintProgCapturesLocalEnv(ProgInfo);
static void     fintReleaseActivationEnv(ProgInfo);

/**************************************************************************
 *
 * Interface for FintUnit
 *
 *************************************************************************/


# define fintUnitId(u)                  ((u)->unitId)
# define fintUnitTape(u)                ((u)->tape)
# define fintUnitBuffer(u)              ((u)->buf)
# define fintUnitName(u)                ((u)->name)

# define fintUnitGlobs(u)               ((u)->fmtGlobs)
# define fintUnitConsts(u)              ((u)->fmtConsts)
# define fintUnitFluids(u)              ((u)->fmtFluids)
# define fintUnitLexLevels(u)           ((u)->lexLevels)

# define fintUnitGlobsCount(u)          ((u)->globsCount)
# define fintUnitConstsCount(u)         ((u)->constsCount)
# define fintUnitFluidsCount(u)         ((u)->fluidsCount)
# define fintUnitLexLevelsCount(u)      ((u)->lexLevelsCount)
# define fintUnitLexsCount(u,lev)       (((u)->lexLevels[(lev)]).fmtLexsCount)
# define fintUnitFmtSize(u,lev)         (((u)->lexLevels[(lev)]).fmtSize)

# define fintUnitGlobValues(u)          ((u)->globValues)
# define fintUnitConstValues(u)         ((u)->constValues)

/**************************************************************************
 *
 * Basic operation for Format
 *
 *************************************************************************/

# define fmtType(f)             ((f)->type)
# define fmtId(f)               ((f)->id)
# define fmtProtocol(f)         ((f)->protocol)
# define fmtFormat(f)           ((f)->format)
# define fmtOffset(f)           ((f)->offset)

/**************************************************************************
 *
 * Basic operation for globals
 *
 *************************************************************************/

# define globType(n)            ((fintUnitGlobs(unit)[(n)]).type)
# define globId(n)              ((fintUnitGlobs(unit)[(n)]).id)
# define globProtocol(n)        ((fintUnitGlobs(unit)[(n)]).protocol)
# define globValue(n)           (((unit)->globValues[(n)])->dataObj)

/**************************************************************************
 *
 * Basic operation for constants
 *
 *************************************************************************/

# define constType(n)           ((fintUnitConsts(unit)[(n)]).type)
# define constId(n)             ((fintUnitConsts(unit)[(n)]).id)
# define constValue(n)          ((unit)->constValues[(n)])

/**************************************************************************
 *
 * Basic operation for locals
 *
 *************************************************************************/

# define locType(n)             (progInfoFmtLoc(prog)[(n)].type)
# define locId(n)               (progInfoFmtLoc(prog)[(n)].id)
# define locValue(n)            (locValues[(n)])

/**************************************************************************
 *
 * Basic operation for fluids
 *
 *************************************************************************/

# define fluidType(n)           (fintUnitFluids(unit)[(n)].type)
# define fluidId(n)             (fintUnitFluids(unit)[(n)].id)
# define fluidValue(n)          (fluidValues[(n)].fiFluid)

/**************************************************************************
 *
 * Basic operation for parameters
 *
 *************************************************************************/

# define parType(n)             (progInfoFmtPar(prog)[(n)].type)
# define parId(n)               (progInfoFmtPar(prog)[(n)].id)
# define parValue(n)            (bp[(n)+PAR_OFFSET])

/**************************************************************************
 *
 * Basic operation for lexicals
 *
 *************************************************************************/

# define lexType(l,n)         (fintUnitLexLevels(unit)[(prog->denv[(l)])].fmtLex[(n)].type)
# define fmtType0(f,n)        (fintUnitLexLevels(unit)[(f)].fmtLex[(n)].type)
# define lexFormat(f,n)       (fintUnitLexLevels(unit)[(f)].fmtLex[(n)].format)

/**************************************************************************
 *
 * Basic operation for progInfo
 *
 *************************************************************************/

# define progInfoUnit(p)        ((p)->unit)
# define progInfoName(p)        ((p)->name)
# define progInfoTape(p)        ((p)->tape)
# define progInfoSeq(p)         ((p)->fiProgPos)
# define progInfoSize(p)        ((p)->size)
# define progInfoLabels(p)      ((p)->labels)
# define progInfoNLabels(p)     ((p)->nLabels)
# define progInfoLabelFmt(p)    ((p)->labelFmt)
# define progInfoFmtLoc(p)      ((p)->fmtLoc)
# define progInfoRetType(p)     ((p)->retType)
# define progInfoMValFmt(p)     ((p)->mValFmt)
# define progInfoBMask(p)       ((p)->bMask)
# define progInfoLocsCount(p)   ((p)->locsCount)
# define progInfoFmtPar(p)      ((p)->fmtPar)
# define progInfoParsCount(p)   ((p)->parsCount)
# define progInfoDFluid(p)      ((p)->dfluid)
# define progInfoDFluidsCount(p) ((p)->dfluidsCount)
# define progInfoDEnv(p)        ((p)->denv)
# define progInfoDEnvsCount(p)  ((p)->denvsCount)

/* -------------------------------------------------------------- */

/* type is FOAM_Bool, FOAM_Char, etc.
 * ref is a pointer to a dataObj union
 * expr is a dataObj union
 */
/* Canonical fields may be narrower or less aligned than private DataObj
 * cells. Copy their actual C storage width, never a complete evaluation cell. */
static size_t fintStorageSize(int type);
local void fintSetMFmt(DataObj, DataObj);
# define fintSet(type, ref, expr) { \
   union dataObj assignedValue = (expr); \
   if ((type) == FOAM_NOp) fintSetMFmt((ref), &assignedValue); \
   else if (foamIsFixedBitType(type)) fintBitsSet((ref), type, fintBitsGet(&assignedValue, type)); \
   else { \
     if ((type) == FOAM_BInt) assignedValue.fiBInt = (Ptr)bintCopy((BInt)assignedValue.fiBInt); \
     memcpy((void *)(ref), &assignedValue, fintStorageSize(type)); \
   } \
  }

static size_t
fintStorageSize(int type)
{
        if (foamIsFixedBitType(type))
                return (size_t) fintBitsSize(type);
        switch (type) {
#define FINT_SIZE(tag, ctype) case FOAM_##tag: return sizeof(ctype)
                FINT_SIZE(Box, FiBox);
                FINT_SIZE(Char, FiChar);
                FINT_SIZE(Bool, FiBool);
                FINT_SIZE(Byte, FiByte);
                FINT_SIZE(HInt, FiHInt);
                FINT_SIZE(SInt, FiSInt);
                FINT_SIZE(SFlo, FiSFlo);
                FINT_SIZE(DFlo, FiDFlo);
                FINT_SIZE(Word, FiWord);
                FINT_SIZE(Arb, FiArb);
                FINT_SIZE(Nil, FiNil);
                FINT_SIZE(RepCell, FiRepCell);
        default:
                return sizeof(FiPtr); /* pointer-valued FOAM types */
#undef FINT_SIZE
        }
}

static size_t
fintStorageAlign(int type)
{
        /* Legacy IntN tags and BitsN share the same physical carriers. */
        switch (foamFixedBitWidth(type)) {
        case 1:
        case 2:
        case 4:
        case 8:
                return alignof(FiBits8);
        case 16:
                return alignof(FiBits16);
        case 32:
                return alignof(FiBits32);
        case 64:
                return alignof(FiBits64);
        case 128:
                return alignof(FiBits128);
        default:
                break;
        }
        switch (type) {
#define FINT_ALIGN(tag, ctype) case FOAM_##tag: return alignof(ctype)
                FINT_ALIGN(Box, FiBox);
                FINT_ALIGN(Char, FiChar);
                FINT_ALIGN(Bool, FiBool);
                FINT_ALIGN(Byte, FiByte);
                FINT_ALIGN(HInt, FiHInt);
                FINT_ALIGN(SInt, FiSInt);
                FINT_ALIGN(SFlo, FiSFlo);
                FINT_ALIGN(DFlo, FiDFlo);
                FINT_ALIGN(Word, FiWord);
                FINT_ALIGN(Arb, FiArb);
                FINT_ALIGN(Nil, FiNil);
                FINT_ALIGN(RepCell, FiRepCell);
                FINT_ALIGN(Bits1, FiBits1);
                FINT_ALIGN(Bits2, FiBits2);
                FINT_ALIGN(Bits4, FiBits4);
                FINT_ALIGN(Bits8, FiBits8);
                FINT_ALIGN(Bits16, FiBits16);
                FINT_ALIGN(Bits32, FiBits32);
                FINT_ALIGN(Bits64, FiBits64);
                FINT_ALIGN(Bits128, FiBits128);
        default:
                return alignof(FiPtr);
#undef FINT_ALIGN
        }
}

static void
fintLoadField(int type, DataObj result, const void *field)
{
        union dataObj value = {};
        memcpy(&value, field, fintStorageSize(type));
        fintSet(type, result, value);
}

# define fintASetElem(type, ref, n, expr) { \
   switch ((int)type) { \
    case FOAM_Char: ((FiChar *)((ref)->fiArr))[(n)] = (expr).fiChar; break; \
    case FOAM_Bool: ((FiBool *)((ref)->fiArr))[(n)] = (expr).fiBool; break; \
    case FOAM_Byte: ((FiByte *)((ref)->fiArr))[(n)] = (expr).fiByte; break; \
    case FOAM_HInt: ((FiHInt *)((ref)->fiArr))[(n)] = (expr).fiHInt; break; \
    case FOAM_SInt: ((FiSInt *)((ref)->fiArr))[(n)] = (expr).fiSInt; break; \
    case FOAM_BInt: ((FiBInt *)((ref)->fiArr))[(n)] = \
        (FiBInt) bintCopy((BInt) (expr).fiBInt); break; \
    case FOAM_SFlo: ((FiSFlo *)((ref)->fiArr))[(n)] = (expr).fiSFlo; break; \
    case FOAM_DFlo: ((FiDFlo *)((ref)->fiArr))[(n)] = (expr).fiDFlo; break; \
    case FOAM_Word: ((FiWord *)((ref)->fiArr))[(n)] = (expr).fiWord; break; \
    case FOAM_Box: ((FiBox *)((ref)->fiArr))[(n)] = (expr).fiBox; break; \
    case FOAM_Env: ((FiEnv *)((ref)->fiArr))[(n)] = (expr).fiEnv; break; \
    case FOAM_Clos: ((FiClos *)((ref)->fiArr))[(n)] = (expr).fiClos; break; \
    case FOAM_Ptr: ((FiPtr *)((ref)->fiArr))[(n)] = (expr).fiPtr; break; \
    case FOAM_Arr: ((FiArr *)((ref)->fiArr))[(n)] = (expr).fiArr; break; \
    case FOAM_Rec: ((FiRec *)((ref)->fiArr))[(n)] = (expr).fiRec; break; \
    case FOAM_RRec: ((FiRRec *)((ref)->fiArr))[(n)] = (expr).fiPtr; break; \
    case FOAM_TR: ((FiWord *)((ref)->fiArr))[(n)] = (FiWord)(uintptr_t)(expr).fiPtr; break; \
    default: if (foamIsFixedBitType(type)) fintBitsSet((DataObj)((char *)(ref)->fiArr + (n)*fintBitsSize(type)), type, fintBitsGet(&(expr), type)); \
      else { fintWhere(int0);bug("fintASetElem: type %d unimplemented.", type); } \
    } \
}

# define fintAGetElem(type, pdata, ref, n) {   \
   switch ((int)type) {   \
   case FOAM_Char: (pdata)->fiChar = ((FiChar *)((ref)->fiArr))[(n)]; break;  \
    case FOAM_Bool: (pdata)->fiBool = ((FiBool *)((ref)->fiArr))[(n)]; break; \
    case FOAM_Byte: (pdata)->fiByte = ((FiByte *)((ref)->fiArr))[(n)]; break; \
    case FOAM_HInt: (pdata)->fiHInt = ((FiHInt *)((ref)->fiArr))[(n)]; break; \
    case FOAM_SInt: (pdata)->fiSInt = ((FiSInt *)((ref)->fiArr))[(n)]; break; \
    case FOAM_BInt: (pdata)->fiBInt = ((FiBInt *)((ref)->fiArr))[(n)]; break; \
    case FOAM_SFlo: (pdata)->fiSFlo = ((FiSFlo *)((ref)->fiArr))[(n)]; break; \
    case FOAM_DFlo: (pdata)->fiDFlo = ((FiDFlo *)((ref)->fiArr))[(n)]; break; \
    case FOAM_Word: (pdata)->fiWord = ((FiWord *)((ref)->fiArr))[(n)]; break; \
    case FOAM_Box: (pdata)->fiBox = ((FiBox *)((ref)->fiArr))[(n)]; break; \
    case FOAM_Env: (pdata)->fiEnv = ((FiEnv *)((ref)->fiArr))[(n)]; break; \
    case FOAM_Clos: (pdata)->fiClos = ((FiClos *)((ref)->fiArr))[(n)]; break; \
    case FOAM_Ptr: (pdata)->fiPtr = ((FiPtr *)((ref)->fiArr))[(n)]; break; \
    case FOAM_Arr: (pdata)->fiArr = ((FiArr *)((ref)->fiArr))[(n)]; break; \
    case FOAM_Rec: (pdata)->fiRec = ((FiRec *)((ref)->fiArr))[(n)]; break; \
    case FOAM_RRec: (pdata)->fiPtr = ((FiRRec *)((ref)->fiArr))[(n)]; break; \
    case FOAM_TR: (pdata)->fiPtr = (FiPtr)(uintptr_t)((FiWord *)((ref)->fiArr))[(n)]; break; \
    default: if (foamIsFixedBitType(type)) fintBitsSet(pdata, type, fintBitsGet((DataObj)((char *)(ref)->fiArr + (n)*fintBitsSize(type)), type)); \
      else { fintWhere(int0);bug("fintAGetElem: type %d unimplemented.", type); } \
    } \
}

# define fintAGetElemRef(type, pdata, ref, n) {   \
   switch ((int)type) {   \
    case FOAM_Char:(pdata)=(DataObj)(((FiChar *)((ref)->fiArr)) + (n)); break;\
    case FOAM_Bool:(pdata)=(DataObj)(((FiBool *)((ref)->fiArr)) + (n)); break;\
    case FOAM_Byte:(pdata)=(DataObj)(((FiByte *)((ref)->fiArr)) + (n)); break;\
    case FOAM_HInt:(pdata)=(DataObj)(((FiHInt *)((ref)->fiArr)) + (n)); break;\
    case FOAM_SInt:(pdata)=(DataObj)(((FiSInt *)((ref)->fiArr)) + (n)); break;\
    case FOAM_BInt:(pdata)=(DataObj)(((FiBInt *)((ref)->fiArr)) + (n)); break;\
    case FOAM_SFlo:(pdata)=(DataObj)(((FiSFlo *)((ref)->fiArr)) + (n)); break;\
    case FOAM_DFlo:(pdata)=(DataObj)(((FiDFlo *)((ref)->fiArr)) + (n)); break;\
    case FOAM_Word:(pdata)=(DataObj)(((FiWord *)((ref)->fiArr)) + (n)); break;\
    case FOAM_Box:(pdata)=(DataObj)(((FiBox *)((ref)->fiArr)) + (n)); break;\
    case FOAM_Env:(pdata)=(DataObj)(((FiEnv *)((ref)->fiArr)) + (n)); break;\
    case FOAM_Clos:(pdata)=(DataObj)(((FiClos *)((ref)->fiArr)) + (n)); break;\
    case FOAM_Ptr:(pdata)=(DataObj)(((FiPtr *)((ref)->fiArr)) + (n)); break;\
    case FOAM_Arr:(pdata)=(DataObj)(((FiArr *)((ref)->fiArr)) + (n)); break;\
    case FOAM_Rec:(pdata)=(DataObj)(((FiRec *)((ref)->fiArr)) + (n)); break;\
    case FOAM_RRec:(pdata)=(DataObj)(((FiRRec *)((ref)->fiArr)) + (n)); break;\
    case FOAM_TR:(pdata)=(DataObj)(((FiWord *)((ref)->fiArr)) + (n)); break;\
    default: if (foamIsFixedBitType(type)) (pdata) = (DataObj)((char *)(ref)->fiArr + (n)*fintBitsSize(type)); \
      else { fintWhere(int0);bug("fintAGetElemRef: type %d unimplemented.", type); } \
    } \
}

# define fintGetTypeSize(x, type)   { \
  switch ((int)type) { \
         case FOAM_Char: (x) = sizeof(FiChar); break; \
         case FOAM_Bool: (x) = sizeof(FiBool); break; \
         case FOAM_Byte: (x) = sizeof(FiByte); break; \
         case FOAM_HInt: (x) = sizeof(FiHInt); break; \
         case FOAM_SInt: (x) = sizeof(FiSInt); break; \
         case FOAM_BInt: (x) = sizeof(FiBInt); break; \
         case FOAM_SFlo: (x) = sizeof(FiSFlo); break; \
         case FOAM_DFlo: (x) = sizeof(FiDFlo); break; \
         case FOAM_Arr: (x) = sizeof(FiArr); break; \
         case FOAM_Rec: (x) = sizeof(FiRec); break; \
         case FOAM_TR: (x) = sizeof(FiTR); break; \
         case FOAM_Env: (x) = sizeof(FiEnv); break; \
         case FOAM_Prog: (x) = sizeof(FiProg); break; \
         case FOAM_Clos: (x) = sizeof(FiClos); break; \
         case FOAM_Ptr: (x) = sizeof(FiPtr); break; \
         case FOAM_Word: (x) = sizeof(FiWord); break; \
         case FOAM_RRec: (x) = sizeof(FiRRec); break; \
         case FOAM_Arb: (x) = sizeof(FiArb); break; \
         case FOAM_Nil: (x) = sizeof(FiNil); break; \
         case FOAM_RepCell: (x) = sizeof(FiRepCell); break; \
         default: fintWhere(int0);bug("fintGetTypeSize: type %d unimplemented.", type); \
  }}

/* $$!! ----- From foam.c; This should be moved in foam.h ----- */
#define  STD_FORMS      2       /* Number of standard formats.
                                 * I.e. all 4 or 1 bytes.
                                 * Cannot be changed */

#define FFO_ORIGIN      (FOAM_VECTOR_START)
#define FFO_SPAN        (FOAM_LIMIT - FFO_ORIGIN)

/**************************************************************************
 *
 * Tape management
 *
 *************************************************************************/

#define fintGetByte(b)          ((b) = tape[ip++])
#define fintUngetByte()         (ip--)
#define fintGetHInt(i)          {                       \
                       MutString _s = fintGetn(HINT_BYTES); \
                       (i) = UNBYTE2(_s[0],_s[1]);      \
}

#define fintGetSInt(i)          {       \
                       MutString _s = fintGetn(SINT_BYTES); \
                       (i) = (int) UNBYTE4(_s[0],_s[1],_s[2],_s[3]);    \
}

#define fintGetChars(s, cc)                     \
        strncpy(s, fintGetn(cc), cc)

#define FOAM_NARY               (-1)
#define FOAM_FORMAT_GET(tag)       foamWireFormat(tag)
#define FOAM_FORMAT_GET_X(tag)      (((tag)-FFO_ORIGIN)/FFO_SPAN)
#define FOAM_FORMAT_REMOVE(tag,fmt) foamWireDecode(tag, fmt)
#define FOAM_FORMAT_FOR(n) \
        ((long)(n) <= MAX_BYTE ? 1 : 0)

#define fintGetInt(format, i)  { \
        switch (format) {                               \
        case 0:  fintGetSInt(i); break;         \
        case 1:  fintGetByte(i); break;         \
        default: (i) = (format) - STD_FORMS; break;     \
        }                                               \
}

# define fintGetTagFmt(tag, fmt)   {   fintGetByte(tag);  \
                                       fmt = FOAM_FORMAT_GET(tag); \
                                       tag = FOAM_FORMAT_REMOVE((tag),(fmt)); \
                                        }

# define fintGetTagFmtArgc(tag,fmt0,argc0)     {  \
          fintGetTagFmt((tag),(fmt0))           \
          if (foamInfo(tag).argc == FOAM_NARY) \
                fintGetInt(fmt0, argc0) \
          else                                 \
                (argc0) = foamInfo(tag).argc; }


/**************************************************************************
 *
 * Stack management
 *
 * * Main globals for the stack management are:
 *   - bp: points to the base of the current stack frame
 *   - sp: points to the top of the current stack frame
 *   - stack: points to the current stack (see Stack Chaining)
 *
 * * A procedure stack frame consists in:
 *   - header (starting at bp, see below)
 *   - parameters, if any (starting at bp + PAR_OFFSET)
 *   - locals, if any (locValues points to (Loc 0))
 *   - fluids, if any (fluidValues points to (Fluid 0))
 *
 * * Stack Chaining
 * In order to provide a virtually infinite stack, the interpreter stack is
 * organized as a list of segments, with STACK_SIZE as the default capacity.
 * A larger individual allocation gets a segment sized for that request.
 * Three private cells at the allocation base hold its capacity, predecessor
 * and cached next segment. Keep that base rooted, not an interior pointer. No frame or lexical level
 * is moved, including when the cached chain is replaced by a larger segment.
 *************************************************************************/

# define        PAR_OFFSET              9
/* stack[bp + PAR_OFFSET] is the first parameter */


# define        STACK_SIZE              3000
# define        STACK_METADATA          3

local size_t
stackCapacity(DataObj segment)
{
        return size_t(segment[0].fiWord);
}

local DataObj &
stackNext(DataObj segment)
{
        return segment[2].ptr;
}

local DataObj &
stackPrevious(DataObj segment)
{
        return segment[1].ptr;
}

local bool
stackContains(DataObj segment, DataObj cell)
{
        uintptr_t base = (uintptr_t) segment, address = (uintptr_t) cell;
        return address >= base &&
               address - base < stackCapacity(segment) * sizeof(union dataObj);
}

/* Description of a procedure stack frame header: */

# define        stackFrameBp(b)         ((b)[0].ptr)
# define        stackFrameIp(b)         ((b)[1].fiProgPos)
# define        stackFrameLabels(b)     ((b)[2].labels)
# define        stackFrameLabelFmt(b)   ((b)[3].fiChar)
# define        stackFrameLocals(b)     ((b)[4].ptr)
# define        stackFrameLexEnv(b)     ((b)[5].fiEnv)
# define        stackFrameProg(b)       ((b)[6].progInfo)
# define        stackFrameUnit(b)       ((b)[7].unit)
# define        stackFrameFluids(b)     ((b)[8].ptr)

# define        stackAlloc(ptr0,num)    { \
         stackEnsure(num); \
         (ptr0) = sp; sp += (num); \
         }

# define        stackFrameAlloc(nParam) { \
         stackEnsure(size_t(nParam) + PAR_OFFSET); \
         sp->ptr = bp; \
         bp = sp; \
         sp += 2; \
         (sp++)->labels = labels;   \
         (sp++)->fiChar = (char) labelFmt; \
         (sp++)->ptr = locValues;\
         (sp++)->fiEnv = lexEnv; \
         (sp++)->progInfo = prog; \
         (sp++)->fiUnit = unit; \
         (sp++)->ptr = fluidValues; \
         sp += nParam + 1; }

# define        stackFrameFree()        { \
          ip = bp[1].fiProgPos;  \
          labels = bp[2].labels;  \
          labelFmt = (int) bp[3].fiChar;  \
          locValues = bp[4].ptr; \
          lexEnv = bp[5].fiEnv; \
          prog = bp[6].progInfo; \
          unit = bp[7].fiUnit; \
          fluidValues = bp[8].ptr; \
          tape = fintUnitTape(unit); \
          while (!stackContains(stack, bp)) stack = stackPrevious(stack);\
          sp = bp; \
          bp = bp->ptr; \
          lev0= (DataObj) lexEnv->level; }

/*
!! NO GOOD with stackChaining
# define        stackPush(type, data)   {fintSet((type),sp,(data)); sp++;}
# define        stackPop()              (sp--, *sp)
*/
/* NOTE: Usage for stackPop(): x = stackPop().fiSInt, etc. */


# define        fintEnvPush(lxEnv, lv, en) { \
        lxEnv = (FiEnv) fintAlloc(struct _FiEnv, 1); \
        lxEnv->level = (Ptr) lv; lxEnv->next = (en); \
        lxEnv->info = (FiWord) NULL; }

# define        fintClosMake(cl,en,pr)   {  \
           (cl) = (FiClos) fintAlloc(struct _FiClos,1); \
           if (optIsMustTailWanted() || fintBridgeEnabled) { \
             (cl)->prog = fintInterpreterProgramFor((ProgInfo)(pr).fiProgPos);  \
             (cl)->env = (en).fiEnv; \
           } else { \
             (cl)->prog = (FiProg) (pr).fiProgPos;  \
             (cl)->env = (en).fiEnv; \
           }}

/*
 * This value is the number of stack frames printed before executing an
 * halt instr.
 */
#define FINT_BACKTRACE_CUTOFF           23

/**************************************************************************
 *
 * Heap management
 *
 *************************************************************************/
# define fintAlloc(type,n)      ((DataObj) stoAlloc(OB_Other, sizeof(type) * (n)))
# define fintFree(p)            stoFree((p))
# define fintFree0(p)           if (p) stoFree(p)

static bool fintHasInterpreterClosures;
static bool fintBridgeEnabled;

static bool
fintUniformWordType(int type)
{
        /* The interpreter preserves SInt while the uniform ABI transports
         * the same native-width bits using the FiWord physical carrier. */
        return type == FOAM_Word || type == FOAM_SInt;
}

/* A closure is a pointer-sized logical value transported in the same FiWord
 * register as scalar words. The FOAM interpreter retains its logical tag. */
static bool
fintUniformCarrierType(int type)
{
        int width = foamFixedBitWidth(type);
        if (width >= 1 && width <= FI_GENERIC_ABI_WORD_BITS)
                return true;
        if (type == FOAM_Box)
                return sizeof(FiBox) <= sizeof(FiWord);
        switch (type) {
        case FOAM_Nil:
        case FOAM_Char:
        case FOAM_Bool:
        case FOAM_Byte:
        case FOAM_HInt:
        case FOAM_SFlo:
        case FOAM_DFlo:
        case FOAM_Arb:
        case FOAM_BInt:
        case FOAM_Env:
        case FOAM_Prog:
        case FOAM_Clos:
        case FOAM_Arr:
        case FOAM_TR:
        case FOAM_Ptr:
        case FOAM_RRec:
        case FOAM_CEnv:
        case FOAM_CProg:
                return true;
        default:
                return fintUniformWordType(type);
        }
}

static bool
fintUniformSameCarrier(int left, int right)
{
        return left == right ||
               (fintUniformWordType(left) && fintUniformWordType(right));
}

static bool
fintUniformVoidProcedure(ProgInfo p)
{
        return p && progInfoRetType(p) == FOAM_NOp &&
               (progInfoMValFmt(p) == 0 ||
                progInfoMValFmt(p) == emptyFormatSlot);
}

static int
fintUniformResultCount(ProgInfo p)
{
        int format;
        if (!p)
                return -1;
        if (progInfoRetType(p) != FOAM_NOp)
                return 1;
        format = progInfoMValFmt(p);
        if (format == 0 || format == emptyFormatSlot)
                return 0;
        if (format < 0 || format >= fintUnitLexLevelsCount(progInfoUnit(p)))
                return -1;
        return fintUnitLexsCount(progInfoUnit(p), format);
}

static int
fintResultFormatType(FintUnit u, int format, int index)
{
        return fintUnitLexLevels(u)[format].fmtLex[index].type;
}

static bool
fintUniformResultFormat(FintUnit u, int format, int expected)
{
        if (expected < 0)
                return false;
        if (expected == 0)
                return format == 0 || format == emptyFormatSlot ||
                       (u && format > 0 && format < fintUnitLexLevelsCount(u) &&
                        fintUnitLexsCount(u, format) == 0);
        if (!u || format <= 0 || format >= fintUnitLexLevelsCount(u) ||
            fintUnitLexsCount(u, format) != expected)
                return false;
        for (int i = 0; i < expected; ++i)
                if (!fintUniformCarrierType(fintResultFormatType(u, format, i)))
                        return false;
        return true;
}

static bool
fintUniformResultContractMatches(ProgInfo caller, int callerCount,
                                 FintUnit callUnit, int callFormat,
                                 int callCount, int callType)
{
        int callerFormat;
        if (!caller || callerCount != callCount)
                return false;
        if (callCount == 0)
                return true;
        if (callType != FOAM_NOp) {
                if (callCount != 1 || !fintUniformCarrierType(callType))
                        return false;
                if (progInfoRetType(caller) != FOAM_NOp)
                        return fintUniformSameCarrier(progInfoRetType(caller),
                                                      callType);
                callerFormat = progInfoMValFmt(caller);
                return callerFormat > 0 &&
                       callerFormat <
                               fintUnitLexLevelsCount(progInfoUnit(caller)) &&
                       fintUnitLexsCount(progInfoUnit(caller), callerFormat) ==
                               1 &&
                       fintUniformSameCarrier(
                               fintResultFormatType(progInfoUnit(caller),
                                                    callerFormat, 0),
                               callType);
        }
        if (!fintUniformResultFormat(callUnit, callFormat, callCount) ||
            progInfoRetType(caller) != FOAM_NOp)
                return false;
        callerFormat = progInfoMValFmt(caller);
        if (callerFormat <= 0 ||
            callerFormat >= fintUnitLexLevelsCount(progInfoUnit(caller)) ||
            fintUnitLexsCount(progInfoUnit(caller), callerFormat) != callCount)
                return false;
        for (int i = 0; i < callCount; ++i)
                if (!fintUniformSameCarrier(
                            fintResultFormatType(progInfoUnit(caller),
                                                 callerFormat, i),
                            fintResultFormatType(callUnit, callFormat, i)))
                        return false;
        return true;
}

static bool
fintUniformBridgeProcedure(ProgInfo p)
{
        int resultCount = fintUniformResultCount(p);
        if (!p || resultCount < 0 ||
            (progInfoRetType(p) != FOAM_NOp &&
             !fintUniformCarrierType(progInfoRetType(p))))
                return false;
        for (int i = 0; i < progInfoParsCount(p); ++i)
                if (!fintUniformCarrierType(progInfoFmtPar(p)[i].type))
                        return false;
        if (progInfoRetType(p) == FOAM_NOp)
                return fintUniformResultFormat(progInfoUnit(p),
                                               progInfoMValFmt(p), resultCount);
        return true;
}

static FiWord
fintUniformWordValue(int type, union dataObj value)
{
        int width = foamFixedBitWidth(type);
        if (width >= 1 && width <= FI_GENERIC_ABI_WORD_BITS)
                return (FiWord) fintBitsGet(&value, type).lo;
        return type == FOAM_Box     ? (FiWord) value.fiBox
               : type == FOAM_SFlo  ? (FiWord) fiBits32FromSFlo(value.fiSFlo)
               : type == FOAM_DFlo  ? (FiWord) fiBits64FromDFlo(value.fiDFlo)
               : type == FOAM_Clos  ? (FiWord) value.fiClos
               : type == FOAM_Arr   ? (FiWord) value.fiArr
               : type == FOAM_TR    ? (FiWord) value.fiTR
               : type == FOAM_Ptr   ? (FiWord) value.fiPtr
               : type == FOAM_RRec  ? (FiWord) value.fiRec
               : type == FOAM_CEnv  ? (FiWord) value.fiEnv
               : type == FOAM_CProg ? (FiWord) value.fiProgPos
               : type == FOAM_Env   ? (FiWord) value.fiEnv
               : type == FOAM_Prog  ? (FiWord) value.fiProgPos
               : type == FOAM_BInt  ? (FiWord) value.fiBInt
               : type == FOAM_Nil   ? (FiWord) value._fiNil
               : type == FOAM_SInt  ? (FiWord) value.fiSInt
               : type == FOAM_Arb   ? (FiWord) value.fiArb
               : type == FOAM_Bool  ? (FiWord) value.fiBool
               : type == FOAM_Char  ? (FiWord) value.fiChar
               : type == FOAM_Byte  ? (FiWord) value.fiByte
               : type == FOAM_HInt  ? (FiWord) value.fiHInt
                                    : value.fiWord;
}

static void
fintUniformSetValue(int type, DataObj result, FiWord value)
{
        int width = foamFixedBitWidth(type);
        if (width >= 1 && width <= FI_GENERIC_ABI_WORD_BITS)
                fintBitsSet(result, type, fiBitsFrom64((uint64_t) value));
        else if (type == FOAM_Box)
                result->fiBox = (FiBox) value;
        else if (type == FOAM_SFlo)
                result->fiSFlo = fiSFloFromBits32((FiBits32) value);
        else if (type == FOAM_DFlo)
                result->fiDFlo = fiDFloFromBits64((FiBits64) value);
        else if (type == FOAM_Clos)
                result->fiClos = (FiClos) value;
        else if (type == FOAM_Arr)
                result->fiArr = (FiArr) value;
        else if (type == FOAM_TR)
                result->fiTR = (FiTR) value;
        else if (type == FOAM_Ptr)
                result->fiPtr = (FiPtr) value;
        else if (type == FOAM_RRec)
                result->fiRec = (FiRec) value;
        else if (type == FOAM_CEnv)
                result->fiEnv = (FiEnv) value;
        else if (type == FOAM_CProg)
                result->fiProgPos = (FiProgPos) value;
        else if (type == FOAM_Env)
                result->fiEnv = (FiEnv) value;
        else if (type == FOAM_Prog)
                result->fiProgPos = (FiProgPos) value;
        else if (type == FOAM_BInt)
                result->fiBInt = (FiBInt) value;
        else if (type == FOAM_Nil)
                result->_fiNil = (FiNil) value;
        else if (type == FOAM_SInt)
                result->fiSInt = fiBitsToSInt((uint64_t) value);
        else if (type == FOAM_Arb)
                result->fiArb = fiBitsToSInt((uint64_t) value);
        else if (type == FOAM_Bool)
                result->fiBool = fiBitsToSInt((uint64_t) value);
        else if (type == FOAM_Char)
                result->fiChar = (FiChar) value;
        else if (type == FOAM_Byte)
                result->fiByte = (FiByte) value;
        else if (type == FOAM_HInt)
                result->fiHInt = fiBitsToHInt((uint64_t) value);
        else
                result->fiWord = value;
}

/* A four-argument uniform entry has no program argument. A procedure-owned
 * tail-jump adapter supplies that information without altering the captured
 * environment or any ordinary compiled call. Only bridge creation maps code.
 * Fint is single-threaded: these adapters belong to their creating thread,
 * like its execution registers and live interpreter context. */
static FiFun
fintMakeEntryAdapter(struct fintClosureEntry *entry)
{
#if ((defined(ENV_POSIX) || defined(ENV_CYGWIN)) && \
     (defined(HW_ARM64) || defined(HW_X86_64))) || \
    (defined(ENV_POSIX) && defined(HW_RISCV64))
        size_t bytes = (size_t) sysconf(_SC_PAGESIZE);
        void  *code = mmap(NULL, bytes, PROT_READ | PROT_WRITE,
                           MAP_PRIVATE | MAP_ANON, -1, 0);
        if (code == MAP_FAILED)
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           "cannot allocate interpreter entry adapter");
# if defined(HW_ARM64) || defined(HW_RISCV64)
#  if defined(HW_ARM64)
        /* x0..x3 and LR are unchanged; x16/x17 are ABI scratch registers. */
        const uint32_t instructions[] = {0x580000d0, 0x580000f1, 0xf9000211,
                                         0x580000f0, 0xd61f0200, 0xd503201f};
#  else
        /* RV64: t0 points at this entry, followed at byte 24 by the
         * aligned literals. Publish to the creating thread's pending slot
         * and jump without linking. Leave a0..a3, ra, sp and tp intact. */
        const uint32_t instructions[] = {
                0x00000297, /* auipc t0, 0     */
                0x0182b303, /* ld    t1, 24(t0) */
                0x0202b383, /* ld    t2, 32(t0) */
                0x00733023, /* sd    t2, 0(t1)  */
                0x0282b283, /* ld    t0, 40(t0) */
                0x00028067  /* jr    t0         */
        };
        static_assert(sizeof(instructions) == 24 && sizeof(uintptr_t) == 8);
#  endif
        uintptr_t      literals[] = {(uintptr_t) &fintPendingEntry,
                                     (uintptr_t) entry,
                                     (uintptr_t) &fintInterpreterEntry};
        memcpy(code, instructions, sizeof(instructions));
        memcpy((char *) code + sizeof(instructions), literals,
               sizeof(literals));
# else
        /* r10/r11 are scratch on both SysV and Win64.  Preserve arguments,
         * return address and any caller-provided shadow space. */
        unsigned char instructions[] = {
                0x49, 0xbb, 0, 0, 0, 0, 0, 0, 0,    0,    0x49, 0xba,
                0,    0,    0, 0, 0, 0, 0, 0, 0x4d, 0x89, 0x13, 0x49,
                0xbb, 0,    0, 0, 0, 0, 0, 0, 0,    0x41, 0xff, 0xe3};
        uintptr_t target = (uintptr_t) &fintPendingEntry;
        memcpy(instructions + 2, &target, sizeof(target));
        target = (uintptr_t) entry;
        memcpy(instructions + 12, &target, sizeof(target));
        target = (uintptr_t) &fintInterpreterEntry;
        memcpy(instructions + 25, &target, sizeof(target));
        memcpy(code, instructions, sizeof(instructions));
# endif
        if (mprotect(code, bytes, PROT_READ | PROT_EXEC) != 0) {
                munmap(code, bytes);
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           "cannot protect interpreter entry adapter");
        }
        __builtin___clear_cache((char *) code, (char *) code + bytes);
        /* Units with escaped closures are retained by fintFini. The code page
         * has the same process lifetime; its literals are not collector roots. The
         * descriptor itself is rooted through its ProgInfo, never through code. */
        return (FiFun) code;
#else
        (void) entry;
        comsgFatal(
                NULL, ALDOR_E_ExplicitMsg,
                "interpreter uniform entry adapters unsupported on this host");
        return (FiFun) 0;
#endif
}

static FiProg
fintInterpreterProgramFor(ProgInfo p)
{
        if (!p->bridge) {
                struct fintClosureEntry *entry =
                        (struct fintClosureEntry *) fintAlloc(
                                struct fintClosureEntry, 1);
                memset(entry, 0, sizeof(*entry));
                entry->tag = fintClosureEntryTag;
                entry->prog = p;
                entry->unit = progInfoUnit(p);
                entry->program = (FiProg) fintAlloc(struct _FiProg, 1);
                memset(entry->program, 0, sizeof(*entry->program));
                entry->program->fcall = fintMakeEntryAdapter(entry);
                entry->program->data = p->_progInfo;
                p->bridge = entry;
                fintBridgePrograms.emplace(entry->program, entry);
        }
        fintHasInterpreterClosures = true;
        return p->bridge->program;
}

static struct fintClosureEntry *
fintClosureEntry(FiClos clos)
{
        if (!clos || !clos->prog)
                return NULL;
        auto found = fintBridgePrograms.find(clos->prog);
        if (found == fintBridgePrograms.end())
                return NULL;
        struct fintClosureEntry *entry = found->second;
        if (entry->tag != fintClosureEntryTag) {
                (void) fprintf(stderr,
                               "invalid interpreted closure descriptor\n");
                abort();
        }
        return entry;
}

static ProgInfo
fintClosureProgInfo(FiClos clos)
{
        struct fintClosureEntry *entry = fintClosureEntry(clos);
        if (!entry) {
                ProgInfo legacy = (ProgInfo) clos->prog;
                if (fintKnownProgInfo(legacy))
                        return legacy;
                (void) fprintf(
                        stderr,
                        "unsupported compiled closure in interpreter dispatch\n");
                abort();
        }
        return entry->prog;
}

/* PRef is the existing mutable program-data word, not invocation metadata.
 * Private interpreted handles and their promoted native program share it. */
static FiWord *
fintProgramData(FiProgPos program)
{
        ProgInfo p = (ProgInfo) program;
        if (fintKnownProgInfo(p))
                return p->bridge ? &p->bridge->program->data : &p->_progInfo;
        return &((FiProg) program)->data;
}

static FiProgPos
fintClosureProgramValue(FiClos closure)
{
        auto *entry = fintClosureEntry(closure);
        if (entry)
                return (FiProgPos) entry->prog;
        return (FiProgPos) closure->prog;
}

static FiEnv
fintClosureLexEnv(FiClos clos)
{
        /* CEnv is the same canonical captured chain for every closure. */
        return clos->env;
}

/**************************************************************************
 *************************************************************************/


#define         POS_LEX_FMT             4

#define         DECL_INIT_SIZE          15

#define fiTrue                          ((FiBool) 1)
#define fiFalse                         ((FiBool) 0)

/* This macro is used to cast FOAM_Bool to FOAM_Word. This is usefull because
 * in a foam program sometime an expr of type Word/SInt is used as an expr. of
 * type Bool.
 */
#define fintForceBoolToWord(expr, t) if (t == FOAM_Bool) expr.fiWord = (FiWord) expr.fiBool

/*
 * Whenever a block of statements are protected by
 * fiBlock() or fiVoidBlock(), the fintCurrentFormat
 * global MUST be saved and restored. It must also
 * be saved when using fiProtect() but that never
 * seems to be used in the interpreter.
 */
#define fintBlock(ok, val, exn, expr)   \
{                                       \
        int __fmt = fintCurrentFormat;  \
        fiBlock(ok, val, exn, expr);    \
        fintCurrentFormat = __fmt;      \
}

#define fintVoidBlock(ok, exn, expr)    \
{                                       \
        int __fmt = fintCurrentFormat;  \
        fiVoidBlock(ok, exn, expr);     \
        fintCurrentFormat = __fmt;      \
}


/******************************************************************************
 *
 * :: Debug Stuff
 *
 *****************************************************************************/
#ifdef NDEBUG

#define fintDEBUG(x)
#define fintLinkDEBUG(x)
#undef  assert
#define assert(x)
#define softAssert(x)
#define hardAssert(x)
#define fintStoDEBUG(x)

#define         fintTypedEval(pExpr,t)          fintEval(pExpr)
#define         fintGetTypedReference(pExpr,t)  fintGetReference(pExpr)
#else /* !NDEBUG */

local bool      fintSoftAssertIsOn = false;
local long      instrBreak = -1;

#define fintDEBUG(x)                    if (fintDebug) x
#define fintLinkDEBUG(x)                if (fintLinkDebug) x
#define fintStoDEBUG(x)                 if (fintStoDebug ) x
#define softAssert(x)                   if (!fintSoftAssertIsOn || x) ; else fintSoftAssert(Enstring(x), __FILE__, __LINE__)
#define hardAssert(x)                   if (x) ; else fintHardAssert(Enstring(x), __FILE__, __LINE__)

#define         fintTypedEval(pExpr,t) { \
        dataType type = fintEval(pExpr); \
        assert(type == t || type == FOAM_Word || type == FOAM_Nil); \
}

#define         fintGetTypedReference(pExpr,t) { \
        dataType type = fintGetReference(pExpr); \
        assert(type == t); \
}
#endif /* NDEBUG */

/**************************************************************************
 * Foreign function data structures
 *************************************************************************/


enum fintForeignTag {
        FINT_FOREIGN_fiFluidCell,
        FINT_FOREIGN_fputs,
        FINT_FOREIGN_fputss,
        FINT_FOREIGN_fgetss,
        FINT_FOREIGN_isatty,
        FINT_FOREIGN_fileno,
        FINT_FOREIGN_stdinFile,
        FINT_FOREIGN_stdoutFile,
        FINT_FOREIGN_stderrFile,
        FINT_FOREIGN_formatSInt,
        FINT_FOREIGN_formatBInt,
        FINT_FOREIGN_formatSFloat,
        FINT_FOREIGN_formatDFloat,
        FINT_FOREIGN_fiSetDebugVar,
        FINT_FOREIGN_fiGetDebugVar,
        FINT_FOREIGN_fiSetDebugger,
        FINT_FOREIGN_fiGetDebugger,
        FINT_FOREIGN_fputc,
        FINT_FOREIGN_fgets,
        FINT_FOREIGN_fiPowf,
        FINT_FOREIGN_fiSystemVoid,
        FINT_FOREIGN_sqrt,
        FINT_FOREIGN_pow,
        FINT_FOREIGN_log,
        FINT_FOREIGN_log10,
        FINT_FOREIGN_exp,
        FINT_FOREIGN_sin,
        FINT_FOREIGN_cos,
        FINT_FOREIGN_tan,
        FINT_FOREIGN_sinh,
        FINT_FOREIGN_cosh,
        FINT_FOREIGN_tanh,
        FINT_FOREIGN_asin,
        FINT_FOREIGN_acos,
        FINT_FOREIGN_atan,
        FINT_FOREIGN_atan2,
        FINT_FOREIGN_fopen,
        FINT_FOREIGN_fclose,
        FINT_FOREIGN_fflush,
        FINT_FOREIGN_fiFflush,
        FINT_FOREIGN_fgetc,
        FINT_FOREIGN_fseek,
        FINT_FOREIGN_ftell,
        FINT_FOREIGN_mainArgc,
        FINT_FOREIGN_mainArgv,
        FINT_FOREIGN_strLength,
        FINT_FOREIGN_fiStrHash,
        /* recent stuff 1.1.9d */
        FINT_FOREIGN_fiDoubleHexPrintToString,
        FINT_FOREIGN_fiInitialiseFpu,
        FINT_FOREIGN_fiIeeeGetRoundingMode,
        FINT_FOREIGN_fiIeeeSetRoundingMode,
        FINT_FOREIGN_fiIeeeGetEnabledExceptions,
        FINT_FOREIGN_fiIeeeSetEnabledExceptions,
        FINT_FOREIGN_fiIeeeGetExceptionStatus,
        FINT_FOREIGN_fiIeeeSetExceptionStatus,

        FINT_FOREIGN_fiDFloMantissa,
        FINT_FOREIGN_fiDFloExponent,
        FINT_FOREIGN_fiSFloMantissa,
        FINT_FOREIGN_fiSFloExponent,

        /* Operating System Interface */
        FINT_FOREIGN_osRun,
        FINT_FOREIGN_osRunConcurrent,
        FINT_FOREIGN_osRunQuoteArg,
        FINT_FOREIGN_osCpuTime,
        FINT_FOREIGN_osDate,
        FINT_FOREIGN_osGetEnv,
        FINT_FOREIGN_osPutEnv,
        FINT_FOREIGN_osPutEnvIsKept,
        FINT_FOREIGN_osIoRdMode,
        FINT_FOREIGN_osIoWrMode,
        FINT_FOREIGN_osIoApMode,
        FINT_FOREIGN_osIoRbMode,
        FINT_FOREIGN_osIoWbMode,
        FINT_FOREIGN_osIoAbMode,
        FINT_FOREIGN_osIoRubMode,
        FINT_FOREIGN_osIoWubMode,
        FINT_FOREIGN_osIoAubMode,
        FINT_FOREIGN_osObjectFileType,
        FINT_FOREIGN_osExecFileType,
        FINT_FOREIGN_osCurDirName,
        FINT_FOREIGN_osTmpDirName,
        FINT_FOREIGN_osFnameDirEqual,
        FINT_FOREIGN_osSubdir,
        FINT_FOREIGN_osSubdirLength,
        FINT_FOREIGN_osFnameNParts,
        FINT_FOREIGN_osFnameParse,
        FINT_FOREIGN_osFnameParseSize,
        FINT_FOREIGN_osFnameUnparse,
        FINT_FOREIGN_osFnameUnparseSize,
        FINT_FOREIGN_osFnameTempSeed,
        FINT_FOREIGN_osFnameTempDir,
        FINT_FOREIGN_osIsInteractive,
        FINT_FOREIGN_osFileRemove,
        FINT_FOREIGN_osFileRename,
        FINT_FOREIGN_osFileIsThere,
        FINT_FOREIGN_osFileHash,
        FINT_FOREIGN_osFileSize,
        FINT_FOREIGN_osDirIsThere,
        FINT_FOREIGN_osDirSwap,
        FINT_FOREIGN_osIncludePath,
        FINT_FOREIGN_osLibraryPath,
        FINT_FOREIGN_osExecutePath,
        FINT_FOREIGN_osPathLength,
        FINT_FOREIGN_osPathParse,

        FINT_FOREIGN_gcTimer,
        FINT_FOREIGN_fiRaiseException,
        FINT_FOREIGN_osAllocShow,
        FINT_FOREIGN_osAlloc,
        FINT_FOREIGN_osFree,
        FINT_FOREIGN_osMemMap,

#if EDIT_1_0_n1_06
        FINT_FOREIGN_fiNewExportTable,
        FINT_FOREIGN_fiAddToExportTable,
        FINT_FOREIGN_fiFreeExportTable,
#endif

        FINT_FOREIGN_END
};

typedef struct {
        String             string;
        enum fintForeignTag     funct;
        bool                    isConst;
} fintForeign;

#define         DECL_FOREIGN(x)         { Enstring(x), Abut(FINT_FOREIGN_,x), false }
#define         DECL_FOREIGN_ALIAS(name, tag) { name, Abut(FINT_FOREIGN_,tag), false }
#define         DECL_FOREIGN_CONST(x)   { Enstring(x), Abut(FINT_FOREIGN_,x), true }



extern TForm    typeInferAs(Stab, AbSyn, TForm);

/**************************************************************************
 *
 * Globals
 *
 *************************************************************************/

local List<FintUnit> fintUnitList;
local bool      fintInitialized = false;
/* The collector's explicit root registry does not promise TLS discovery.
 * Registration is process-global in the current single-collector runtime;
 * Stage 4D.1 intentionally does not make registration concurrent. */
local bool      fintThreadStateRooted = false;
local unsigned  unitId;         /* id number, unique for each unit. */
local FintUnit  unit;           /* current unit */
local FintUnit  mainUnit;

/* Legacy interpreter closures still store a ProgInfo pointer directly. Only
 * accept that representation when pointer identity matches a ProgInfo owned
 * by a loaded FintUnit; arbitrary FiProg pointers are rejected explicitly. */
static bool
fintKnownProgInfo(ProgInfo candidate)
{
        return fintLoadedPrograms.find(candidate) != fintLoadedPrograms.end();
}

/* The interpreter's lexical records are normally left to the store
 * collector.  Tail replacement can release a noncaptured local level
 * immediately, which matters in builds whose selected store layer has no
 * collection implementation.  Conservatively retain it if any procedure in
 * this FOAM unit can address this format as an enclosing lexical level. */
static bool
fintProgCapturesLocalEnv(ProgInfo owner)
{
        if (!owner || owner->usesOwnEnv || !progInfoUnit(owner) ||
            !progInfoDEnv(owner) || !progInfoDEnvsCount(owner))
                return true;
        FintUnit ownerUnit = progInfoUnit(owner);
        UByte    localFormat = progInfoDEnv(owner)[0];
        for (int i = 0; i < fintUnitConstsCount(ownerUnit); ++i) {
                if (fintUnitConsts(ownerUnit)[i].type != FOAM_Prog)
                        continue;
                ProgInfo nested = fintUnitConstValues(ownerUnit)[i].progInfo;
                if (!nested || nested == owner)
                        continue;
                for (int level = 1; level < progInfoDEnvsCount(nested); ++level)
                        if (progInfoDEnv(nested)[level] == localFormat)
                                return true;
        }
        return false;
}

/* A closure whose FiProg is not interpreter-owned and is not a legacy
 * interpreter ProgInfo is only eligible here when it advertises the new
 * uniform entry. Raw/foreign and old compiled closures have no such entry. */
static bool
fintCompiledUniformClosure(FiClos clos)
{
        if (!clos || !clos->prog || fintClosureEntry(clos) != NULL)
                return false;
        if (fintKnownProgInfo((ProgInfo) clos->prog))
                return false;
        return clos->prog->fcall != (FiFun) 0;
}

struct mainInfo {
        int globsSize;
        int constsSize;
        int fluidsSize;
        int lexLevelsSize;

} mainInfo;

local Buffer    evalBuf;

local UByte     * tape;         /* interpreted string */
local FiProgPos ip;
local DataObj   headStack;      /* first stack allocated */
local DataObj   stack;          /* current stack */
local DataObj   sp;             /* First free cell on the top of the stack. */
local DataObj   bp;             /* Bottom of the current frame; refers to a
                                 * dataObj containing the old bp.
                                 */
local DataObj   locValues;      /* local values in the current stack frame */
local DataObj   fluidValues;    /* fluid values in the current stack frame */
local FiEnv     lexEnv;         /* current lexical environment */
local DataObj   lev0;           /* lexEnv->level, used to speed up lex(0,n) */
local ProgInfo  prog;           /* progInfo for the current program */
local FiProgPos * labels;
local DataObj   stackBase;
local int       labelFmt;
local void      stackEnsure(size_t);
local DataObj   stackNew(size_t);
local MutString fintGetn(Length);

/* Copies made on the C stack precede any segmented-stack or activation
 * allocation. Move them into the callee's scanned stack, then skip the
 * already executed entry capture. No pointer outlives its activation. */
static void
fintInstallDataInput(const FiWord *input)
{
        if (prog->dataInputCount < 0)
                return;
        size_t  bytes = size_t(prog->dataInputCount) * 2 * sizeof(FiWord);
        DataObj slots;
        stackAlloc(slots,
                   (bytes + sizeof(union dataObj) - 1) / sizeof(union dataObj));
        if (bytes)
                memcpy(slots, input, bytes);
        locValues[prog->dataInputLocal].fiArr = (FiArr) slots;
        ip = prog->dataInputBody;
}

/* Decode just the explicit entry-effect prefix; no execution at AO loading.
 * Ordinary programs have no such prefix and retain their existing path. */
static void
fintReadDataInput(ProgInfo owner)
{
        FiProgPos saved = ip;
        int       tag, fmt, argc, index, op, count;
        owner->dataInputCount = -1;
        fintGetTagFmtArgc(tag, fmt, argc);
        if (tag != FOAM_Seq || !argc)
                goto done;
        fintGetTagFmtArgc(tag, fmt, argc);
        if (tag != FOAM_Set)
                goto done;
        fintGetTagFmtArgc(tag, fmt, argc);
        if (tag != FOAM_Loc)
                goto done;
        fintGetInt(fmt, index);
        fintGetTagFmtArgc(tag, fmt, argc);
        if (tag != FOAM_BCall || argc != 3)
                goto done;
        fintGetHInt(op);
        if (op + FOAM_BVAL_START != FOAM_BVal_DataBufferCapture)
                goto done;
        fintGetTagFmtArgc(tag, fmt, argc);
        if (tag != FOAM_Par)
                goto done;
        fintGetInt(fmt, op);
        if (op != 0)
                goto done;
        fintGetTagFmtArgc(tag, fmt, argc);
        if (tag != FOAM_SInt)
                goto done;
        fintGetSInt(count);
        if (count < 0 || count > INT_MAX / 2 || owner->parsCount != 3 ||
            owner->fmtPar[0].type != FOAM_Word ||
            owner->fmtPar[1].type != FOAM_Word ||
            owner->fmtPar[2].type != FOAM_Word || index < 0 ||
            index >= owner->locsCount || owner->fmtLoc[index].type != FOAM_Arr)
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           "invalid DataType entry capture");
        owner->dataInputCount = count;
        owner->dataInputLocal = index;
        owner->dataInputBody = ip;
done:
        ip = saved;
}

static void
fintReleaseActivationEnv(ProgInfo owner)
{
        FiEnv activation = lexEnv;
        if (!activation || fintProgCapturesLocalEnv(owner))
                return;
        /* Non-fluid, noncaptured activations use the interpreter's
         * segmented stack. stackFrameFree reclaims their level and link. */
        if (progInfoDFluidsCount(owner) == 0)
                return;
        if (activation->level)
                stoFree(activation->level);
        stoFree(activation);
}

/* Keep noncaptured interpreter activation storage in the segmented FOAM
 * stack. These slots are collector-scanned with the interpreter stack and
 * are reclaimed by stackFrameFree; only environments whose lexical level can
 * escape retain canonical typed storage in the FOAM heap. */
static void
fintMakeActivationEnv(ProgInfo owner, FiEnv parent, FiClos closure,
                      FiEnv *envOut, DataObj *levelOut)
{
        UByte  denv = progInfoDEnv(owner)[0];
        int    n = fintUnitLexsCount(progInfoUnit(owner), denv);
        size_t bytes = fintUnitFmtSize(progInfoUnit(owner), denv);
        struct fintClosureEntry *entry = fintClosureEntry(closure);
        bool                     captured;
        /* A FOAM unit may have made a legacy interpreter closure before the
         * mixed-mode bridge was activated. Promote that stable closure once
         * while the option is enabled so it can own the cached empty lexical
         * link below. Keeping the identity object and replacing only its
         * entry/environment preserves first-class references to the closure. */
        if (!entry && closure && (optIsMustTailWanted() || fintBridgeEnabled) &&
            (ProgInfo) closure->prog == owner && fintKnownProgInfo(owner)) {
                closure->env = parent;
                closure->prog = fintInterpreterProgramFor(owner);
                entry = fintClosureEntry(closure);
        }
        if (entry && entry->prog == owner) {
                if (!entry->activationClassified) {
                        entry->activationCaptured =
                                fintProgCapturesLocalEnv(owner);
                        entry->activationClassified = true;
                }
                captured = entry->activationCaptured;
        }
        else
                captured = fintProgCapturesLocalEnv(owner);
        /* Cache only an unobservable empty link. Env 0 can expose activation
         * identity or mutable EInfo even when the level has no lexical fields. */
        if (n == 0 && !owner->usesOwnEnv) {
                if (entry && entry->prog == owner && closure->env == parent) {
                        if (!entry->emptyActivationEnv ||
                            entry->emptyActivationEnv->next != parent) {
                                entry->emptyActivationEnv =
                                        (FiEnv) fintAlloc(struct _FiEnv, 1);
                                entry->emptyActivationEnv->level = NULL;
                                entry->emptyActivationEnv->next = parent;
                                entry->emptyActivationEnv->info = 0;
                        }
                        *levelOut = NULL;
                        *envOut = entry->emptyActivationEnv;
                        return;
                }
        }
        if (captured) {
                *levelOut = n ? (DataObj) stoAlloc(OB_Other, bytes) : NULL;
                *envOut = (FiEnv) fintAlloc(struct _FiEnv, 1);
                (*envOut)->level = (Ptr) *levelOut;
                (*envOut)->next = parent;
                (*envOut)->info = 0;
                return;
        }
        if (n) {
                stackAlloc(*levelOut, (bytes + sizeof(union dataObj) - 1) /
                                              sizeof(union dataObj));
        }
        else
                *levelOut = NULL;
        DataObj slots;
        int     nslots =
                (int) ((sizeof(struct _FiEnv) + sizeof(union dataObj) - 1) /
                       sizeof(union dataObj));
        stackAlloc(slots, nslots);
        *envOut = (FiEnv) slots;
        (*envOut)->level = (Ptr) *levelOut;
        (*envOut)->next = parent;
        (*envOut)->info = 0;
}

/* Opt-in acceptance instrumentation. Numeric addresses measure native-stack
 * span without subtracting unrelated C++ pointers. Walk FOAM frame links rather
 * than maintaining a depth counter that longjmp could leave stale. Counters
 * aggregate over nested/suspended interpreter contexts: restoring a caller's
 * execution registers must not erase work performed by its callee. */
static bool          fintTailStatsEnabled;
static unsigned long fintTailTransfers, fintTailMaxFrames;
static uintptr_t     fintTailStackLow, fintTailStackHigh;

static void
fintTailSample(const void *marker)
{
        uintptr_t address = (uintptr_t) marker;
        if (!fintTailStackLow || address < fintTailStackLow)
                fintTailStackLow = address;
        if (address > fintTailStackHigh)
                fintTailStackHigh = address;
        unsigned long depth = 0;
        for (DataObj frame = bp; frame && frame != headStack;
             frame = frame[0].ptr)
                ++depth;
        if (depth > fintTailMaxFrames)
                fintTailMaxFrames = depth;
}

fintForeign     fintForeignTable [] = {
        DECL_FOREIGN(fiFluidCell),
        DECL_FOREIGN(fputs),
        DECL_FOREIGN(fputss),
        DECL_FOREIGN(fgetss),
        DECL_FOREIGN(isatty),
        DECL_FOREIGN(fileno),
        DECL_FOREIGN(stdinFile),
        DECL_FOREIGN(stdoutFile),
        DECL_FOREIGN(stderrFile),
        DECL_FOREIGN(formatSInt),
        DECL_FOREIGN(formatBInt),
        DECL_FOREIGN(formatSFloat),
        DECL_FOREIGN(formatDFloat),
        DECL_FOREIGN(fiGetDebugVar),
        DECL_FOREIGN(fiSetDebugVar),
        DECL_FOREIGN(fiGetDebugger),
        DECL_FOREIGN(fiSetDebugger),

        DECL_FOREIGN(fputc),
        DECL_FOREIGN_ALIAS("fiFputc", fputc),
        DECL_FOREIGN_ALIAS("fiFputs", fputs),
        DECL_FOREIGN(fgets),
        DECL_FOREIGN(fiPowf),
        DECL_FOREIGN(fiSystemVoid),
        DECL_FOREIGN(sqrt),
        DECL_FOREIGN(pow),
        DECL_FOREIGN(log),
        DECL_FOREIGN(log10),
        DECL_FOREIGN(exp),
        DECL_FOREIGN(sin),
        DECL_FOREIGN(cos),
        DECL_FOREIGN(tan),
        DECL_FOREIGN(sinh),
        DECL_FOREIGN(cosh),
        DECL_FOREIGN(tanh),
        DECL_FOREIGN(asin),
        DECL_FOREIGN(acos),
        DECL_FOREIGN(atan),
        DECL_FOREIGN(atan2),
        DECL_FOREIGN(fopen),
        DECL_FOREIGN_ALIAS("fiFopen", fopen),
        DECL_FOREIGN(fclose),
        DECL_FOREIGN_ALIAS("fiFclose", fclose),
        DECL_FOREIGN(fflush),
        DECL_FOREIGN(fiFflush),
        DECL_FOREIGN(fgetc),
        DECL_FOREIGN_ALIAS("fiFgetc", fgetc),
        DECL_FOREIGN_ALIAS("fiFgets", fgets),
        DECL_FOREIGN(fseek),
        DECL_FOREIGN_ALIAS("fiFseek", fseek),
        DECL_FOREIGN(ftell),
        DECL_FOREIGN_ALIAS("fiFtell", ftell),
        DECL_FOREIGN(mainArgc),
        DECL_FOREIGN(mainArgv),
        DECL_FOREIGN(strLength),
        DECL_FOREIGN(fiStrHash),
        /* recent stuff 1.1.9d */
        DECL_FOREIGN(fiDoubleHexPrintToString),
        DECL_FOREIGN(fiInitialiseFpu),
        DECL_FOREIGN(fiIeeeGetRoundingMode),
        DECL_FOREIGN(fiIeeeSetRoundingMode),
        DECL_FOREIGN(fiIeeeGetEnabledExceptions),
        DECL_FOREIGN(fiIeeeSetEnabledExceptions),
        DECL_FOREIGN(fiIeeeGetExceptionStatus),
        DECL_FOREIGN(fiIeeeSetExceptionStatus),

        DECL_FOREIGN(fiDFloMantissa),
        DECL_FOREIGN(fiDFloExponent),
        DECL_FOREIGN(fiSFloMantissa),
        DECL_FOREIGN(fiSFloExponent),
        /* Operating System Interface */
        DECL_FOREIGN(osRun),
        DECL_FOREIGN(osRunConcurrent),
        DECL_FOREIGN(osRunQuoteArg),
        DECL_FOREIGN(osCpuTime),
        DECL_FOREIGN(osDate),
        DECL_FOREIGN(osGetEnv),
        DECL_FOREIGN(osPutEnv),
        DECL_FOREIGN(osPutEnvIsKept),
        DECL_FOREIGN_CONST(osIoRdMode),
        DECL_FOREIGN_CONST(osIoWrMode),
        DECL_FOREIGN_CONST(osIoApMode),
        DECL_FOREIGN_CONST(osIoRbMode),
        DECL_FOREIGN_CONST(osIoWbMode),
        DECL_FOREIGN_CONST(osIoAbMode),
        DECL_FOREIGN_CONST(osIoRubMode),
        DECL_FOREIGN_CONST(osIoWubMode),
        DECL_FOREIGN_CONST(osIoAubMode),
        DECL_FOREIGN_CONST(osObjectFileType),
        DECL_FOREIGN_CONST(osExecFileType),
        DECL_FOREIGN(osCurDirName),
        DECL_FOREIGN(osTmpDirName),
        DECL_FOREIGN(osFnameDirEqual),
        DECL_FOREIGN(osSubdir),
        DECL_FOREIGN(osSubdirLength),
        DECL_FOREIGN_CONST(osFnameNParts),
        DECL_FOREIGN(osFnameParse),
        DECL_FOREIGN(osFnameParseSize),
        DECL_FOREIGN(osFnameUnparse),
        DECL_FOREIGN(osFnameUnparseSize),
        DECL_FOREIGN(osFnameTempSeed),
        DECL_FOREIGN(osFnameTempDir),
        DECL_FOREIGN(osIsInteractive),
        DECL_FOREIGN(osFileRemove),
        DECL_FOREIGN(osFileRename),
        DECL_FOREIGN(osFileIsThere),
        DECL_FOREIGN(osFileHash),
        DECL_FOREIGN(osFileSize),
        DECL_FOREIGN(osDirIsThere),
        DECL_FOREIGN(osDirSwap),
        DECL_FOREIGN(osIncludePath),
        DECL_FOREIGN(osLibraryPath),
        DECL_FOREIGN(osExecutePath),
        DECL_FOREIGN(osPathLength),
        DECL_FOREIGN(osPathParse),
        /* Gc timer */
        DECL_FOREIGN(gcTimer),
        DECL_FOREIGN(fiRaiseException),
        DECL_FOREIGN(osAllocShow),
        DECL_FOREIGN(osAlloc),
        DECL_FOREIGN(osFree),
        DECL_FOREIGN(osMemMap),

#if EDIT_1_0_n1_06
        /* Runtime hashcode checks */
        DECL_FOREIGN(fiNewExportTable),
        DECL_FOREIGN(fiAddToExportTable),
        DECL_FOREIGN(fiFreeExportTable),
#endif

        {NULL, FINT_FOREIGN_END}        /* TERMINATE TABLE */
};

/**************************************************************************
 * Debugging globals
 *************************************************************************/

bool    fintDebug = false;
bool    fintLinkDebug = false;
bool    fintStoDebug = false;
bool    fintExceptDebug = false;

local long      instrCounter = 0;

/**************************************************************************
 * Globals shared with Aldor
 *************************************************************************/

bool            fintVerbose = true; /* Valid only with interactive Aldor */
bool            fintHistory = false; /* Valid only with interactive Aldor */

UShort  intStepNo = 0;     /* current step in the interpreter */

/**************************************************************************
 *
 *************************************************************************/

local bool      fintTimings = true; /* Display timings in loop mode? */
local bool      fintConfirm = true;
local long      fintMsgLimit = ABPP_UNCLIPPED;    /* Default no msg limit */
local long      fintExntraceMode = 0;    /* Default: no trace */

/**************************************************************************
 *
 * Local functions prototype
 *
 *************************************************************************/

local void      loadUnitFrLib           (Lib);
local bool      loadOtherUnits          (void);
local void      unloadOtherUnits        (void);
local bool      loadMainUnit            (Foam);
local void      loadUnit                (MutString, Buffer);

local void      readDefs                (FintUnit);
local void      readDef                 (FintUnit);

local void      unitFree                (FintUnit);
local Fmt       fmtAlloc                (int);
local void      fmtFree                 (Fmt);
local void      fmtGlobalsFree          (FintUnit);
local void      fmtConstantsFree        (FintUnit);
local void      fmtFluidsFree           (FintUnit);
local void      lexLevelsFree           (FintUnit);
local void      fintLoadLexLevels       (FintUnit, int);
local ShDataObj shDataObjAdd            (AInt, MutString, int, int, FintUnit);
local ShDataObj shDataObjFind           (AInt, MutString, int);
local void      shDataObjFree           (ShDataObj);
local void      stackChain              (size_t);


local dataType  fintStmt                (DataObj, FintTailCall * = NULL, FiProgPos = std::numeric_limits<FiProgPos>::max());
local bool      fintPrepareTailCall     (FintTailCall *, int = emptyFormatSlot);
local void      fintStageExceptionalTailCall(FintTailCall *);
local bool      fintEnterTailCall       (const FintTailCall *);
local void      fintEnterFluidEnv     (FiEnv, int);
local enum FintExitKind fintRunTailChain(DataObj, FiDynamicScope, FintInterpreterExit *);
/* A nonnegative format belongs to this expression, not to nested operands.
 * MFmt supplies the complete result tuple even for a scalar-tagged CCall. */
local dataType  fintEval                (DataObj, int = -1, const FintDataInput * = NULL);
// B41.5: structural indices consume integer values, not a union's SInt slot
// regardless of the operand's actual carrier. Keep legacy inputs unchanged.
static void fintEvalIndex(DataObj result)
{
        dataType type = fintEval(result);
        if (type >= FOAM_Bits1 && type <= FOAM_Bits128) {
                FiBits128 bits = fintBitsGet(result, type);
                if (bits.hi || bits.lo > std::uint64_t(std::numeric_limits<FiSInt>::max()))
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg, "fixed-Bits index exceeds interpreter index range");
                result->fiSInt = FiSInt(bits.lo);
        }
        else if (type != FOAM_SInt && type != FOAM_Word && type != FOAM_Nil)
                comsgFatal(NULL, ALDOR_E_ExplicitMsg, "non-integer FOAM index carrier");
}
local dataType  fintGetReference        (Ref);
local void      fintSetMFmt             (DataObj, DataObj);

local int       fintReadFmt             (Fmt *, int * = NULL);
local void      fintLoadGlobalsFmt      (FintUnit);
local void      fintLoadConstantsFmt    (FintUnit);
local void      fintLoadFluidsFmt       (FintUnit);
local void      fintLoadLexLevels       (FintUnit, int);

local void      skipProg                (FiProgPos *, int, UByte *, bool * = NULL);
local SFloat    fintRdSFloat            (void);
local DFloat    fintRdDFloat            (void);
local MutString    fintRdChars             (int cc);
local MutString    fintGetn                (Length n);
local void      fintPushFluids          (int);

local AbSyn     fintWrapHistory         (AbSyn, int);
local AbSyn     fintWrapVerbose         (AbSyn);

extern void     fintSoftAssert          (char *, char *, int);
extern void     fintHardAssert          (char *, char *, int);

local bool      fintExecMainUnit        (void);

local void      fintGetInitInterpTime   (void);
local void      fintGetEndInterpTime    (void);

local dataType  fintDoCall0     (DataObj clos, DataObj);
local dataType  fintDoCall1     (DataObj clos, DataObj, DataObj);
local dataType  fintDoCall      (DataObj clos, DataObj, int, ...);
local dataType  fintDoCallN     (DataObj clos, DataObj, int, DataObj *, FintInterpreterExit * = NULL, const FiWord * = NULL);

      void      fintWhere(int level);
      void      fintCheckCallStack(void);
local void *    fintSaveState(void);
local void      fintRestoreState(void *);
/**************************************************************************
 * :: fintInit()
 * :: fintFini()
 *************************************************************************/

/* Initializes data structures.
 * Must be called before using any other fint function
 */
void
fintInit(void)
{
        if (!fintThreadStateRooted) {
                stoRootRegion((void *) &fiThreadState,
                              (void *) (&fiThreadState + 1));
                fintThreadStateRooted = true;
        }
        if (!fintInitialized) {
                fiRegisterStateFns(fintSaveState, fintRestoreState);
                fiExceptionHandler = &fintRaiseException;
                fiInitialiseFpu();
        }
        fintInitialized = true;
        if (!fintHasInterpreterClosures)
                fintUnitList = listNil<FintUnit>;

        fiThreadState.interpreterContext = NULL;

        headStack = stackNew(STACK_SIZE);

        fintTailStatsEnabled = osGetEnv("ALDOR_FINT_TAIL_STATS") != NULL;
        fintTailTransfers = fintTailMaxFrames = 0;
        fintTailStackLow = fintTailStackHigh = 0;

        stack = headStack;
        bp = headStack;
        sp = headStack + STACK_METADATA;
        ip = 0;

        /* create a progInfo so that it can process (Clos (Env 0) ...) when
         * reads defs
         */
        prog = (ProgInfo) fintAlloc(struct progInfo, 1);
        progInfoDEnv(prog) = (UByte *) fintAlloc(UByte, 1);
        *progInfoDEnv(prog) = POS_LEX_FMT;   /* null format */

        evalBuf = Buffer::create();

        /* *********** mainUnit *********** */

        mainUnit = (FintUnit) fintAlloc(fintUnit,1);

        fintUnitId(mainUnit) = unitId++;
        fintUnitTape(mainUnit) = evalBuf.bytes();
        fintUnitName(mainUnit) = "main";
        fintUnitBuffer(mainUnit) = evalBuf;
}

/* Frees all the allocated data structures.
 * Must be called after the last fint() call
 */
void
fintFini(void)
{
        List<FintUnit>    ul = fintUnitList;
        FintUnit        u;

        /* fintFree(progInfoDEnv(prog));
           fintFree(prog);
         */

        if (!fintHasInterpreterClosures) {
                for (; ul; ul = cdr(ul)) {
                        u = car(ul);
                        unitFree(u);
                }

                evalBuf.free();
                unloadOtherUnits();
                fintLoadedPrograms.clear();
        }
        /* Closures have no finalizer hook. Retain interpreted units and tapes
         * when one escapes so its ProgInfo and executable bytes stay live. */
        fiThreadState.interpreterContext = NULL;
}

local void
fintChainedStackFree(DataObj st)
{
        while (st) {
                DataObj next = stackNext(st);
                fintFree(st);
                st = next;
        }
}

/* Called before running the garbage collector.
 * Cleans the stack to improve the effectiveness of the garbage coll.
 * Also deletes all the added supplementary stacks
 */
local void
fintFreeJunk(void)
{
        DataObj         p = headStack + STACK_METADATA;

        while (p < headStack + stackCapacity(headStack)) {
                p->fiWord = (FiWord) 0;
                p = (DataObj) (((FiWord *) p) + 1);
        }

        fintChainedStackFree(stackNext(headStack));
        stackNext(headStack) = 0;   /* unchain added stacks */

        return;
}

/*****************************************************************************
 *
 * :: Units loading
 *
 ****************************************************************************/


local List<Lib>           libUsedList = 0;
local List<Lib>           libDoneList = 0;

/* Check if a the library corresponding to "name" has been already loaded.
 * If not, push this library in libUsedList, i.e. the list of libraries that
 * must be loaded.
 * NOTE that "name" come from globals with protocol `FOAM_Proto_Init'.
 * NOTE that a library must be loaded exactly once.
 */
local void
lazyLibGet(String name)
{
        Lib             lib;

        fintLinkDEBUG((void)fprintf(dbOut,"LazyGet of %s...\n", name));

        if (name[0] == '-' && name[1] == 0) return;

        if (strEqual(name, "runtime")) {
                Archive ar = arFrString("libfoam.al");
                lib = ar ? symeLibrary(car(arGetLibrarySymes(ar))) : NULL;
        }
        else {
                MutString aoFile = strConcat(name, ".ao");
                lib = libFrString(aoFile);
                strFree(aoFile);
        }

        if (lib == NULL)
                throw FintAbort{};

        if (!lib->intLoaded) {
                libUsedList = listCons<Lib>(lib, libUsedList);
                lib->intLoaded = true;
        }
}

/*****************************************************************************
 *
 ****************************************************************************/


/* Read recursively all the library used */
local bool
loadOtherUnits(void)
{
        Lib     lib0;

        while (libUsedList) {
                lib0 = car(libUsedList);
                libUsedList = listFreeCons<Lib>(libUsedList);
                libDoneList = listCons<Lib>(lib0, libDoneList);
                loadUnitFrLib(lib0);
        }

        return false;
}

local void
unloadOtherUnits(void)
{
        Lib     lib0;

        while (libDoneList) {
                lib0 = car(libDoneList);
                libDoneList = listFreeCons<Lib>(libDoneList);
                libClose(lib0);
        }
}

/*
   Called for each call of fint.
 */
local bool
loadMainUnit(Foam foam)
{
        int             tag, fmt, argc, i, j, n;
        Buffer          buf;
        FintUnit        progUnit;
        FiProgPos       constPos;

        progUnit = (FintUnit) fintAlloc(fintUnit, 1);
        fintUnitBuffer(progUnit) = Buffer::create();
        fintUnitId(progUnit) = unitId++;
        fintUnitName(progUnit) = "top-level";

        unit = progUnit;

        fintUnitList = listCons<FintUnit>(progUnit, fintUnitList);

        evalBuf.start();

        (void)foamToBuffer(evalBuf, foamUnitFormats(foam)); /* Reads ddecl */

        tape = evalBuf.bytes();
        ip = 0;

        fintGetTagFmtArgc(tag, fmt, argc);
        hardAssert(tag == FOAM_DFmt);

        fintLoadGlobalsFmt(mainUnit);
        fintLoadConstantsFmt(mainUnit);
        fintLoadFluidsFmt(mainUnit);
        fintLoadLexLevels(mainUnit, argc);

        /* Copy shared structures in progUnit */

        fintUnitGlobs(progUnit) = fintUnitGlobs(mainUnit);
        fintUnitConsts(progUnit) = fintUnitConsts(mainUnit);
        fintUnitFluids(progUnit) = fintUnitFluids(mainUnit);
        fintUnitLexLevels(progUnit) = fintUnitLexLevels(mainUnit);

        fintUnitGlobsCount(progUnit) = fintUnitGlobsCount(mainUnit);
        fintUnitConstsCount(progUnit) = fintUnitConstsCount(mainUnit);
        fintUnitFluidsCount(progUnit) = fintUnitFluidsCount(mainUnit);
        fintUnitLexLevelsCount(progUnit) = fintUnitLexLevelsCount(mainUnit);

        fintUnitGlobValues(progUnit) = fintUnitGlobValues(mainUnit);
        fintUnitConstValues(progUnit) = fintUnitConstValues(mainUnit);

        /******** Reads (Const 0) in mainUnit *********/

        evalBuf.start();

        (void)foamToBuffer(evalBuf, foamArgv(foam->foamUnit.defs)[0].code);

        tape = evalBuf.bytes();
        ip = 0;

        readDef(mainUnit);

        /******** Reads (Const 1..n) in progUnit *********/

        n = fintUnitConstsCount(mainUnit);
        buf = fintUnitBuffer(progUnit);
        constPos = 0;
        j = 1;

        for (i = 1; j < n; i++) {
                Foam  foam0 = foamArgv(foam->foamUnit.defs)[i].code;
                if (foamTag(foam0->foamGen.argv[0].code) != FOAM_Const)
                        continue;
                (void)foamToBuffer(buf, foam0);
                j++;

                tape = buf.bytes();  /* here, because may change */
                ip = constPos;
                constPos = buf.position();
                readDef(progUnit);
        }

        fintUnitTape(mainUnit) = evalBuf.bytes();
        fintUnitTape(progUnit) = fintUnitBuffer(progUnit).bytes();

        return false;
}


local void
loadUnitFrLib(Lib lib)
{
        MutString          name;
        Buffer          buf;

        name = libToStringShort(lib);

        fintLinkDEBUG(
            (void)fprintf(dbOut,
                    "----------------- Loading unit %s -----------------\n",
                    name););

        hardAssert(lib);

        buf = libGetUnitBuffer(lib);

        tape = buf.bytes();
        ip = 0;

        loadUnit(name, buf);
}


/* Load a new unit from tape
 */
local void
loadUnit(MutString name, Buffer buf)
{
        int             tag, fmt, argc;

        fintGetTagFmtArgc(tag, fmt, argc);

        hardAssert(tag == FOAM_Unit && argc == 2);

        /* allocates fintUnit */
        unit = (FintUnit) fintAlloc(fintUnit,1);
        fintUnitList = listCons<FintUnit>(unit, fintUnitList);

        fintUnitId(unit) = unitId++;
        fintUnitTape(unit) = tape;
        fintUnitBuffer(unit) = buf;
        fintUnitName(unit) = strCopy(name);

        fintGetTagFmtArgc(tag, fmt, argc);
        hardAssert(tag == FOAM_DFmt);

        fintLoadGlobalsFmt(unit);
        fintLoadConstantsFmt(unit);
        fintLoadFluidsFmt(unit);
        fintLoadLexLevels(unit, argc);

        readDefs(unit);
}


local void
readDefs(FintUnit unit)
{
        int tag, fmt, argc;
        int j;

        fintGetTagFmtArgc(tag, fmt, argc);
        hardAssert(tag == FOAM_DDef);

        for (j = 0; j < argc; j++)
                readDef(unit);
}

local void
readDef(FintUnit unit)
{
        int             tag, fmt, argc, num = 0;
        DataObj         ref;
        union dataObj   expr;
        dataType        type;
        FiProgPos       oldIp;

        fintGetTagFmtArgc(tag, fmt, argc);
        hardAssert(tag == FOAM_Def && argc == 2);

        oldIp = ip;

        fintGetTagFmt(tag, fmt);

        if (tag == FOAM_Const) {
                fintGetInt(fmt, num);
                hardAssert(num < fintUnitConstsCount(unit));
        }

        if (tag == FOAM_Const && constType(num) == FOAM_Prog) {
                int             nLabels, n;
                ProgInfo        p;
                FiProgPos       * pLabels;
                UByte           * labelRefs;

                p = (ProgInfo) stoAlloc(OB_Other, sizeof(struct progInfo));
                progInfoName(p) = constId(num);
                constValue(num).progInfo = p;
                progInfoUnit(p) = unit;
                fintLoadedPrograms.insert(p);

                fintGetTagFmtArgc(tag, fmt, argc);
                hardAssert(tag == FOAM_Prog);

                fintGetInt(int0, progInfoSize(p));              /* prog size */
                fintGetInt(int0 , progInfoNLabels(p));          /* max label */
                nLabels = progInfoNLabels(p);
                if (nLabels < 0)
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   strPrintf("invalid FOAM Prog label count %d", nLabels));

                labelFmt = FOAM_FORMAT_FOR(nLabels);
                progInfoLabelFmt(p) = labelFmt;
                p->_progInfo = 0;
                p->bridge = NULL;
                p->usesOwnEnv = false;

                if (nLabels)
                        progInfoLabels(p) = (FiProgPos *)
                              stoAlloc(OB_Other,sizeof(FiProgPos) * nLabels);
                else
                        progInfoLabels(p) = (FiProgPos *) NULL;

                fintGetByte(progInfoRetType(p));        /* return type */
                fintGetInt(fmt, progInfoMValFmt(p));

                fintGetSInt(progInfoBMask(p));          /* bit mask */
                fintGetSInt(n);                         /* skip size */
                fintGetSInt(n);                         /* skip time */
                fintGetSInt(n);                         /* skip auxbits */

                /* reads par. fmt */
                progInfoParsCount(p) = fintReadFmt(&progInfoFmtPar(p));

                /* reads locs. fmt */
                progInfoLocsCount(p) = fintReadFmt(&progInfoFmtLoc(p));

                /* DFluid */

                fintGetTagFmtArgc(tag, fmt, argc);
                hardAssert(tag == FOAM_DFluid);

                if (argc) {
                        UByte * b;

                        b = (UByte *) fintAlloc(UByte, argc);
                        for (n = 0; n < argc; n++)
                                fintGetInt(fmt, b[n]);

                        progInfoDFluid(p) = b;
                }
                else
                        progInfoDFluid(p) = NULL;

                progInfoDFluidsCount(p) = (UByte) argc;

                /* DEnv */

                fintGetTagFmtArgc(tag, fmt, argc);
                hardAssert(tag == FOAM_DEnv);

                if (argc) {
                        UByte * b;

                        b = (UByte *) fintAlloc(UByte, argc);
                        for (n = 0; n < argc; n++)
                                fintGetInt(fmt, b[n]);

                        progInfoDEnv(p) = b;
                }
                else
                        progInfoDEnv(p) = NULL;

                progInfoDEnvsCount(p) = (UByte) argc;

                pLabels = progInfoLabels(p);
                labelRefs = nLabels ? (UByte *) fintAlloc(UByte, nLabels) : NULL;
                for (n = 0; n < nLabels; ++n) {
                        pLabels[n] = std::numeric_limits<FiProgPos>::max();
                        labelRefs[n] = 0;
                }

                progInfoSeq(p) = ip;
                fintReadDataInput(p);
                skipProg(pLabels, nLabels, labelRefs, &p->usesOwnEnv);
                for (n = 0; n < nLabels; ++n)
                        if (labelRefs[n] &&
                            pLabels[n] == std::numeric_limits<FiProgPos>::max())
                                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   strPrintf("FOAM label reference %d has no definition (declared label range is [0, %d))",
                                             n, nLabels));
        }
        else {
                ip = oldIp;
                type = fintGetReference(&ref);
                // gen0GetGlobalDefs retains its legacy static floating
                // placeholder, Cast(SFlo/DFlo, Nil). Native C supplies zero
                // storage for this Def before the module initializer runs.
                // Handle only that static-global shape here, preserving both
                // default FOAM emission and general Cast semantics.
                if (tag == FOAM_Glo &&
                    (type == FOAM_SFlo || type == FOAM_DFlo)) {
                        FiProgPos rhsIp = ip;
                        int       rhsTag, rhsFmt, rhsArgc, castType;
                        fintGetTagFmtArgc(rhsTag, rhsFmt, rhsArgc);
                        if (rhsTag == FOAM_Cast) {
                                fintGetByte(castType);
                                fintGetTagFmtArgc(rhsTag, rhsFmt, rhsArgc);
                                if (castType == type && rhsTag == FOAM_Nil) {
                                        expr = {};
                                        if (type == FOAM_SFlo)
                                                expr.fiSFlo = 0.0;
                                        else
                                                expr.fiDFlo = 0.0;
                                        fintSet(type, ref, expr);
                                        return;
                                }
                        }
                        ip = rhsIp;
                }
                fintTypedEval(&expr, type);
                fintSet(type, ref, expr);
        }
}

/*****************************************************************************
 *
 * :: Foam Interpretation procedure
 *
 ****************************************************************************/

/* Prepare a direct CCall/OCall from the tape before releasing the caller's
 * parameters, locals, or environment. In particular, each operand may itself
 * invoke the interpreter. The saved arguments must outlive the old FOAM frame.
 */
local bool
fintPrepareTailCall(FintTailCall *call, int resultFmt)
{
        int tag, fmt, argc, i;
        FiProgPos start = ip;
        int savedFormat = fintCurrentFormat;
        union dataObj expr;
        dataType type;

        fintGetTagFmtArgc(tag, fmt, argc);
        bool tupleResult = resultFmt != 0 && resultFmt != emptyFormatSlot;
        if (tag == FOAM_MFmt) {
                tupleResult = true;
                fintGetInt(fmt, resultFmt);
                fintGetTagFmtArgc(tag, fmt, argc);
        }
        while (tag == FOAM_NonAssoc)
                fintGetTagFmtArgc(tag, fmt, argc);
        call->dataInput = {NULL, 0, 0};
        if (tag == FOAM_BCall) {
                int selector;
                fintGetHInt(selector);
                hardAssert(selector+FOAM_BVAL_START==FOAM_BVal_DataCall);
                union dataObj mode, count;
                fintTypedEval(&mode,FOAM_Word);
                fintTypedEval(&count,FOAM_SInt);
                if (count.fiSInt < 0 || count.fiSInt > INT_MAX / 2)
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "invalid DataType call argument count");
                size_t  bytes = size_t(count.fiSInt) * 2 * sizeof(FiWord);
                FiWord *snapshot =
                        (FiWord *) alloca(std::max(size_t(1), bytes));
                memset(snapshot, 0, bytes);
                fiDataBufferCapture(snapshot, mode.fiWord, count.fiSInt);
                DataObj slots;
                stackAlloc(slots, std::max(size_t(1), (bytes + fintDataSize -
                                                       1) / fintDataSize));
                if (bytes)
                        memcpy(slots, snapshot, bytes);
                call->dataInput = {
                        (FiWord *) slots, int(count.fiSInt),
                        mode.fiWord ? FiSInt(mode.fiWord)
                                    : std::max(FiSInt(0), count.fiSInt - 2)};
                do {
                        fintGetTagFmtArgc(tag, fmt, argc);
                } while (tag == FOAM_NonAssoc);
        }
        hardAssert(tag == FOAM_CCall || tag == FOAM_OCall);
        fintGetByte(call->returnType);
        /* Match ordinary dispatch: an explicit MFmt owns the full result
         * tuple, independently of the embedded scalar CCall tag. */
        if (tupleResult)
                call->returnType = FOAM_NOp;
        call->resultFmt = resultFmt;
        call->resultCount =
                call->returnType == FOAM_NOp
                        ? (resultFmt == 0 || resultFmt == emptyFormatSlot
                                   ? 0
                                   : fintUnitLexsCount(unit, resultFmt))
                        : 1;
        // B41.6a: equal-sized scalar carriers can still require a return
        // conversion (for example Bool into an Aldor Boolean's Word). Such
        // a valid ordinary call is not an eligible physical tail transfer.
        // Decline before evaluating any operand; preserve arity/tuple errors.
        if (call->resultCount == 1 && fintUniformResultCount(prog) == 1 &&
            call->returnType != FOAM_NOp && progInfoRetType(prog) != FOAM_NOp &&
            fintUniformCarrierType(call->returnType) &&
            fintUniformCarrierType(progInfoRetType(prog)) &&
            !fintUniformSameCarrier(progInfoRetType(prog), call->returnType)) {
                ip = start;
                fintCurrentFormat = savedFormat;
                return false;
        }
        if ((call->returnType == FOAM_NOp &&
             !fintUniformResultFormat(unit, resultFmt, call->resultCount)) ||
            (call->returnType != FOAM_NOp &&
             !fintUniformCarrierType(call->returnType)) ||
            !fintUniformResultContractMatches(
                    prog, fintUniformResultCount(prog), unit, resultFmt,
                    call->resultCount, call->returnType)) {
                (void) fprintf(
                        stderr,
                        "unsupported interpreted tail call: result contract mismatch\n");
                abort();
        }
        call->kind = FINT_EXIT_INTERPRETED_TAIL;
        call->closure = NULL;
        if (tag == FOAM_CCall) {
                type = fintEval(&expr);
                hardAssert((type == FOAM_Clos || type == FOAM_Word) &&
                           expr.fiClos != (FiClos) 0);
                call->closure = expr.fiClos;
                call->env = expr.fiClos->env;
                if (fintClosureEntry(expr.fiClos) ||
                    fintKnownProgInfo((ProgInfo) expr.fiClos->prog)) {
                        call->callee = fintClosureProgInfo(expr.fiClos);
                        call->env = fintClosureLexEnv(expr.fiClos);
                }
                else if (call->dataInput.words ||
                         ((optIsMustTailWanted() || fintBridgeEnabled) &&
                          fintCompiledUniformClosure(expr.fiClos))) {
                        if ((call->returnType != FOAM_NOp &&
                             !fintUniformCarrierType(call->returnType)) ||
                            call->resultCount != fintUniformResultCount(prog)) {
                                (void) fprintf(
                                        stderr,
                                        "unsupported interpreted-to-compiled tail call: result contract mismatch\n");
                                abort();
                        }
                        call->kind = FINT_EXIT_COMPILED_TAIL;
                }
                else {
                        (void) fprintf(
                                stderr,
                                "unsupported interpreted closure target: no uniform compiled entry\n");
                        abort();
                }
                argc -= 2;
        }
        else {
                fintTypedEval(&expr, FOAM_Prog);
                call->callee = expr.progInfo;
                fintTypedEval(&expr, FOAM_Env);
                call->env = expr.fiEnv;
                argc -= 3;
        }

        hardAssert(argc >= 0);
        call->argc = argc;
        call->stagedExceptional = false;
        call->args = argc <= FI_GENERIC_ABI_N + FI_GENERIC_TRANSFER_WORDS
                             ? call->localArgs
                             : NULL;
        call->argTypes = argc <= FI_GENERIC_ABI_N + FI_GENERIC_TRANSFER_WORDS
                                 ? call->localArgTypes
                                 : NULL;
        if (argc > FI_GENERIC_ABI_N + FI_GENERIC_TRANSFER_WORDS) {
                stackAlloc(call->args, argc);
                stackAlloc(call->argTypeStorage, argc);
                call->argTypes = (int *) call->argTypeStorage;
        }
        for (i = 0; i < argc; ++i) {
                type = fintEval(&expr);
                if (call->kind == FINT_EXIT_COMPILED_TAIL &&
                    !fintUniformCarrierType(type)) {
                        (void) fprintf(
                                stderr,
                                "unsupported interpreted-to-compiled tail call: non-word argument\n");
                        abort();
                }
                call->argTypes[i] = type;
                fintSet(type, call->args + i, expr);
        }
        fintCurrentFormat = savedFormat;
        return true;
}

/* Look through the new call-purpose annotation without evaluating operands.
 * Inlined annotations whose call has been lifted are ordinary expressions. */
static bool
fintDataCallShape(FiProgPos start)
{
        FiProgPos saved = ip;
        ip = start;
        int tag, fmt, argc, selector;
        do {
                fintGetTagFmtArgc(tag, fmt, argc);
        } while (tag == FOAM_NonAssoc);
        bool found=false;
        if (tag == FOAM_BCall && argc == 4) {
                fintGetHInt(selector);
                if (selector + FOAM_BVAL_START == FOAM_BVal_DataCall) {
                        skipProg(NULL, -1, NULL);
                        skipProg(NULL, -1, NULL);
                        do {
                                fintGetTagFmtArgc(tag, fmt, argc);
                        } while (tag == FOAM_NonAssoc);
                        found = tag == FOAM_CCall || tag == FOAM_OCall;
                }
        }
        ip = saved;
        return found;
}

/* Exceptional tail arguments are first evaluated into the live interpreter
 * segmented stack. Once evaluation is complete, stage them in the reusable
 * thread buffer before eliminating that activation. This avoids per-transfer
 * allocation; the bridge or next interpreter activation consumes the staged
 * values before any reentrant operation. */
local void
fintStageExceptionalTailCall(FintTailCall *call)
{
        unsigned long extra;
        if (call->argc <= FI_GENERIC_ABI_N + FI_GENERIC_TRANSFER_WORDS ||
            call->stagedExceptional)
                return;
        extra = (unsigned long) (call->argc - FI_GENERIC_ABI_N);
        fiMustTailPrepareExtraBuffer(
                std::max(extra, (unsigned long) (call->resultCount > 0
                                                         ? call->resultCount - 1
                                                         : 0)));
        for (int i = 0; i < FI_GENERIC_ABI_N; ++i)
                call->physical[i] =
                        i < call->argc ? fintUniformWordValue(call->argTypes[i],
                                                              call->args[i])
                                       : 0;
        for (int i = FI_GENERIC_ABI_N; i < call->argc; ++i)
                fiThreadState.exceptionalBuffer[i - FI_GENERIC_ABI_N] =
                        fintUniformWordValue(call->argTypes[i], call->args[i]);
        call->stagedExceptional = true;
}

/* Execute statements. Normal result is the type returned by FOAM_Return;
 * FINT_TAIL_TRANSFER indicates that the prepared call replaces this frame.
 */
local dataType
fintStmt(DataObj retDataObj, FintTailCall *tail, FiProgPos stop)
{
        int             fmt, tag, argc;
        int             n;
        union dataObj   expr;
        FiProgPos       stmtPos;
        dataType        myType;
 readEvalLoop:
        if (ip == stop) return FOAM_NOp;

        fintStoDEBUG(stoAudit(););
#ifndef NDEBUG
        if (instrCounter++ == instrBreak) {
                /* stoAudit()*/;        /* SET BREAKPOINT HERE */
                fintDebug = true;
        }
#endif


        if (fintTailStatsEnabled)
                fintTailSample(&expr);

        stmtPos = ip;

        fintGetTagFmt(tag, fmt);

        fintDEBUG((void)fprintf(dbOut, ">> %s (<%s> in [%s])\n", foamInfo(tag).str, prog->name, prog->unit->name););

        switch (tag) {
        case FOAM_Def:
        case FOAM_Set: {
                DataObj         ref;
                dataType        type;
                FiProgPos       lhsStart = ip;
                int             lhsTag, lhsFmt, lhsArgc;
                fintGetTagFmtArgc(lhsTag, lhsFmt, lhsArgc);
                if (lhsTag == FOAM_Values) {
                        ref = (DataObj) alloca(
                                (size_t) (lhsArgc ? lhsArgc : 1) *
                                sizeof(union dataObj));
                        for (int i = 0; i < lhsArgc; ++i)
                                (void) fintGetReference(((Ref) ref) + i);
                        type = FOAM_NOp;
                }
                else {
                        ip = lhsStart;
                        type = fintGetReference(&ref);
                }
                FiProgPos lhsEnd = ip;
                FiProgPos rhsStart = ip;

                /* Recognize Aldor's exact tuple-return lowering. The
                 * adjacent Return must return the same serialized Values
                 * node, so no conversion or post-call work is skipped. */
                if (tail && (optIsMustTailWanted() || fintBridgeEnabled) &&
                    type == FOAM_NOp) {
                        int rhsTag, rhsFmt, rhsArgc, resultFmt = emptyFormatSlot;
                        int nextTag, nextFmt, nextArgc;
                        FiProgPos returnValuesStart, returnValuesEnd;
                        bool isCall = false;
                        fintGetTagFmtArgc(rhsTag, rhsFmt, rhsArgc);
                        if (rhsTag == FOAM_MFmt) {
                                fintGetInt(rhsFmt, resultFmt);
                                fintGetTagFmtArgc(rhsTag, rhsFmt, rhsArgc);
                        }
                        while (rhsTag == FOAM_NonAssoc)
                                fintGetTagFmtArgc(rhsTag, rhsFmt, rhsArgc);
                        isCall = rhsTag == FOAM_CCall || rhsTag == FOAM_OCall;
                        ip = rhsStart;
                        skipProg(NULL, -1, NULL);
                        fintGetTagFmtArgc(nextTag, nextFmt, nextArgc);
                        if (isCall && nextTag == FOAM_Return) {
                                returnValuesStart = ip;
                                skipProg(NULL, -1, NULL);
                                returnValuesEnd = ip;
                                if (lhsEnd - lhsStart == returnValuesEnd - returnValuesStart &&
                                    memcmp(tape + lhsStart, tape + returnValuesStart,
                                           (size_t)(lhsEnd - lhsStart)) == 0) {
                                        ip = rhsStart;
                                        if (fintPrepareTailCall(tail, resultFmt))
                                                return FINT_TAIL_TRANSFER;
                                }
                        }
                }
                ip = rhsStart;
                (void)fintEval(&expr);

                fintSet(type, ref, expr);
                break;
        }
        case FOAM_Loose: {
                /* Neutralise a pointer */
                DataObj         loc;
                dataType        type;

                type = fintGetReference(&loc);
                switch ((int)type) {
                   case FOAM_SFlo : expr.fiSFlo = 0.0;break;
                   case FOAM_DFlo : expr.fiDFlo = 0.0;break;
                   default        : expr.fiSInt = 0;break;
                }

                fintSet(type, loc, expr);
                break;
        }
        case FOAM_Free:
                (void)fintEval(&expr);
                fintFree0(expr.fiPtr);
                break;

        case FOAM_Goto:
                fintGetInt(labelFmt, n);
                ip = labels[n];
                fintDEBUG((void)fprintf(dbOut, "(Goto %d)\n", n););
                break;

        case FOAM_If: {
                dataType        type;
                type = fintEval(&expr);
                hardAssert(type == FOAM_Word || type == FOAM_Bool);
                fintGetInt(labelFmt, n);

                if ((type == FOAM_Word ? expr.fiWord : expr.fiBool)) {
                        ip = labels[n];
                        fintDEBUG((void)fprintf(dbOut, "(if causes jump to label %d)\n", n));
                }
                break;
        }
        case FOAM_Protect: {
                DataObj destination;
                dataType destinationType = fintGetReference(&destination);
                FiProgPos bodyStart = ip;
                skipProg(NULL, -1, NULL);
                FiProgPos afterStart = ip;
                skipProg(NULL, -1, NULL);
                FiProgPos end = ip;
                int savedFormat = fintCurrentFormat;
                fiDeclareNewState(state);
                if (!fiSaveStateKind(state, FI_DYN_PROTECT)) {
                        FiDynamicScope scope = state->dynamicScope;
                        union dataObj value = {};
                        ip = bodyStart;
                        (void)fintEval(&value);
                        /* Capture every result before cleanup can reuse call
                         * transport or reenter either execution engine. */
                        fintSet(destinationType, destination, value);
                        if (destinationType == FOAM_NOp) fintFree(destination);
                        fiRestoreProtectState0(state);
                        fiDynamicScopeRunFinalizer(scope);
                        ip = afterStart;
                        (void)fintStmt(&value, NULL, end);
                }
                else {
                        FiDynamicScope scope = state->dynamicScope;
                        union dataObj ignored = {};
                        if (destinationType == FOAM_NOp) fintFree(destination);
                        fiRestoreProtectState0(state);
                        fiDynamicScopeRunFinalizer(scope);
                        ip = afterStart;
                        (void)fintStmt(&ignored, NULL, end);
                        fiUnwind(state->target, state->value);
                }
                fintCurrentFormat = savedFormat;
                ip = end;
                break;
        }
        case FOAM_Return: {
                /* A structural identity must not hide a tuple producer from
                 * the procedure's declared physical result format.  Check
                 * before evaluating it, including when called via MFmt. */
                FiProgPos resultStart = ip;
                int resultTag, resultFmt, resultArgc;
                fintGetTagFmtArgc(resultTag, resultFmt, resultArgc);
                while (resultTag == FOAM_NonAssoc)
                        fintGetTagFmtArgc(resultTag, resultFmt, resultArgc);
                if (resultTag == FOAM_BCall) {
                        unsigned selector;
                        fintGetHInt(selector);
                        FoamOpInfo info{};
                        if (selector >= FOAM_BVAL_LIMIT && foamOpInfo(selector, info)
                            && info.resultCount() > 1) {
                                int physical = progInfoMValFmt(prog);
                                if (physical <= 0 || physical >= fintUnitLexLevelsCount(unit)
                                    || fintUnitLexsCount(unit, physical) != int(info.resultCount()))
                                        comsgFatal(
                                                NULL, ALDOR_E_ExplicitMsg,
                                                "scalar operation result format mismatch");
                                for (unsigned i = 0; i < info.resultCount(); ++i)
                                        if (fmtType0(physical, i) != info.result(i).type)
                                                comsgFatal(
                                                        NULL,
                                                        ALDOR_E_ExplicitMsg,
                                                        "scalar operation result format mismatch");
                        }
                }
                ip = resultStart;
                if (tail && (optIsMustTailWanted() || fintBridgeEnabled)) {
                        FiProgPos savedIp = ip;
                        int callTag, callFmt;
                        fintGetTagFmt(callTag, callFmt);
                        ip = savedIp;
                        int resultFmt = emptyFormatSlot;
                        if (callTag == FOAM_MFmt) {
                                fintGetInt(callFmt, resultFmt);
                                fintGetTagFmt(callTag, callFmt);
                                while (callTag == FOAM_NonAssoc)
                                        fintGetTagFmt(callTag, callFmt);
                        }
                        if (callTag == FOAM_CCall || callTag == FOAM_OCall || fintDataCallShape(savedIp)) {
                                ip = savedIp;
                                if (fintPrepareTailCall(tail, resultFmt))
                                        return FINT_TAIL_TRANSFER;
                                ip = savedIp;
                        }
                }
                myType = fintEval(retDataObj);
                /* MFmt wraps a tuple value at the uniform-call boundary.
                 * Normalize that known wrapper only; a direct Values tuple
                 * already occupies the union's ptr member. */
                if ((optIsMustTailWanted() || fintBridgeEnabled) &&
                    myType == FOAM_NOp && resultTag == FOAM_MFmt &&
                    retDataObj->mFmt)
                        retDataObj->ptr = retDataObj->mFmt->values;
                fintDEBUG((void)fprintf(dbOut, "returning from %s in %s\n", prog->name, prog->unit->name));
                return myType;   /* Normal exit for a stmt sequence */
        }

        case FOAM_Seq:   /* Ignore... */
                fintGetInt(fmt,argc);
                break;

        case FOAM_Select: {
                int i;

                fintGetInt(fmt,argc);   /* Get the arity */
                fintEvalIndex(&expr);

                fintGetInt(labelFmt, n);

                /*
                 * Bug? What happens if expr.fiSInt >= argc? It looks
                 * as though we keep reading the tape interpreting the
                 * bytes as labels even if we run out of labels.
                 */
                for (i = 0; i < expr.fiSInt; i++)
                        fintGetInt(labelFmt, n);

                fintDEBUG({
                        if (i >= argc)
                                (void)fprintf(dbOut, "Select: read too many labels\n");
                });
                ip = labels[n];

                break;
        }
        case FOAM_Throw: {
                union dataObj target = {}, expr;
                (void)fintEval(&target);
                fintTypedEval(&expr, FOAM_Word);

                if (fintExntraceMode == 2) {
                  /* Stack trace sent to stderr */
                  FILE *oldDbOut = dbOut;
                  dbOut = osStderr;
                  fprintf(dbOut, "Aldor interpreter: exception raised (may be caught), backtrace:\n");
                  fintWhere(FINT_BACKTRACE_CUTOFF);
                  fprintf(dbOut, "\n");
                  dbOut = oldDbOut;
                };

                fiUnwind(target.fiWord, expr.fiWord);
                bug("unwind returned");
                break;
        }
        case FOAM_NonAssoc:
        case FOAM_Lex: // A discarded lexical expression still has encoded operands.
        case FOAM_CCall:
        case FOAM_BCall:
        case FOAM_OCall:
        case FOAM_PCall:
        case FOAM_BVal:
        case FOAM_Cast:
        case FOAM_ANew:
        case FOAM_AElt: // Discarding a load still evaluates its typed operands.
        case FOAM_RNew:
        case FOAM_RRNew:
        case FOAM_RRFmt:
        case FOAM_TRNew:
        case FOAM_MFmt:
        case FOAM_Values:
        case FOAM_Catch:
        case FOAM_EEnsure:
                ip = stmtPos;
                (void)fintEval(&expr); /* we ignore the ret value */
                break;
        case FOAM_Label:
                fintGetInt(fmt, n);
                fintDEBUG((void)printf("(Label %d)\n", n));
                break;
        case FOAM_Nil:
        case FOAM_NOp:
        case FOAM_PopEnv: /* Advisory, as in the native and hosted backends. */
                break;
        default:
                fintWhere(int0);
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                    strPrintf("unsupported interpreter FOAM instruction %s in %s; normalized input required",
                              foamInfo(tag).str, prog->name));
        }

        goto readEvalLoop;
        return -1;
}

local dataType
fintEvalNewBuiltin(DataObj retDataObj, unsigned selector, int argc)
{
        union dataObj expr;
        FoamOpInfo info{};
        if(!foamOpInfo(selector,info) || argc!=int(info.argumentCount()+1)
           || info.support(FoamOpBackend::Interpreter)!=FoamOpSupport::Implemented)
                comsgFatal(NULL,ALDOR_E_ExplicitMsg,"unsupported scalar operation in interpreter backend");
        foamc_value  args[4]{};
        foamc_result result{};
        unsigned mathematicalArguments=info.argumentCount()-foamChainAnnotations(info);
        if(mathematicalArguments>std::size(args))
                comsgFatal(NULL,ALDOR_E_ExplicitMsg,"scalar interpreter argument capacity exceeded");
        for(unsigned i=0;i<info.argumentCount();++i) {
                int t=fintEval(&expr);
                if(t!=info.argument(i).type)
                        comsgFatal(NULL,ALDOR_E_ExplicitMsg,"scalar operation operand type mismatch");
                // The final hint is still evaluated/type-checked in order.
                // It is not mathematical data and needs no kernel storage.
                if(i>=mathematicalArguments)continue;
                if(t==FOAM_SFlo)args[i].f32=expr.fiSFlo;
                else if(t==FOAM_DFlo)args[i].f64=expr.fiDFlo;
                else if(t==FOAM_SInt)args[i].bits=foamc_make((uint64_t)expr.fiSInt,0);
                else args[i].bits=fintBitsGet(&expr,t);
        }
        foamc_status scalarStatus=foamcScalarEvaluate(FoamOp(selector),args,result);
        if(scalarStatus!=FOAMC_OK) {
                const char *reason=foamc_status_message(scalarStatus);
                if(!std::strcmp(info.name(),"Chain64_DivStep") && scalarStatus==FOAMC_BAD_ARGUMENT)
                        reason="FOAM-CHAIN64-DIVSTEP-PRECONDITION";
                comsgFatal(NULL,ALDOR_E_ExplicitMsg,reason);
        }
        if(info.resultCount()>1) {
                retDataObj->ptr=fintAlloc(union dataObj,info.resultCount());
                for(unsigned i=0;i<info.resultCount();++i)
                        fintBitsSet(&retDataObj->ptr[i],info.result(i).type,result.values[i].bits);
                return FOAM_NOp;
        }
        int t=info.result(0).type;
        if(t==FOAM_SFlo)retDataObj->fiSFlo=result.values[0].f32;
        else if(t==FOAM_DFlo)retDataObj->fiDFlo=result.values[0].f64;
        else if(t==FOAM_Word)retDataObj->fiWord=(FiWord)result.values[0].bits.lo;
        else if(t==FOAM_SInt)retDataObj->fiSInt=fiBitsToSInt(result.values[0].bits.lo);
        else fintBitsSet(retDataObj,t,result.values[0].bits);
        return t;

}

local dataType
fintEvalBCall(DataObj retDataObj, int argc)
{
        int             call;
        union dataObj   expr1, expr2, expr3, expr4, expr5, expr6;
        dataType        type, myType;

        fintGetHInt(call);
        call += FOAM_BVAL_START;
        if (call >= FOAM_BVAL_LIMIT)
                return fintEvalNewBuiltin(retDataObj, unsigned(call), argc);
        if (call == FOAM_BVal_ssaPhi)
                comsgFatal(
                        NULL, ALDOR_E_ExplicitMsg,
                        "optimizer-only builtin ssaPhi reached execution backend");
        /* Serialized procedures can execute without foamFrBuffer decoding. */
        if (call < FOAM_BVAL_START || call >= FOAM_BVAL_LIMIT)
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           strPrintf("unsupported FOAM operation selector %d",
                                     call));

        fintDEBUG((void)fprintf(dbOut,
                  "fintBCall: %s\n", foamBValInfo(call).str););

        switch (call) {

        case FOAM_BVal_DataCall: {
                fintTypedEval(&expr1,FOAM_Word);
                fintTypedEval(&expr2,FOAM_SInt);
                FiProgPos value = ip;
                int       tag, fmt, n;
                do {
                        fintGetTagFmtArgc(tag, fmt, n);
                } while (tag == FOAM_NonAssoc);
                ip = value;
                // Inlining can lift the call, leaving just its result here.
                if (tag != FOAM_CCall && tag != FOAM_OCall)
                        return fintEval(retDataObj);
                if (expr2.fiSInt < 0 || expr2.fiSInt > INT_MAX / 2)
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "invalid DataType call argument count");
                size_t  bytes = size_t(expr2.fiSInt) * 2 * sizeof(FiWord);
                FiWord *snapshot =
                        (FiWord *) alloca(std::max(size_t(1), bytes));
                memset(snapshot, 0, bytes);
                fiDataBufferCapture(snapshot, expr1.fiWord, expr2.fiSInt);
                FintDataInput input = {
                        snapshot, int(expr2.fiSInt),
                        expr1.fiWord ? FiSInt(expr1.fiWord)
                                     : std::max(FiSInt(0), expr2.fiSInt - 2)};
                return fintEval(retDataObj, -1, &input);
        }

        case FOAM_BVal_BoxBits32: {
                fintTypedEval(&expr1, FOAM_Bits32);
                retDataObj->fiBits64 = FI_BOX_FN_BOX(Bits32)(expr1.fiBits32);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_BoxInt32: {
                fintTypedEval(&expr1, FOAM_Bits32);
                retDataObj->fiBits64 = FI_BOX_FN_BOX(Int32)(expr1.fiBits32);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_BoxFlo32: {
                fintTypedEval(&expr1, FOAM_SFlo);
                retDataObj->fiBits64 = FI_BOX_FN_BOX(Flo32)(expr1.fiSFlo);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_BoxBits128: {
                fintTypedEval(&expr1, FOAM_Bits128);
                retDataObj->fiBits64 = FI_BOX_FN_BOX(Bits128)(expr1.fiBits128);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_BoxRec: {
                fintTypedEval(&expr1, FOAM_Rec);
                retDataObj->fiBits64 =
                        FI_BOX_FN_BOX(Rec)((FiWord) (uintptr_t) expr1.fiRec);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_BoxArr: {
                fintTypedEval(&expr1, FOAM_Arr);
                retDataObj->fiBits64 =
                        (FiBox) FI_ARRBOX_FN(BoxArr)(expr1.fiArr);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_UnboxArr: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiArr =
                        FI_ARRBOX_FN(UnboxArr)((FiBox) expr1.fiBits64);
                myType = FOAM_Arr;
                break;
        }
        case FOAM_BVal_IsBoxArr: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiBool =
                        FI_ARRBOX_FN(IsBoxArr)((FiBox) expr1.fiBits64);
                myType = FOAM_Bool;
                break;
        }
        case FOAM_BVal_BoxHet: {
                fintTypedEval(&expr1, FOAM_RRec);
                retDataObj->fiBits64 = FI_HETBOX_FN(BoxHet)(expr1.fiPtr);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_UnboxHet: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiPtr =
                        FI_HETBOX_FN(UnboxHet)((FiBox) expr1.fiBits64);
                myType = FOAM_RRec;
                break;
        }
        case FOAM_BVal_IsBoxHet: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiBool =
                        FI_HETBOX_FN(IsBoxHet)((FiBox) expr1.fiBits64);
                myType = FOAM_Bool;
                break;
        }
        case FOAM_BVal_BoxGar: {
                fintTypedEval(&expr1, FOAM_TR);
                retDataObj->fiBits64 =
                        FI_GARBOX_FN(BoxGar)((FiWord) (uintptr_t) expr1.fiTR);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_UnboxGar: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiTR =
                        FI_GARBOX_FN(UnboxGar)((FiBox) expr1.fiBits64);
                myType = FOAM_TR;
                break;
        }
        case FOAM_BVal_IsBoxGar: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiBool =
                        FI_GARBOX_FN(IsBoxGar)((FiBox) expr1.fiBits64);
                myType = FOAM_Bool;
                break;
        }
        case FOAM_BVal_UnboxBits32:
        case FOAM_BVal_UnboxInt32: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiBits32 =
                        call == FOAM_BVal_UnboxBits32
                                ? FI_BOX_FN_UNBOX(Bits32)(expr1.fiBits64)
                                : FI_BOX_FN_UNBOX(Int32)(expr1.fiBits64);
                myType = FOAM_Bits32;
                break;
        }
        case FOAM_BVal_UnboxFlo32: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiSFlo = FI_BOX_FN_UNBOX(Flo32)(expr1.fiBits64);
                myType = FOAM_SFlo;
                break;
        }
        case FOAM_BVal_UnboxBits128: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiBits128 =
                        FI_BOX_FN_UNBOX(Bits128)(expr1.fiBits64);
                myType = FOAM_Bits128;
                break;
        }
        case FOAM_BVal_UnboxRec: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiRec = (FiRec) (uintptr_t) FI_BOX_FN_UNBOX(Rec)(
                        expr1.fiBits64);
                myType = FOAM_Rec;
                break;
        }
        case FOAM_BVal_BoxBits64:
        case FOAM_BVal_BoxInt64:
        case FOAM_BVal_BoxNat64: {
                fintTypedEval(&expr1, FOAM_Bits64);
                retDataObj->fiBits64 =
                        call == FOAM_BVal_BoxBits64
                                ? FI_BOX_FN_BOX(Bits64)(expr1.fiBits64)
                        : call == FOAM_BVal_BoxInt64
                                ? FI_BOX_FN_BOX(Int64)(expr1.fiBits64)
                                : FI_BOX_FN_BOX(Nat64)(expr1.fiBits64);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_BoxFlo64: {
                fintTypedEval(&expr1, FOAM_DFlo);
                retDataObj->fiBits64 = FI_BOX_FN_BOX(Flo64)(expr1.fiDFlo);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_UnboxBits64:
        case FOAM_BVal_UnboxInt64:
        case FOAM_BVal_UnboxNat64: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiBits64 =
                        call == FOAM_BVal_UnboxBits64
                                ? FI_BOX_FN_UNBOX(Bits64)(expr1.fiBits64)
                        : call == FOAM_BVal_UnboxInt64
                                ? FI_BOX_FN_UNBOX(Int64)(expr1.fiBits64)
                                : FI_BOX_FN_UNBOX(Nat64)(expr1.fiBits64);
                myType = FOAM_Bits64;
                break;
        }
        case FOAM_BVal_UnboxFlo64: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiDFlo = FI_BOX_FN_UNBOX(Flo64)(expr1.fiBits64);
                myType = FOAM_DFlo;
                break;
        }
        case FOAM_BVal_IsBoxBits64:
        case FOAM_BVal_IsBoxInt64:
        case FOAM_BVal_IsBoxNat64:
        case FOAM_BVal_IsBoxFlo64: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiBool =
                        call == FOAM_BVal_IsBoxBits64
                                ? FI_BOX_FN_IS(Bits64)(expr1.fiBits64)
                        : call == FOAM_BVal_IsBoxInt64
                                ? FI_BOX_FN_IS(Int64)(expr1.fiBits64)
                        : call == FOAM_BVal_IsBoxNat64
                                ? FI_BOX_FN_IS(Nat64)(expr1.fiBits64)
                                : FI_BOX_FN_IS(Flo64)(expr1.fiBits64);
                myType = FOAM_Bool;
                break;
        }
        case FOAM_BVal_Box32Bits64:
        case FOAM_BVal_Box32Int64:
        case FOAM_BVal_Box32Nat64: {
                fintTypedEval(&expr1, FOAM_Bits64);
                retDataObj->fiBits64 =
                        call == FOAM_BVal_Box32Bits64
                                ? FI_BOX_FN_BOX(Box32Bits64)(expr1.fiBits64)
                        : call == FOAM_BVal_Box32Int64
                                ? FI_BOX_FN_BOX(Box32Int64)(expr1.fiBits64)
                                : FI_BOX_FN_BOX(Box32Nat64)(expr1.fiBits64);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_Box32Flo64: {
                fintTypedEval(&expr1, FOAM_DFlo);
                retDataObj->fiBits64 = FI_BOX_FN_BOX(Box32Flo64)(expr1.fiDFlo);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_Box32Bits128:
        case FOAM_BVal_Box64Bits128: {
                fintTypedEval(&expr1, FOAM_Bits128);
                retDataObj->fiBits64 =
                        call == FOAM_BVal_Box32Bits128
                                ? FI_BOX_FN_BOX(Box32Bits128)(expr1.fiBits128)
                                : FI_BOX_FN_BOX(Box64Bits128)(expr1.fiBits128);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_Pair_New: {
                fintTypedEval(&expr1, FOAM_Box);
                fintTypedEval(&expr2, FOAM_Box);
                retDataObj->fiBits64 =
                        FI_PAIR_FN(Pair_New)(expr1.fiBits64, expr2.fiBits64);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_Pair_Car:
        case FOAM_BVal_Pair_Cdr: {
                fintTypedEval(&expr1, FOAM_Box);
                retDataObj->fiBits64 =
                        call == FOAM_BVal_Pair_Car
                                ? FI_PAIR_FN(Pair_Car)(expr1.fiBits64)
                                : FI_PAIR_FN(Pair_Cdr)(expr1.fiBits64);
                myType = FOAM_Box;
                break;
        }
        case FOAM_BVal_Pair_SetCar:
        case FOAM_BVal_Pair_SetCdr: {
                fintTypedEval(&expr1, FOAM_Box);
                fintTypedEval(&expr2, FOAM_Box);
                if (call == FOAM_BVal_Pair_SetCar)
                        FI_PAIR_FN(Pair_SetCar)(expr1.fiBits64, expr2.fiBits64);
                else
                        FI_PAIR_FN(Pair_SetCdr)(expr1.fiBits64, expr2.fiBits64);
                retDataObj->fiPtr = 0;
                myType = FOAM_NOp;
                break;
        }
        case FOAM_BVal_BoxPair:
        case FOAM_BVal_UnboxPair:
        case FOAM_BVal_IsBoxPair: {
                fintTypedEval(&expr1, FOAM_Box);
                if (call == FOAM_BVal_IsBoxPair) {
                        retDataObj->fiBool =
                                FI_PAIR_FN(IsBoxPair)(expr1.fiBits64);
                        myType = FOAM_Bool;
                }
                else {
                        retDataObj->fiBits64 =
                                call == FOAM_BVal_BoxPair
                                        ? FI_PAIR_FN(BoxPair)(expr1.fiBits64)
                                        : FI_PAIR_FN(UnboxPair)(expr1.fiBits64);
                        myType = FOAM_Box;
                }
                break;
        }
        case FOAM_BVal_IsBoxBits32:
        case FOAM_BVal_IsBoxInt32:
        case FOAM_BVal_IsBoxFlo32:
        case FOAM_BVal_IsBoxBits128:
        case FOAM_BVal_IsBoxRec: {
                fintTypedEval(&expr1, FOAM_Box);
                switch (call) {
                case FOAM_BVal_IsBoxBits32:
                        retDataObj->fiBool =
                                FI_BOX_FN_IS(Bits32)(expr1.fiBits64);
                        break;
                case FOAM_BVal_IsBoxInt32:
                        retDataObj->fiBool =
                                FI_BOX_FN_IS(Int32)(expr1.fiBits64);
                        break;
                case FOAM_BVal_IsBoxFlo32:
                        retDataObj->fiBool =
                                FI_BOX_FN_IS(Flo32)(expr1.fiBits64);
                        break;
                case FOAM_BVal_IsBoxBits128:
                        retDataObj->fiBool =
                                FI_BOX_FN_IS(Bits128)(expr1.fiBits64);
                        break;
                default:
                        retDataObj->fiBool = FI_BOX_FN_IS(Rec)(expr1.fiBits64);
                        break;
                }
                myType = FOAM_Bool;
                break;
        }

        /* -------------------- Operations on BOOLEAN ------------- */

        case FOAM_BVal_BoolFalse:
                retDataObj->fiBool = fiFalse;
                myType = FOAM_Bool;
                break;
        case FOAM_BVal_BoolTrue:
                retDataObj->fiBool = fiTrue;
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BoolNot:
                type = fintEval(&expr1);

                fintForceBoolToWord(expr1, type);

                retDataObj->fiBool = ((expr1.fiWord) ? (fiFalse) : (fiTrue));

                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BoolAnd:

                type = fintEval(&expr1);
                fintForceBoolToWord(expr1, type);

                type = fintEval(&expr2);
                fintForceBoolToWord(expr2, type);

                retDataObj->fiBool = ((expr1.fiWord && expr2.fiWord) ?
                                fiTrue :
                                fiFalse);

                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BoolOr:
                type = fintEval(&expr1);
                fintForceBoolToWord(expr1, type);

                type = fintEval(&expr2);
                fintForceBoolToWord(expr2, type);


                retDataObj->fiBool = ((expr1.fiWord || expr2.fiWord) ?
                               fiTrue :
                               fiFalse);

                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BoolEQ:
                type = fintEval(&expr1);
                fintForceBoolToWord(expr1, type);

                type = fintEval(&expr2);
                fintForceBoolToWord(expr2, type);


                retDataObj->fiBool = ((expr1.fiWord == expr2.fiWord) ?
                               fiTrue :
                               fiFalse);

                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BoolNE:
                type = fintEval(&expr1);
                fintForceBoolToWord(expr1, type);

                type = fintEval(&expr2);
                fintForceBoolToWord(expr2, type);


                retDataObj->fiBool = ((expr1.fiWord != expr2.fiWord) ?
                               fiTrue :
                               fiFalse);

                myType = FOAM_Bool;
                break;

        /* -------------------- Operations on CHAR ------------- */
        case FOAM_BVal_CharSpace:
                retDataObj->fiChar = ' ';
                myType = FOAM_Char;
                break;

        case FOAM_BVal_CharNewline:
                retDataObj->fiChar = '\n';
                myType = FOAM_Char;
                break;


        case FOAM_BVal_CharTab:
                retDataObj->fiChar = '\t';
                myType = FOAM_Char;
                break;

        case FOAM_BVal_CharMax:
                retDataObj->fiChar = fiCharMax();
                myType = FOAM_Char;
                break;

        case FOAM_BVal_CharMin:
                retDataObj->fiChar = fiCharMin();
                myType = FOAM_Char;
                break;

        case FOAM_BVal_CharIsDigit:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (FiBool) (isdigit(expr1.fiChar) != 0);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_CharIsLetter:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (FiBool) (isalpha(expr1.fiChar) != 0);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_CharEQ:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiChar == expr2.fiChar);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_CharNE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiChar != expr2.fiChar);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_CharLT:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiChar < expr2.fiChar);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_CharLE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiChar <= expr2.fiChar);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_CharLower:
                (void)fintEval(&expr1);
                retDataObj->fiChar = fiCharLower(expr1.fiChar);
                myType = FOAM_Char;
                break;

        case FOAM_BVal_CharUpper:
                (void)fintEval(&expr1);
                retDataObj->fiChar = fiCharUpper(expr1.fiChar);
                myType = FOAM_Char;
                break;

        case FOAM_BVal_CharOrd:
                (void)fintEval(&expr1);
                retDataObj->fiSInt = (FiSInt) (expr1.fiChar);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_CharNum:
                (void)fintEval(&expr1);
                retDataObj->fiChar = (FiChar) (expr1.fiSInt);
                myType = FOAM_Char;
                break;

        /* -------------------- Rounding Values ------------- */

        case FOAM_BVal_RoundNearest:
                retDataObj->fiSInt = fiRoundNearest();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_RoundZero:
                retDataObj->fiSInt = fiRoundZero();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_RoundUp:
                retDataObj->fiSInt = fiRoundUp();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_RoundDown:
                retDataObj->fiSInt = fiRoundDown();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_RoundDontCare:
                retDataObj->fiSInt = fiRoundDontCare();
                myType = FOAM_SInt;
                break;

        /* -------------------- Operations on SFLO ------------- */

        case FOAM_BVal_SFlo0:
                retDataObj->fiSFlo = (FiSFlo) 0;
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFlo1:
                retDataObj->fiSFlo = (FiSFlo) 1;
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloMax:
                retDataObj->fiSFlo = fiSFloMax();
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloMin:
                retDataObj->fiSFlo = fiSFloMin();
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloEpsilon:
                retDataObj->fiSFlo = fiSFloEpsilon();
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloIsZero:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiSFlo ? fiFalse : fiTrue);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SFloIsNeg:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiSFlo < 0 ? fiTrue : fiFalse);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SFloIsPos:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiSFlo > 0 ? fiTrue : fiFalse);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SFloEQ:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiSFlo == expr2.fiSFlo);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SFloNE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiSFlo != expr2.fiSFlo);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SFloLT:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiSFlo < expr2.fiSFlo);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SFloLE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiSFlo <= expr2.fiSFlo);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SFloNegate:
                (void)fintEval(&expr1);
                retDataObj->fiSFlo = -expr1.fiSFlo;
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloPrev:
                (void)fintEval(&expr1);
                retDataObj->fiSFlo = fiSFloPrev(expr1.fiSFlo);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloNext:
                (void)fintEval(&expr1);
                retDataObj->fiSFlo = fiSFloNext(expr1.fiSFlo);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSFlo = (expr1.fiSFlo + expr2.fiSFlo);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloMinus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSFlo = (expr1.fiSFlo - expr2.fiSFlo);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloTimes:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSFlo = (expr1.fiSFlo * expr2.fiSFlo);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloTimesPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                retDataObj->fiSFlo = fiSFloTimesPlus(expr1.fiSFlo,
                                                     expr2.fiSFlo,
                                                     expr3.fiSFlo);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloDivide:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSFlo = (expr1.fiSFlo / expr2.fiSFlo);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloTruncate:
                (void)fintEval(&expr1);
                retDataObj->fiBInt = fiSFloTruncate(expr1.fiSFlo);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_SFloFraction:
                (void)fintEval(&expr1);
                retDataObj->fiSFlo = fiSFloFraction(expr1.fiSFlo);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloRound:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiSFloRound(expr1.fiSFlo, expr2.fiSInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_SFloRPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiSFlo = fiSFloRPlus(expr1.fiSFlo,expr2.fiSFlo,
                                                 expr3.fiSInt);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloRMinus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiSFlo = fiSFloRMinus(expr1.fiSFlo,expr2.fiSFlo,
                                                 expr3.fiSInt);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloRTimes:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiSFlo = fiSFloRTimes(expr1.fiSFlo,expr2.fiSFlo,
                                                  expr3.fiSInt);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloRTimesPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                (void)fintEval(&expr4);

                retDataObj->fiSFlo = fiSFloRTimesPlus(expr1.fiSFlo,
                                                      expr2.fiSFlo,
                                                      expr3.fiSFlo,
                                                      expr4.fiSInt);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloRDivide:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiSFlo = fiSFloRDivide(expr1.fiSFlo,expr2.fiSFlo,
                                                   expr3.fiSInt);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SFloDissemble:

                retDataObj->ptr = fintAlloc(union dataObj, 3);

                (void)fintEval(&expr1);

                fiSFloDissemble((FiSFlo)expr1.fiSFlo,
                                (FiBool *) & (retDataObj->ptr[0].fiBool),
                                (FiSInt *) & (retDataObj->ptr[1].fiSInt),
                                (FiWord *) & (retDataObj->ptr[2].fiWord));

                myType = FOAM_NOp;
                break;

        case FOAM_BVal_SFloAssemble:

                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiSFlo = fiSFloAssemble((FiBool)expr1.fiBool,
                                                    expr2.fiSInt,
                                                    expr3.fiWord);

                myType = FOAM_SFlo;
                break;

        /* -------------------- Operations on DFLO ------------- */

        case FOAM_BVal_DFlo0:
                retDataObj->fiDFlo = (FiDFlo) 0;
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFlo1:
                retDataObj->fiDFlo = (FiDFlo) 1;
                myType = FOAM_DFlo;
                break;


        case FOAM_BVal_DFloMax:
                retDataObj->fiDFlo = fiDFloMax();
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloMin:
                retDataObj->fiDFlo = fiDFloMin();
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloEpsilon:
                retDataObj->fiDFlo = fiDFloEpsilon();
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloIsZero:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiDFlo ? fiFalse : fiTrue);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_DFloIsNeg:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiDFlo < 0 ? fiTrue : fiFalse);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_DFloIsPos:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiDFlo > 0 ? fiTrue : fiFalse);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_DFloEQ:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiDFlo == expr2.fiDFlo);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_DFloNE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiDFlo != expr2.fiDFlo);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_DFloLT:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiDFlo < expr2.fiDFlo);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_DFloLE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiDFlo <= expr2.fiDFlo);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_DFloNegate:
                (void)fintEval(&expr1);
                retDataObj->fiDFlo = -expr1.fiDFlo;
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloPrev:
                (void)fintEval(&expr1);
                retDataObj->fiDFlo = fiDFloPrev(expr1.fiDFlo);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloNext:
                (void)fintEval(&expr1);
                retDataObj->fiDFlo = fiDFloNext(expr1.fiDFlo);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiDFlo = (expr1.fiDFlo + expr2.fiDFlo);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloMinus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiDFlo = (expr1.fiDFlo - expr2.fiDFlo);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloTimes:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiDFlo = (expr1.fiDFlo * expr2.fiDFlo);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloTimesPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                retDataObj->fiDFlo = fiDFloTimesPlus(expr1.fiDFlo,
                                                     expr2.fiDFlo,
                                                     expr3.fiDFlo);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloDivide:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiDFlo = (expr1.fiDFlo / expr2.fiDFlo);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloTruncate:
                (void)fintEval(&expr1);
                retDataObj->fiBInt = fiDFloTruncate(expr1.fiDFlo);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_DFloFraction:
                (void)fintEval(&expr1);
                retDataObj->fiDFlo = fiDFloFraction(expr1.fiDFlo);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloRound:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiDFloRound(expr1.fiDFlo, expr2.fiSInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_DFloRPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiDFlo = fiDFloRPlus(expr1.fiDFlo,expr2.fiDFlo,
                                                 expr3.fiSInt);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloRMinus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiDFlo = fiDFloRMinus(expr1.fiDFlo,expr2.fiDFlo,
                                                 expr3.fiSInt);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloRTimes:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiDFlo = fiDFloRTimes(expr1.fiDFlo,expr2.fiDFlo,
                                                  expr3.fiSInt);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloRDivide:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiDFlo = fiDFloRDivide(expr1.fiDFlo,expr2.fiDFlo,
                                                   expr3.fiSInt);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloRTimesPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                (void)fintEval(&expr4);

                retDataObj->fiDFlo = fiDFloRTimesPlus(expr1.fiDFlo,
                                                      expr2.fiDFlo,
                                                      expr3.fiDFlo,
                                                      expr4.fiSInt);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloDissemble:

                retDataObj->ptr = fintAlloc(union dataObj, 4);

                (void)fintEval(&expr1);

                fiDFloDissemble((FiDFlo)expr1.fiDFlo,
                                (FiBool *) & (retDataObj->ptr[0].fiBool),
                                (FiSInt *) & (retDataObj->ptr[1].fiSInt),
                                (FiWord *) & (retDataObj->ptr[2].fiWord),
                                (FiWord *) & (retDataObj->ptr[3].fiWord));

                myType = FOAM_NOp;
                break;

        case FOAM_BVal_DFloAssemble:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                (void)fintEval(&expr4);

                retDataObj->fiDFlo = fiDFloAssemble((FiBool)expr1.fiBool,
                                                    expr2.fiSInt,
                                                    expr3.fiWord,
                                                    expr4.fiWord);
                myType = FOAM_DFlo;
                break;

        /* -------------------- Operations on BYTE ------------- */

        case FOAM_BVal_Byte0:
                retDataObj->fiByte = (FiByte) 0;
                myType = FOAM_Byte;
                break;

        case FOAM_BVal_Byte1:
                retDataObj->fiByte = (FiByte) 1;
                myType = FOAM_Byte;
                break;

        case FOAM_BVal_ByteMax:
                retDataObj->fiByte = fiByteMax();
                myType = FOAM_Byte;
                break;

        case FOAM_BVal_ByteMin:
                retDataObj->fiByte = fiByteMin();
                myType = FOAM_Byte;
                break;

        /* -------------------- Operations on WORD ------------- */

        case FOAM_BVal_WordTimesDouble:
                retDataObj->ptr = fintAlloc(union dataObj, 2);

                (void)fintEval(&expr1);
                (void)fintEval(&expr2);

                fiWordTimesDouble(expr1.fiWord, expr2.fiWord,
                                 &expr3.fiWord,&expr4.fiWord);

                retDataObj->ptr[0].fiWord = expr3.fiWord;
                retDataObj->ptr[1].fiWord = expr4.fiWord;

                myType = FOAM_NOp;
                break;

        case FOAM_BVal_WordDivideDouble:
                retDataObj->ptr = fintAlloc(union dataObj, 3);

                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                fiWordDivideDouble(expr1.fiWord, expr2.fiWord, expr3.fiWord,
                                  &expr4.fiWord,&expr5.fiWord,&expr6.fiWord);

                retDataObj->ptr[0].fiWord = expr4.fiWord;
                retDataObj->ptr[1].fiWord = expr5.fiWord;
                retDataObj->ptr[2].fiWord = expr6.fiWord;

                myType = FOAM_NOp;
                break;

        case FOAM_BVal_WordPlusStep:
                retDataObj->ptr = fintAlloc(union dataObj, 2);

                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                fiWordPlusStep(expr1.fiWord, expr2.fiWord, expr3.fiWord,
                              &expr4.fiWord,&expr5.fiWord);

                retDataObj->ptr[0].fiWord = expr4.fiWord;
                retDataObj->ptr[1].fiWord = expr5.fiWord;

                myType = FOAM_NOp;
                break;

        case FOAM_BVal_WordTimesStep:
                retDataObj->ptr = fintAlloc(union dataObj, 2);

                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                (void)fintEval(&expr4);

                fiWordTimesStep(expr1.fiWord, expr2.fiWord, expr3.fiWord,
                                expr4.fiWord,&expr5.fiWord,&expr6.fiWord);

                retDataObj->ptr[0].fiWord = expr5.fiWord;
                retDataObj->ptr[1].fiWord = expr6.fiWord;

                myType = FOAM_NOp;
                break;

        /* -------------------- Operations on HINT ------------- */

        case FOAM_BVal_HInt0:
                retDataObj->fiHInt = (FiHInt) 0;
                myType = FOAM_HInt;
                break;

        case FOAM_BVal_HInt1:
                retDataObj->fiHInt = (FiHInt) 1;
                myType = FOAM_HInt;
                break;

        case FOAM_BVal_HIntMax:
                retDataObj->fiHInt = fiHIntMax();
                myType = FOAM_HInt;
                break;

        case FOAM_BVal_HIntMin:
                retDataObj->fiHInt = fiHIntMin();
                myType = FOAM_HInt;
                break;

        /* -------------------- Operations on SINT ------------- */

        case FOAM_BVal_SInt0:
                retDataObj->fiSInt = (FiSInt) 0;
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SInt1:
                retDataObj->fiSInt = (FiSInt) 1;
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntMax:
                retDataObj->fiSInt = fiSIntMax();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntMin:
                retDataObj->fiSInt = fiSIntMin();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntIsZero:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiSInt ? fiFalse : fiTrue);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SIntIsNeg:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiSInt < 0 ? fiTrue : fiFalse);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SIntIsPos:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiSInt > 0 ? fiTrue : fiFalse);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SIntIsEven:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiSInt & 1 ? fiFalse : fiTrue);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SIntIsOdd:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiSInt & 1 ? fiTrue : fiFalse);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SIntEQ:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiSInt == expr2.fiSInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SIntNE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiSInt != expr2.fiSInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SIntLT:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiSInt < expr2.fiSInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SIntLE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiSInt <= expr2.fiSInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SIntNegate:
                (void)fintEval(&expr1);
                retDataObj->fiSInt = -(expr1.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntPrev:
                (void)fintEval(&expr1);
                retDataObj->fiSInt = (expr1.fiSInt - 1);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntNext:
                (void)fintEval(&expr1);
                retDataObj->fiSInt = (expr1.fiSInt + 1);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = (expr1.fiSInt + expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntMinus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = (expr1.fiSInt - expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntTimes:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = (expr1.fiSInt * expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntTimesPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                retDataObj->fiSInt = (expr1.fiSInt * expr2.fiSInt + expr3.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_AldorHash32Combine:
                (void) fintEval(&expr1);
                (void) fintEval(&expr2);
                retDataObj->fiSInt =
                        fiAldorHash32Combine(expr1.fiSInt, expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntMod:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = fiSIntMod(expr1.fiSInt, expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntQuo:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = fiSIntQuo(expr1.fiSInt, expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntRem:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = fiSIntRem(expr1.fiSInt, expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntDivide:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);

                retDataObj->ptr = fintAlloc(union dataObj, 2);
                fiSIntDivide(expr1.fiSInt, expr2.fiSInt,
                           (FiSInt *) & (retDataObj->ptr[0].fiSInt) ,
                           (FiSInt *) & (retDataObj->ptr[1].fiSInt));

                myType = FOAM_NOp;
                break;

        case FOAM_BVal_SIntGcd:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = fiSIntGcd(expr1.fiSInt, expr2.fiSInt);
                myType = FOAM_SInt;
                break;

/*      case FOAM_BVal_SIntPlusMod:
 *      case FOAM_BVal_SIntMinusMod:
 *      case FOAM_BVal_SIntTimesMod:
 *
 *      SEE FOAM_BVal_SInt[Plus|Minus|Times]
 */

        case FOAM_BVal_SIntPlusMod:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                retDataObj->fiSInt = (expr1.fiSInt + expr2.fiSInt) % expr3.fiSInt;
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntMinusMod:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                retDataObj->fiSInt = (expr1.fiSInt - expr2.fiSInt) % expr3.fiSInt;
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntTimesMod:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                retDataObj->fiSInt = (expr1.fiSInt * expr2.fiSInt) % expr3.fiSInt;
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntLength:
                (void)fintEval(&expr1);

                retDataObj->fiSInt = fiSIntLength(expr1.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntShiftUp:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = (expr1.fiSInt << expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntShiftDn:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = (expr1.fiSInt >> expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntBit:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = fiSIntBit(expr1.fiSInt, expr2.fiSInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_SIntNot:
                (void)fintEval(&expr1);

                retDataObj->fiSInt = ~(expr1.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntAnd:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = (expr1.fiSInt & expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntOr:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = (expr1.fiSInt | expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntXOr:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiSInt = (expr1.fiSInt ^ expr2.fiSInt);
                myType = FOAM_SInt;
                break;

        /* -------------------- Operations on BInt ------------- */

        case FOAM_BVal_BInt0:
                retDataObj->fiBInt = fiBInt0();
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BInt1:
                retDataObj->fiBInt = fiBInt1();
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntIsZero:
                (void)fintEval(&expr1);
                retDataObj->fiBool = fiBIntIsZero(expr1.fiBInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BIntIsNeg:
                (void)fintEval(&expr1);
                retDataObj->fiBool = fiBIntIsNeg(expr1.fiBInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BIntIsEven:
                (void)fintEval(&expr1);
                retDataObj->fiBool = fiBIntEQ(fiBIntMod(expr1.fiBInt, fiBIntNew(2)), fiBInt0());
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BIntIsOdd:
                (void)fintEval(&expr1);
                retDataObj->fiBool = fiBIntNE(fiBIntMod(expr1.fiBInt, fiBIntNew(2)), fiBInt0());
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BIntIsSingle:
                (void)fintEval(&expr1);
                retDataObj->fiBool = fiBIntIsSingle(expr1.fiBInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BIntIsPos:
                (void)fintEval(&expr1);
                retDataObj->fiBool = fiBIntIsPos(expr1.fiBInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BIntEQ:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = fiBIntEQ(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BIntNE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = fiBIntNE(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BIntLT:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = fiBIntLT(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BIntLE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = fiBIntLE(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_BIntNegate:
                (void)fintEval(&expr1);
                retDataObj->fiBInt = fiBIntNegate(expr1.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntPrev:
                (void)fintEval(&expr1);
                retDataObj->fiBInt = fiBIntMinus(expr1.fiBInt, fiBInt1());
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntNext:
                (void)fintEval(&expr1);
                retDataObj->fiBInt = fiBIntPlus(expr1.fiBInt, fiBInt1());
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntPlus(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntMinus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntMinus(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntTimes:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntTimes(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntTimesPlus:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                retDataObj->fiBInt = fiBIntTimesPlus(expr1.fiBInt,
                                                     expr2.fiBInt,
                                                     expr3.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntMod:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntMod(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntQuo:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntQuo(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntRem:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntRem(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntDivide:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);

                retDataObj->ptr = fintAlloc(union dataObj, 2);
                fiBIntDivide(expr1.fiBInt, expr2.fiBInt,
                           (FiBInt *) & (retDataObj->ptr[0].fiBInt),
                           (FiBInt *) & (retDataObj->ptr[1].fiBInt));

                myType = FOAM_NOp;
                break;

        case FOAM_BVal_BIntGcd:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntGcd(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntSIPower:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntSIPower(expr1.fiBInt, expr2.fiSInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntBIPower:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntBIPower(expr1.fiBInt, expr2.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntPowerMod:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);
                retDataObj->fiBInt = fiBIntPowerMod(expr1.fiBInt,
                                                     expr2.fiBInt,
                                                     expr3.fiBInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntLength:
                (void)fintEval(&expr1);
                retDataObj->fiSInt = fiBIntLength(expr1.fiBInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_BIntShiftUp:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntShiftUp(expr1.fiBInt, (int)expr2.fiSInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntShiftDn:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntShiftDn(expr1.fiBInt, (int)expr2.fiSInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntShiftRem:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBInt = fiBIntShiftRem(expr1.fiBInt, (int)expr2.fiSInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntBit:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = fiBIntBit(expr1.fiBInt, expr2.fiSInt);
                myType = FOAM_Bool;
                break;

        /* -------------------- Operations on Ptr ------------- */

        case FOAM_BVal_PtrNil:
                retDataObj->fiPtr = 0;
                myType = FOAM_Ptr;
                break;

        case FOAM_BVal_PtrIsNil:
                (void)fintEval(&expr1);
                retDataObj->fiBool = (expr1.fiPtr == 0);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_PtrMagicEQ:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiPtr == expr2.fiPtr);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_PtrEQ:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiPtr == expr2.fiPtr);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_PtrNE:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                retDataObj->fiBool = (expr1.fiPtr != expr2.fiPtr);
                myType = FOAM_Bool;
                break;

        /* -------------------- Text Operations  ----------------- */
        case FOAM_BVal_FormatSFlo:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiSInt = fiFormatSFlo(expr1.fiSFlo,
                                                  expr2.fiArr, expr3.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_FormatDFlo:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiSInt = fiFormatDFlo(expr1.fiDFlo,
                                                  expr2.fiArr, expr3.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_FormatSInt:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiSInt = fiFormatSInt(expr1.fiSInt,
                                                  expr2.fiArr, expr3.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_FormatBInt:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);
                (void)fintEval(&expr3);

                retDataObj->fiSInt = fiFormatBInt(expr1.fiBInt,
                                                  expr2.fiArr, expr3.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_ScanSFlo:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);

                retDataObj->ptr = fintAlloc(union dataObj, 2);
                fiScanSFlo( expr1.fiArr,
                           (FiSInt) expr2.fiSInt,
                           (FiSFlo *) & (retDataObj->ptr[0].fiSFlo),
                           (FiSInt *) & (retDataObj->ptr[1].fiSInt));

                myType = FOAM_NOp;
                break;

        case FOAM_BVal_ScanDFlo:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);

                retDataObj->ptr = fintAlloc(union dataObj, 2);
                fiScanDFlo( expr1.fiArr,
                           (FiSInt) expr2.fiSInt,
                           (FiDFlo *) & (retDataObj->ptr[0].fiDFlo),
                           (FiSInt *) & (retDataObj->ptr[1].fiSInt));

                myType = FOAM_NOp;
                break;

        case FOAM_BVal_ScanSInt:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);

                retDataObj->ptr = fintAlloc(union dataObj, 2);
                fiScanSInt( expr1.fiArr,
                           (FiSInt) expr2.fiSInt,
                           (FiSInt *) & (retDataObj->ptr[0].fiSInt),
                           (FiSInt *) & (retDataObj->ptr[1].fiSInt));

                myType = FOAM_NOp;
                break;

        case FOAM_BVal_ScanBInt:
                (void)fintEval(&expr1);
                (void)fintEval(&expr2);

                retDataObj->ptr = fintAlloc(union dataObj, 2);
                fiScanBInt( expr1.fiArr,
                           (FiSInt) expr2.fiSInt,
                           (FiBInt *) & (retDataObj->ptr[0].fiBInt),
                           (FiSInt *) & (retDataObj->ptr[1].fiSInt));
                myType = FOAM_NOp;
                break;

        /* -------------------- Conversion Operations  ------------- */

        case FOAM_BVal_SFloToDFlo:
                (void)fintEval(&expr1);
                retDataObj->fiDFlo = fiSFloToDFlo(expr1.fiSFlo);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_DFloToSFlo:
                (void)fintEval(&expr1);
                retDataObj->fiSFlo = fiDFloToSFlo(expr1.fiDFlo);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_ByteToSInt:
                (void)fintEval(&expr1);
                retDataObj->fiSInt = fiByteToSInt(expr1.fiByte);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntToByte:
                (void)fintEval(&expr1);
                retDataObj->fiByte = fiSIntToByte(expr1.fiSInt);
                myType = FOAM_Byte;
                break;

        case FOAM_BVal_HIntToSInt:
                (void)fintEval(&expr1);
                retDataObj->fiSInt = fiHIntToSInt(expr1.fiHInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntToHInt:
                (void)fintEval(&expr1);
                retDataObj->fiHInt = fiSIntToHInt(expr1.fiSInt);
                myType = FOAM_HInt;
                break;

        case FOAM_BVal_SIntToBInt:
                (void)fintEval(&expr1);
                retDataObj->fiBInt = fiSIntToBInt(expr1.fiSInt);
                myType = FOAM_BInt;
                break;

        case FOAM_BVal_BIntToSInt:
                (void)fintEval(&expr1);
                retDataObj->fiSInt = fiBIntToSInt(expr1.fiBInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntToSFlo:
                (void)fintEval(&expr1);
                retDataObj->fiSFlo = (FiSFlo) expr1.fiSInt;
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_SIntToDFlo:
                (void)fintEval(&expr1);
                retDataObj->fiDFlo = (FiDFlo) expr1.fiSInt;
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_BIntToSFlo:
                (void)fintEval(&expr1);
                retDataObj->fiSFlo = fiBIntToSFlo(expr1.fiBInt);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_BIntToDFlo:
                (void)fintEval(&expr1);
                retDataObj->fiDFlo = fiBIntToDFlo(expr1.fiBInt);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_PtrToSInt:
                (void)fintEval(&expr1);
                retDataObj->fiSInt = fiPtrToSInt(expr1.fiPtr);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SIntToPtr:
                (void)fintEval(&expr1);
                retDataObj->fiPtr = fiSIntToPtr(expr1.fiSInt);
                myType = FOAM_Ptr;
                break;

        case FOAM_BVal_ArrToSFlo:
                (void)fintEval(&expr1);
                retDataObj->fiSFlo = fiArrToSFlo((FiArr) expr1.fiArr);
                myType = FOAM_SFlo;
                break;

        case FOAM_BVal_ArrToDFlo:
                (void)fintEval(&expr1);
                retDataObj->fiDFlo = fiArrToDFlo((FiArr) expr1.fiArr);
                myType = FOAM_DFlo;
                break;

        case FOAM_BVal_ArrToSInt:
                (void)fintEval(&expr1);
                retDataObj->fiSInt = fiArrToSInt(expr1.fiArr);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_ArrToBInt:
                (void)fintEval(&expr1);
                retDataObj->fiBInt = fiArrToBInt(expr1.fiArr);
                myType = FOAM_BInt;
                break;

        /* ---------------- Platform specific operations ------------- */

        case FOAM_BVal_RepCellLow:
                (void) fintEval(&expr1);
                retDataObj->fiWord = fiRepCellLow(expr1);
                myType = FOAM_Word;
                break;
        case FOAM_BVal_RepCellHigh:
                (void) fintEval(&expr1);
                retDataObj->fiWord = fiRepCellHigh(expr1);
                myType = FOAM_Word;
                break;
        case FOAM_BVal_RepCellJoin:
                (void) fintEval(&expr1);
                (void) fintEval(&expr2);
                *retDataObj = fiRepCellJoin(expr1.fiWord, expr2.fiWord);
                myType = FOAM_RepCell;
                break;
        case FOAM_BVal_DataBufferPrepare:
                (void) fintEval(&expr1);
                fiMustTailPrepareExtraBuffer(expr1.fiSInt);
                myType = FOAM_NOp;
                break;
        case FOAM_BVal_DataBufferEnsure:
                (void) fintEval(&expr1);
                fiMustTailEnsureExceptionalBuffer(expr1.fiSInt);
                myType = FOAM_NOp;
                break;
        case FOAM_BVal_DataBufferGet:
                (void) fintEval(&expr1);
                (void) fintEval(&expr2);
                retDataObj->fiWord =
                        fiDataBufferGet(expr1.fiSInt, expr2.fiSInt);
                myType = FOAM_Word;
                break;
        case FOAM_BVal_DataBufferSet:
                (void) fintEval(&expr1);
                (void) fintEval(&expr2);
                (void) fintEval(&expr3);
                fiDataBufferSet(expr1.fiSInt, expr2.fiSInt, expr3.fiWord);
                myType = FOAM_NOp;
                break;
        case FOAM_BVal_DataBufferCapture: {
                (void) fintEval(&expr1);
                (void) fintEval(&expr2);
                if (expr2.fiSInt < 0 || expr2.fiSInt > INT_MAX / 2)
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "invalid DataType entry capture count");
                size_t  bytes = size_t(expr2.fiSInt) * 2 * sizeof(FiWord);
                FiWord *copy =
                        (FiWord *) alloca(bytes ? bytes : sizeof(FiWord));
                memset(copy, 0, bytes);
                fiDataBufferCapture(copy, expr1.fiWord, expr2.fiSInt);
                DataObj slots;
                stackAlloc(slots, (bytes + sizeof(union dataObj) - 1) /
                                          sizeof(union dataObj));
                if (bytes)
                        memcpy(slots, copy, bytes);
                retDataObj->fiArr = (FiArr) slots;
                myType = FOAM_Arr;
                break;
        }

        case FOAM_BVal_TryBoxIData: {
                (void) fintEval(&expr1);
                retDataObj->ptr = fintAlloc(union dataObj, 2);
                FiBox box;
                fiTryBoxIDataInline(expr1.fiWord, &box,
                                    &retDataObj->ptr[1].fiBool);
                retDataObj->ptr[0].fiWord = (FiWord) box;
                myType = FOAM_NOp;
                break;
        }
        case FOAM_BVal_UnboxIData:
                (void) fintEval(&expr1);
                retDataObj->fiWord = fiUnboxIDataInline(expr1.fiWord);
                myType = FOAM_Word;
                break;
        case FOAM_BVal_IsBoxIData:
                (void) fintEval(&expr1);
                retDataObj->fiBool = fiIsBoxIDataInline(expr1.fiWord);
                myType = FOAM_Bool;
                break;
        case FOAM_BVal_SFixBits:
        case FOAM_BVal_SFloBits:
                retDataObj->fiSInt = call == FOAM_BVal_SFixBits ? fiSFixBits()
                                                                : fiSFloBits();
                myType = FOAM_SInt;
                break;
        case FOAM_BVal_HostEnvironment:
                retDataObj->fiBits64 = unsigned(FoamHostEnv::FoamInterpreter);
                myType = FOAM_Bits8;
                break;
        case FOAM_BVal_HostHasNativeIntegers:
                retDataObj->fiBool = false;
                myType = FOAM_Bool;
                break;
        case FOAM_BVal_HostHasGmpProvider:
                retDataObj->fiBool = fiHostHasGmpProvider();
                myType = FOAM_Bool;
                break;
        case FOAM_BVal_HostUsesBdwGc:
                retDataObj->fiBool = fiHostUsesBdwGc();
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_PlatformRTE:
                retDataObj->fiSInt = fiPlatformRTE();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_PlatformOS:
                retDataObj->fiSInt = fiPlatformOS();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_Halt:

                (void)fintEval(&expr1);
                switch ((int)expr1.fiSInt) {
                case FOAM_Halt_BadDependentType:
                  fiRaiseException((FiWord)"(Aldor error) Bad use of a dependent type");
                  break;
                case FOAM_Halt_NeverReached:
                  fiRaiseException((FiWord)"(Aldor error) Reached a \"never\"");
                  break;
                case FOAM_Halt_BadUnionCase:
                  fiRaiseException((FiWord)"(Aldor error) Bad union branch.");
                  break;
                case FOAM_Halt_AssertFailed:
                  fiRaiseException((FiWord)"(Aldor error) Assertion failed.");
                  break;
                case FOAM_Halt_BadFortranRecursion:
                  fiRaiseException((FiWord)"(Aldor error) Bad Fortran recursion.");
                  break;
                case FOAM_Halt_BadPointerWrite:
                  fiRaiseException((FiWord)"(Aldor error) Write to invalid pointer (read-only?).");
                  break;
                default:
                  fiRaiseException((FiWord)"(Aldor error) Halt");
                  break;
                }
                throw FintAbort{};
#if 0 /* To quiet XCode ... not reached */
                myType = FOAM_Nil;
#endif
                break;

        /* ----------------- Store manager operations ------------- */

        case FOAM_BVal_StoForceGC:
                fiStoForceGC();
                retDataObj->fiPtr = 0; /* Hopefully never used */
                myType = FOAM_NOp;
                break;

        case FOAM_BVal_StoInHeap:
                fintTypedEval(&expr1, FOAM_Ptr);
                retDataObj->fiBool = fiStoInHeap(expr1.fiPtr);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_StoIsWritable:
                fintTypedEval(&expr1, FOAM_Ptr);
                retDataObj->fiSInt = fiStoIsWritable(expr1.fiPtr);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_StoMarkObject:
                fintTypedEval(&expr1, FOAM_Ptr);
                retDataObj->fiSInt = fiStoMarkObject(expr1.fiPtr);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_StoRecode:
                fintTypedEval(&expr1, FOAM_Ptr);
                fintTypedEval(&expr2, FOAM_SInt);
                retDataObj->fiWord = fiStoRecode(expr1.fiPtr, expr2.fiSInt);
                myType = FOAM_Word;
                break;

        case FOAM_BVal_StoNewObject:
                fintTypedEval(&expr1, FOAM_SInt);
                fintTypedEval(&expr2, FOAM_Bool);
                fiStoNewObject(expr1.fiSInt, expr2.fiBool);
                retDataObj->fiPtr = 0; /* Hopefully never used */
                myType = FOAM_NOp;
                break;

        case FOAM_BVal_StoATracer:
                fintTypedEval(&expr1, FOAM_SInt);
                fintTypedEval(&expr2, FOAM_Clos);
                fiStoATracer(expr1.fiSInt, expr2.fiClos);
                retDataObj->fiPtr = 0; /* Hopefully never used */
                myType = FOAM_NOp;
                break;

        case FOAM_BVal_StoCTracer:
                fintTypedEval(&expr1, FOAM_SInt);
                fintTypedEval(&expr2, FOAM_Word);
                fiStoCTracer(expr1.fiSInt, expr2.fiWord);
                retDataObj->fiPtr = 0; /* Hopefully never used */
                myType = FOAM_NOp;
                break;

        case FOAM_BVal_StoShow:
                fintTypedEval(&expr1, FOAM_SInt);
                fiStoShow(expr1.fiSInt);
                retDataObj->fiPtr = 0; /* Hopefully never used */
                myType = FOAM_NOp;
                break;

        case FOAM_BVal_StoShowArgs:
                fintTypedEval(&expr1, FOAM_Ptr);
                retDataObj->fiSInt = fiStoShowArgs(expr1.fiPtr);
                myType = FOAM_SInt;
                break;

        /* --------------------- Raw type tags ------------------ */

        case FOAM_BVal_TypeInt8:
                retDataObj->fiSInt = fiTypeInt8();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeInt16:
                retDataObj->fiSInt = fiTypeInt16();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeInt32:
                retDataObj->fiSInt = fiTypeInt32();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeInt64:
                retDataObj->fiSInt = fiTypeInt64();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeInt128:
                retDataObj->fiSInt = fiTypeInt128();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeNil:
                retDataObj->fiSInt = fiTypeNil();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeChar:
                retDataObj->fiSInt = fiTypeChar();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeBool:
                retDataObj->fiSInt = fiTypeBool();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeByte:
                retDataObj->fiSInt = fiTypeByte();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeHInt:
                retDataObj->fiSInt = fiTypeHInt();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeSInt:
                retDataObj->fiSInt = fiTypeSInt();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeBInt:
                retDataObj->fiSInt = fiTypeBInt();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeSFlo:
                retDataObj->fiSInt = fiTypeSFlo();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeDFlo:
                retDataObj->fiSInt = fiTypeDFlo();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeWord:
                retDataObj->fiSInt = fiTypeWord();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeClos:
                retDataObj->fiSInt = fiTypeClos();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypePtr:
                retDataObj->fiSInt = fiTypePtr();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeRec:
                retDataObj->fiSInt = fiTypeRec();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeArr:
                retDataObj->fiSInt = fiTypeArr();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_TypeTR:
                retDataObj->fiSInt = fiTypeTR();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_RawRepSize:
                fintTypedEval(&expr1, FOAM_SInt);
                retDataObj->fiSInt = fiRawRepSize(expr1.fiSInt);
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfInt8:
                retDataObj->fiSInt = fiSizeOfInt8();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfInt16:
                retDataObj->fiSInt = fiSizeOfInt16();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfInt32:
                retDataObj->fiSInt = fiSizeOfInt32();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfInt64:
                retDataObj->fiSInt = fiSizeOfInt64();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfInt128:
                retDataObj->fiSInt = fiSizeOfInt128();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfNil:
                retDataObj->fiSInt = fiSizeOfNil();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfChar:
                retDataObj->fiSInt = fiSizeOfChar();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfBool:
                retDataObj->fiSInt = fiSizeOfBool();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfByte:
                retDataObj->fiSInt = fiSizeOfByte();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfHInt:
                retDataObj->fiSInt = fiSizeOfHInt();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfSInt:
                retDataObj->fiSInt = fiSizeOfSInt();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfBInt:
                retDataObj->fiSInt = fiSizeOfBInt();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfSFlo:
                retDataObj->fiSInt = fiSizeOfSFlo();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfDFlo:
                retDataObj->fiSInt = fiSizeOfDFlo();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfWord:
                retDataObj->fiSInt = fiSizeOfWord();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfClos:
                retDataObj->fiSInt = fiSizeOfClos();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfPtr:
                retDataObj->fiSInt = fiSizeOfPtr();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfRec:
                retDataObj->fiSInt = fiSizeOfRec();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfArr:
                retDataObj->fiSInt = fiSizeOfArr();
                myType = FOAM_SInt;
                break;

        case FOAM_BVal_SizeOfTR:
                retDataObj->fiSInt = fiSizeOfTR();
                myType = FOAM_SInt;
                break;

        /* ----------------- Linked list operations ------------- */

        case FOAM_BVal_ListNil:
                retDataObj->fiPtr = fiListNil();
                myType = FOAM_Ptr;
                break;

        case FOAM_BVal_ListEmptyP:
                fintTypedEval(&expr1, FOAM_Ptr);
                retDataObj->fiBool = fiListEmptyP(expr1.fiPtr);
                myType = FOAM_Bool;
                break;

        case FOAM_BVal_ListHead:
                fintTypedEval(&expr1, FOAM_Ptr);
                retDataObj->fiWord = fiListHead(expr1.fiPtr);
                myType = FOAM_Word;
                break;

        case FOAM_BVal_ListTail:
                fintTypedEval(&expr1, FOAM_Ptr);
                retDataObj->fiPtr = fiListTail(expr1.fiPtr);
                myType = FOAM_Ptr;
                break;

        case FOAM_BVal_ListCons:
                fintTypedEval(&expr1, FOAM_Word);
                fintTypedEval(&expr2, FOAM_Ptr);
                retDataObj->fiPtr = fiListCons(expr1.fiWord, expr2.fiPtr);
                myType = FOAM_Ptr;
                break;

        default:
                bug("BCall: %s (<%s> in [%s]) unimplemented...\n",
                    foamBValInfo(call).str, prog->name, prog->unit->name);
                NotReached(myType = FOAM_Nil);
        }

        return myType;

      /**************************** END OF BCALL ***************************/
}

/* Binding-bearing activations retain their ordinary continuation. This helper
 * is entered only through the pre-existing DFluid branch, never on a call
 * with no new fluid bindings. */
local void
fintEnterFluidEnv(FiEnv env, int nFluids)
{
        fintPushFluids(nFluids);
        UByte denv = progInfoDEnv(prog)[0];
        if (fintUnitLexsCount(unit, denv))
                lev0 = (DataObj) stoAlloc(OB_Other,
                                          fintUnitFmtSize(unit, denv));
        else
                lev0 = NULL;
        fintEnvPush(lexEnv, lev0, env);
}

/* Replace an exited tail-calling frame with its prepared callee. At entry
 * the former caller's continuation is current (stackFrameFree has restored
 * it); this new frame saves that same continuation.
 */
local bool
fintEnterTailCall(const FintTailCall *call)
{
        DataObj sp0, oldStack;
        int     i, nFluids;
        size_t inputBytes = call->callee->dataInputCount < 0
                                    ? 0
                                    : size_t(call->callee->dataInputCount) * 2 *
                                              sizeof(FiWord);
        FiWord *input = inputBytes ? (FiWord *) alloca(inputBytes) : NULL;
        if (input) {
                if (call->dataInput.words) {
                        if (call->dataInput.count !=
                            call->callee->dataInputCount)
                                comsgFatal(
                                        NULL, ALDOR_E_ExplicitMsg,
                                        "DataType call/entry argument count mismatch");
                        memcpy(input, call->dataInput.words, inputBytes);
                }
                else {
                        memset(input, 0, inputBytes);
                        fiDataBufferCapture(input, call->args[0].fiWord,
                                            call->callee->dataInputCount);
                }
        }

        stackAlloc(sp0, call->argc + PAR_OFFSET);
        oldStack = stack;
        if (call->stagedExceptional) {
                for (i = 0; i < call->argc; ++i) {
                        if (i < FI_GENERIC_ABI_N)
                                sp0[i + PAR_OFFSET].fiWord = call->physical[i];
                        else
                                sp0[i + PAR_OFFSET].fiWord =
                                        fiThreadState.exceptionalBuffer
                                                [i - FI_GENERIC_ABI_N];
                }
        }
        else {
                for (i = 0; i < call->argc; ++i)
                        sp0[i + PAR_OFFSET] = call->args[i];
        }
        sp = sp0;
        stack = oldStack;
        stackFrameAlloc(call->argc);
        hardAssert(sp <= stack + stackCapacity(stack));
        stackFrameIp(bp) = ip;

        prog = call->callee;
        unit = prog->unit;
        tape = fintUnitTape(unit);
        labels = progInfoLabels(prog);
        labelFmt = progInfoLabelFmt(prog);
        ip = progInfoSeq(prog);
        if (progInfoLocsCount(prog))
                stackAlloc(locValues, progInfoLocsCount(prog));

        fintInstallDataInput(input);

        nFluids = progInfoDFluidsCount(prog);
        if (nFluids) {
                fintEnterFluidEnv(call->env, nFluids);
                return true;
        }

        fintMakeActivationEnv(prog, call->env, call->closure, &lexEnv, &lev0);
        return false;
}

/* Only binding-free activations are eliminated. The existing DFluid entry
 * branch reports a binding-bearing callee, whose statements then run with
 * tail preparation disabled. Its ordinary continuation keeps the bindings
 * alive. Normal return and registered exception-state restoration retain the
 * existing baseline rules. */
static FiWord
fintCallUniformClosure(FiClos closure, int argc, DataObj args,
                       const int *argTypes, int resultCount)
{
        FiWord         a[3] = {0, 0, 0};
        FiGenericEntry entry = (FiGenericEntry) closure->prog->fcall;
        for (int i = 0; i < argc && i < FI_GENERIC_ABI_N; ++i)
                a[i] = fintUniformWordValue(argTypes[i], args[i]);
        unsigned long spill = (unsigned long) std::max(
                0, std::max(argc - FI_GENERIC_ABI_N, resultCount - 1));
        if (spill > FI_GENERIC_TRANSFER_WORDS)
                fiMustTailPrepareExtraBuffer(spill);
        if (argc > FI_GENERIC_ABI_N) {
                unsigned long extra = (unsigned long) (argc - FI_GENERIC_ABI_N);
                bool exceptional = extra > FI_GENERIC_TRANSFER_WORDS;
                for (int i = FI_GENERIC_ABI_N; i < argc; ++i)
                        (exceptional
                                 ? fiThreadState.exceptionalBuffer
                                 : fiThreadState
                                           .argBuffer)[i - FI_GENERIC_ABI_N] =
                                fintUniformWordValue(argTypes[i], args[i]);
        }
        return entry(closure->env, a[0], a[1], a[2]);
}

/* Uniform generic calls use the common result buffer for tuple results.  The
 * caller's FOAM format is authoritative; copy it immediately because the next
 * generic call may reuse the same per-thread transfer area. */
static void
fintUniformSetMultiValue(int format, DataObj result, FiWord first)
{
        int count = fintUnitLexsCount(unit, format);
        if (count == 0) {
                result->ptr = NULL;
                return;
        }
        FiWord *snapshot = (FiWord *) alloca((size_t) (count ? count : 1) *
                                             sizeof(FiWord));
        DataObj values;
        bool exceptional = count > FI_GENERIC_TRANSFER_WORDS + 1;
        FiWord *buffer = exceptional ? fiThreadState.exceptionalBuffer
                                     : fiThreadState.argBuffer;
        if (count > FI_GENERIC_TRANSFER_WORDS + 1 &&
            (!buffer ||
             fiThreadState.exceptionalCapacity < (unsigned) (count - 1))) {
                (void) fprintf(
                        stderr,
                        "unsupported interpreter generic result overflow\\n");
                abort();
        }
        /* Snapshot before allocating interpreter-owned result storage: that
         * allocation can collect or reenter and reuse the shared TLS area. */
        snapshot[0] = first;
        for (int i = 1; i < count; ++i)
                snapshot[i] = buffer[i - 1];
        values = fintAlloc(union dataObj, count);
        for (int i = 0; i < count; ++i) {
                int type = fmtType0(format, i);
                if (!fintUniformCarrierType(type)) {
                        (void) fprintf(
                                stderr,
                                "unsupported interpreter generic multi-result type %d\\n",
                                type);
                        abort();
                }
                fintUniformSetValue(type, values + i, snapshot[i]);
        }
        result->ptr = values;
}

/* Keep native dispatch and its transfer descriptor off the interpreted-call
 * path. The descriptor remains rooted by the outgoing activation until the
 * existing publication/release sequence below completes. */
ALDOR_NOINLINE
local enum FintExitKind
fintRunCompiledTail(FintTailCall *tail, DataObj retDataObj,
                    FiDynamicScope scopeBase, FintInterpreterExit *exit)
{
        // Keep new C/D logical values rooted across frame release and cleanup.
        size_t  bytes = tail->dataInput.words ? size_t(tail->dataInput.count) *
                                                        2 * sizeof(FiWord)
                                              : 0;
        FiWord *snapshot =
                tail->dataInput.words
                        ? (FiWord *) alloca(std::max(size_t(1), bytes))
                        : NULL;
        if (bytes)
                memcpy(snapshot, tail->dataInput.words, bytes);
        FintDataInput input = {snapshot, tail->dataInput.count,
                               tail->dataInput.extent};
        if (exit) {
                /* Copy the common path into the bridge's
                 * inline descriptor before releasing the
                 * FOAM activation. Only exceptional arities
                 * need temporary allocator storage. */
                exit->argc = tail->argc;
                for (int i = 0; i < tail->argc && i < FI_GENERIC_ABI_N; ++i)
                        exit->physical[i] = fintUniformWordValue(
                                tail->argTypes[i], tail->args[i]);
                if (tail->argc <=
                    FI_GENERIC_ABI_N + FI_GENERIC_TRANSFER_WORDS) {
                        for (int i = FI_GENERIC_ABI_N; i < tail->argc; ++i)
                                exit->overflow[i - FI_GENERIC_ABI_N] =
                                        fintUniformWordValue(tail->argTypes[i],
                                                             tail->args[i]);
                        exit->args = NULL;
                        exit->exceptionalPublished = false;
                }
                else {
                        fintStageExceptionalTailCall(tail);
                        for (int i = 0; i < FI_GENERIC_ABI_N; ++i)
                                exit->physical[i] = tail->physical[i];
                        exit->args = NULL;
                        exit->exceptionalPublished = true;
                }
                fintReleaseActivationEnv(prog);
                stackFrameFree();
                exit->kind = FINT_EXIT_COMPILED_TAIL;
                exit->closure = tail->closure;
                exit->env = tail->env;
                exit->returnType = tail->returnType;
                exit->resultCount = tail->resultCount;
                exit->dataCall = snapshot != NULL;
                fiDynamicScopeUnwindTo(scopeBase);
                if (snapshot)
                        fintPublishDataInput(&input);
                return FINT_EXIT_COMPILED_TAIL;
        }

        /* A nested ordinary interpreter call has a live
         * interpreter continuation. Preserve it and invoke
         * the generic target as an ordinary C call. */
        FiWord value;
        if (snapshot) {
                if (tail->argc != 3 || tail->returnType != FOAM_Word ||
                    tail->resultCount != 1)
                        comsgFatal(
                                NULL, ALDOR_E_ExplicitMsg,
                                "invalid DataType tail call physical signature");
                FiGenericEntry entry =
                        (FiGenericEntry) (tail->closure->prog->fun
                                                  ? tail->closure->prog->fun
                                                  : tail->closure->prog->fcall);
                if (!entry)
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "missing DataType callable entry");
                fintPublishDataInput(&input);
                value = entry(tail->env, tail->args[0].fiWord,
                              tail->args[1].fiWord, tail->args[2].fiWord);
        }
        else
                value = fintCallUniformClosure(tail->closure, tail->argc,
                                               tail->args, tail->argTypes,
                                               tail->resultCount);
        if (tail->resultCount > 0 && tail->returnType == FOAM_NOp)
                fintUniformSetMultiValue(tail->resultFmt, retDataObj, value);
        else if (tail->resultCount == 0)
                retDataObj->fiWord = 0;
        else if (tail->returnType == FOAM_SInt)
                retDataObj->fiSInt = (FiSInt) value;
        else
                retDataObj->fiWord = value;
        fiDynamicScopeUnwindTo(scopeBase);
        return FINT_EXIT_NORMAL_RETURN;
}

/* A scalar callee's own tag determines a single result. The slow path
 * retains the complete count/tuple diagnostics for all other contracts. */
ALDOR_NOINLINE
local void
fintCheckTailResults(const FintTailCall *tail)
{
        if (fintUniformResultCount(tail->callee) != tail->resultCount) {
                (void) fprintf(
                        stderr,
                        "unsupported interpreted tail call: callee result contract mismatch\n");
                abort();
        }
        if (tail->resultCount == 1 && tail->returnType != FOAM_NOp &&
            progInfoRetType(tail->callee) != tail->returnType) {
                (void) fprintf(
                        stderr,
                        "unsupported interpreted tail call: scalar result type mismatch\n");
                abort();
        }
        if (tail->resultCount > 1 || tail->returnType == FOAM_NOp) {
                int calleeFormat = progInfoMValFmt(tail->callee);
                if (!fintUniformResultFormat(unit, tail->resultFmt,
                                             tail->resultCount) ||
                    !fintUniformResultFormat(progInfoUnit(tail->callee),
                                             calleeFormat, tail->resultCount)) {
                        (void) fprintf(
                                stderr,
                                "unsupported interpreted tail call: tuple result format mismatch\n");
                        abort();
                }
                for (int i = 0; i < tail->resultCount; ++i)
                        if (!fintUniformSameCarrier(
                                    fintResultFormatType(unit, tail->resultFmt,
                                                         i),
                                    fintResultFormatType(
                                            progInfoUnit(tail->callee),
                                            calleeFormat, i))) {
                                (void) fprintf(
                                        stderr,
                                        "unsupported interpreted tail call: tuple result type mismatch\n");
                                abort();
                        }
        }
}

local enum FintExitKind
fintRunTailChain(DataObj retDataObj, FiDynamicScope scopeBase,
                 FintInterpreterExit *exit)
{
        if (exit)
                exit->kind = FINT_EXIT_NORMAL_RETURN;
        for (;;) {
                /* fintPrepareTailCall initializes the descriptor before
                 * returning FINT_TAIL_TRANSFER. Other returns never read it.
                 * Its inline argument storage need not be cleared on every
                 * ordinary call or binding-free transfer. */
                FintTailCall tail;
                dataType     result = fintStmt(retDataObj, &tail);
                if (result != FINT_TAIL_TRANSFER) {
                        fiDynamicScopeUnwindTo(scopeBase);
                        if (exit)
                                exit->kind = FINT_EXIT_NORMAL_RETURN;
                        return FINT_EXIT_NORMAL_RETURN;
                }

                if (fintTailStatsEnabled)
                        ++fintTailTransfers;

                if (tail.kind == FINT_EXIT_COMPILED_TAIL)
                        return fintRunCompiledTail(&tail, retDataObj, scopeBase,
                                                   exit);

                /* Preparation fixes resultCount to one for scalar calls.
                 * Equal non-tuple tags therefore prove both scalar checks;
                 * tuple/void/mismatched contracts retain the full validator. */
                if (tail.returnType == FOAM_NOp ||
                    progInfoRetType(tail.callee) != tail.returnType)
                        fintCheckTailResults(&tail);
                /* Publish exceptional values while the outgoing activation
                 * still roots them. The replacement frame captures the TLS
                 * words immediately after its segmented storage is reserved,
                 * before any collector-capable operation. */
                if (tail.argc > FI_GENERIC_ABI_N + FI_GENERIC_TRANSFER_WORDS)
                        fintStageExceptionalTailCall(&tail);
                if (exit)
                        exit->kind = FINT_EXIT_INTERPRETED_TAIL;
                fintReleaseActivationEnv(prog);
                stackFrameFree();
                if (fintEnterTailCall(&tail)) {
                        (void) fintStmt(retDataObj);
                        fiDynamicScopeUnwindTo(scopeBase);
                        if (exit)
                                exit->kind = FINT_EXIT_NORMAL_RETURN;
                        return FINT_EXIT_NORMAL_RETURN;
                }
        }
}

/* A native uniform closure has no interpreted ProgInfo. Its argument types
 * and result-buffer contract belong exclusively to this path. In particular,
 * ordinary calls need neither an alloca nor native ABI bookkeeping. */
local dataType
fintEvalUniformCall(DataObj retDataObj, FiClos closure0, int argc,
                    dataType retType, int resultFormat,
                    const FintDataInput *input)
{
        union dataObj par;
        dataType      type;
        DataObj       sp0, oldStack;
        long          n;
        bool uniformArgs = true, uniformVoid = false;
        dataType      unsupportedUniformArg = -1;
        int           unsupportedUniformArgIndex = -1;
        /* The CCall tag describes the scalar carrier; MFmt describes
         * the whole tuple. Keep this call's contract separate from
         * fintCurrentFormat, which can still describe an enclosing
         * expression while scalar arguments are evaluated. */
        bool uniformTuple = resultFormat >= 0 || retType == FOAM_NOp;
        int  callFormat = resultFormat >= 0 ? resultFormat : 0;
        int  callCount = 1;
        bool uniformResults = true;
        {
                callCount =
                        !uniformTuple                                      ? 1
                        : callFormat == 0 || callFormat == emptyFormatSlot ? 0
                        : callFormat > 0 && callFormat <
                                                    fintUnitLexLevelsCount(unit)
                                ? fintUnitLexsCount(unit, callFormat)
                                : -1;
                uniformVoid = uniformTuple && callCount == 0;
                uniformResults =
                        !uniformTuple ||
                        fintUniformResultFormat(unit, callFormat, callCount);
        }

        stackAlloc(sp0, argc + PAR_OFFSET);
        oldStack = stack;
        int *uniformArgTypes =
                argc ? (int *) alloca((size_t) argc * sizeof(int)) : NULL;

        fintDEBUG(fintCheckCallStack());

        for (n = 0; n < argc; n++) {
                type = fintEval(&par);
                if (uniformArgTypes)
                        uniformArgTypes[n] = type;
                if (!fintUniformCarrierType(type)) {
                        uniformArgs = false;
                        unsupportedUniformArg = type;
                        unsupportedUniformArgIndex = (int) n;
                }
                fintSet(type, sp0 + n + PAR_OFFSET, par);
        }

        sp = sp0;
        stack = oldStack;

        stackFrameAlloc(argc); /* creates a frame for argc param. */

        hardAssert(sp <= stack + stackCapacity(stack));

        fintDEBUG({
                int k;
                (void) fprintf(dbOut, "(CCall ");
                (void) fprintf(dbOut,
                               "to %s in %s with par: ", "<compiled uniform>",
                               "<native>");
                for (k = 0; k < argc; k++)
                        (void) fprintf(dbOut, "%p ", parValue(k).fiPtr);
                (void) fprintf(dbOut, ")\n");
        })

                stackFrameIp(bp) = ip;

        if (uniformArgs && uniformResults &&
            (uniformVoid || retType == FOAM_NOp ||
             fintUniformCarrierType(retType))) {
                FiWord value;
                if (input) {
                        if (argc != 3 || retType != FOAM_Word || !uniformArgs ||
                            uniformTuple)
                                comsgFatal(
                                        NULL, ALDOR_E_ExplicitMsg,
                                        "invalid DataType call physical signature");
                        FiGenericEntry entry =
                                (FiGenericEntry) (closure0->prog->fun
                                                          ? closure0->prog->fun
                                                          : closure0->prog
                                                                    ->fcall);
                        if (!entry)
                                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                           "missing DataType callable entry");
                        fintPublishDataInput(input);
                        value = entry(closure0->env, parValue(0).fiWord,
                                      parValue(1).fiWord, parValue(2).fiWord);
                }
                else
                        value = fintCallUniformClosure(
                                closure0, argc, argc ? &parValue(0) : NULL,
                                uniformArgTypes, callCount);
                if (uniformVoid)
                        retDataObj->ptr = NULL;
                else if (uniformTuple)
                        fintUniformSetMultiValue(callFormat, retDataObj, value);
                else
                        fintUniformSetValue(retType, retDataObj, value);
                stackFrameFree();
                return uniformTuple ? FOAM_NOp : retType;
        }
        {
                (void) fprintf(
                        stderr,
                        "unsupported interpreter generic call in %s: argc=%d arg[%d] type=%ld result type=%ld\n",
                        prog ? prog->name : "<none>", argc,
                        unsupportedUniformArgIndex,
                        (long) unsupportedUniformArg, (long) retType);
                abort();
        }
}

/* Execute the program inside the current tape in the environment related to
 * unit.
 * the return value is the type of the evaluated expression,
 * retDataObj is a pointer to the value
 */
local dataType
fintEval(DataObj retDataObj, int resultFormat, const FintDataInput *dataInput)
{
        int             fmt, tag, argc;
        long            n;
        union dataObj   expr;
        dataType        type, myType = FOAM_NOp;

        fintGetTagFmtArgc(tag, fmt, argc);

        /* fintDEBUG(fprintf(dbOut, "fintEval: %s\n", foamInfo(tag).str);); */
        if (tag == FOAM_Word) {
                fintGetSInt(n);
                retDataObj->fiWord = (FiWord) n;
                return FOAM_Word;
        }
        if (foamIsFixedBitType(tag)) {
                FiBits128 bits = fiBitsFrom64(0);
                for (int i = 0; i < argc; ++i) {
                        fintGetByte(n);
                        if (i < 8)
                                bits.lo |= (uint64_t) n << (8 * i);
                        else
                                bits.hi |= (uint64_t) n << (8 * (i - 8));
                }
                fintBitsSet(retDataObj, tag, bits);
                return tag;
        }

        switch (tag) {
        case FOAM_NonAssoc:
                return fintEval(retDataObj, resultFormat, dataInput);


        case FOAM_EEnsure:
        case FOAM_OCall:
        case FOAM_CCall: {
                union dataObj   par;
                dataType        retType;
                ProgInfo        prog0;
                FiEnv           env;
                FiClos          closure0 = (FiClos) 0;

                DataObj         sp0;
                DataObj         oldStack;
                int             nFluids;
                FiDynamicScope  scopeBase = fiThreadState.dynamicScopes;

                /* This is a bad place for this, but f. call seems to
                 * be a horrendous operation
                 */
                if (tag == FOAM_EEnsure) {
                        retType = FOAM_NOp;
                        fintTypedEval(&expr, FOAM_Env);
                        if ((FiEnv)(expr.fiEnv->info) == (FiEnv) NULL) {
                                myType = FOAM_NOp;
                                return myType;
                        }
                        FiClos initializer = (FiClos)expr.fiEnv->info;
                        if (!fintClosureEntry(initializer) &&
                            !fintKnownProgInfo((ProgInfo) initializer->prog)) {
                                /* EEnsure has the established nullary init
                                 * protocol. Reuse its native uniform/typed
                                 * dispatcher without changing ordinary calls. */
                                fiEnvEnsureFun(expr.fiEnv);
                                return FOAM_NOp;
                        }
                        prog0 = fintClosureProgInfo(initializer);
                        env   = fintClosureLexEnv(initializer);
                        argc  = 0;
                }
                else if (tag == FOAM_CCall) {
                        fintGetByte(retType);   /* return type */
                        type = fintEval(&expr);
                        hardAssert((type == FOAM_Clos ||
                               type == FOAM_Word ) &&
                               (expr.fiClos != (FiClos) 0));
                        closure0 = expr.fiClos;
                        struct fintClosureEntry *entry = fintClosureEntry(closure0);
                        if (entry || fintKnownProgInfo((ProgInfo)closure0->prog)) {
                                /* Reuse the validated lookup. Interpreted legacy
                                 * handles and promoted entries identify the same
                                 * immutable program metadata. */
                                prog0 = entry ? entry->prog : (ProgInfo)closure0->prog;
                                env = fintClosureLexEnv(closure0);
                                /* Promotion supplies a native entry for compiled
                                 * callers; it does not require interpreted callers
                                 * to leave the interpreter. Retain the actual
                                 * lexical environment and the complete FOAM result
                                 * format through the existing interpreted path.
                                 * In particular, a cleanup-owning recursive call
                                 * must not add an unnecessary native bridge frame. */
                        }
                        else if (dataInput || ((optIsMustTailWanted() || fintBridgeEnabled) &&
                                 fintCompiledUniformClosure(closure0))) {
                                hardAssert(argc >= 2);
                                return fintEvalUniformCall(retDataObj, closure0,
                                                           argc - 2, retType,
                                                           resultFormat,dataInput);
                        }
                        else {
                                (void) fprintf(
                                        stderr,
                                        "unsupported compiled closure call from interpreter: no uniform entry\n");
                                abort();
                        }
                        argc -= 2;
                }
                else {
                        fintGetByte(retType);   /* return type */
                        fintTypedEval(&expr, FOAM_Prog);
                        prog0 = expr.progInfo;
                        fintTypedEval(&expr, FOAM_Env);
                        env = expr.fiEnv;
                        argc -= 3;
                }

                hardAssert(argc >= 0);
                union dataObj dataArgs[3];
                size_t inputBytes=prog0->dataInputCount<0 ? 0 : size_t(prog0->dataInputCount)*2*sizeof(FiWord);
                FiWord *input=inputBytes ? (FiWord*)alloca(inputBytes) : NULL;
                if(prog0->dataInputCount>=0) {
                        hardAssert(argc==3);
                        for(n=0;n<argc;++n) fintTypedEval(&dataArgs[n],FOAM_Word);
                        if(input) {
                                if(dataInput) {
                                        if(dataInput->count!=prog0->dataInputCount)
                                                comsgFatal(
                                                        NULL,
                                                        ALDOR_E_ExplicitMsg,
                                                        "DataType call/entry argument count mismatch");
                                        memcpy(input,dataInput->words,inputBytes);
                                }
                                else {
                                        memset(input, 0, inputBytes);
                                        fiDataBufferCapture(
                                                input, dataArgs[0].fiWord,
                                                prog0->dataInputCount);
                                }
                        }
                }
                stackAlloc(sp0, argc + PAR_OFFSET);
                oldStack = stack;

                fintDEBUG(fintCheckCallStack());

                for (n = 0; n < argc; n++) {
                        if(prog0->dataInputCount>=0) sp0[n+PAR_OFFSET]=dataArgs[n];
                        else {
                                type = fintEval(&par);
                                fintSet(type, sp0 + n + PAR_OFFSET,  par);
                        }
                }

                sp = sp0;
                stack = oldStack;

                stackFrameAlloc(argc);    /* creates a frame for argc param. */

                hardAssert(sp <= stack + stackCapacity(stack));

                fintDEBUG({int k;
                          if (tag == FOAM_CCall)
                                (void)fprintf(dbOut, "(CCall ");
                          else
                                (void)fprintf(dbOut, "(OCall ");
                           (void)fprintf(dbOut, "to %s in %s with par: ",
                                   prog0 ? prog0->name : "<compiled uniform>",
                                   prog0 ? prog0->unit->name : "<native>");
                           for (k = 0; k < argc; k++)
                                (void)fprintf(dbOut, "%p ", parValue(k).fiPtr);
                           (void)fprintf(dbOut, ")\n");
                   })

                stackFrameIp(bp) = ip;

                /* set globals and env for the call */
                prog = prog0;
                unit = prog->unit;
                tape = fintUnitTape(unit);
                labels = progInfoLabels(prog);
                labelFmt = progInfoLabelFmt(prog);
                ip = progInfoSeq(prog);

                if (progInfoLocsCount(prog))
                        stackAlloc(locValues, progInfoLocsCount(prog));

                fintInstallDataInput(input);

                nFluids = progInfoDFluidsCount(prog);

                if (nFluids) {
                        fintEnterFluidEnv(env, nFluids);
                        (void)fintStmt(retDataObj);
                        fiDynamicScopeUnwindTo(scopeBase);
                }
                else {
                        fintMakeActivationEnv(prog, env, closure0, &lexEnv, &lev0);

                        (void)fintRunTailChain(retDataObj, scopeBase, NULL);
                }
                softAssert(retType == progInfoRetType(prog));

                fintDEBUG(fintCheckCallStack());
                stackFrameFree();
                fintDEBUG(fintCheckCallStack());

                return resultFormat >= 0 ? FOAM_NOp : retType;
        }

        case FOAM_Glo:
                fintGetInt(fmt, n);

                hardAssert(n < fintUnitGlobsCount(unit));

                fintSet(globType(n), retDataObj, globValue(n));

                myType = globType(n);

                return myType;

        case FOAM_Loc:
                fintGetInt(fmt, n);

                hardAssert(progInfoFmtLoc(prog) &&
                       n < progInfoLocsCount(prog));

                fintSet(locType(n), retDataObj, locValue(n));

                myType = locType(n);

                return myType;

        case FOAM_Par:
                fintGetInt(fmt, n);

                hardAssert(progInfoFmtPar(prog) &&
                       n < progInfoParsCount(prog));

                fintSet(parType(n), retDataObj, parValue(n));

                myType = parType(n);

                return myType;

        case FOAM_Lex: {
                int lev;
                fintGetInt(fmt, lev);
                fintGetInt(fmt, n);
                FiEnv env = lexEnv;
                for (int i = 0; i < lev; ++i) env = env->next;
                int format = progInfoDEnv(prog)[lev];
                int type = lexType(lev, n);
                DataObj field = (DataObj)((char *)env->level +
                        fmtOffset(&fintUnitLexLevels(unit)[format].fmtLex[n]));
                fintLoadField(type, retDataObj, field);
                return type;
        }

        case FOAM_Fluid: {
                FiFluid         afluid;
                fintGetInt(fmt, n);

                hardAssert(n < fintUnitFluidsCount(unit));

                afluid = fiGetFluid(fluidId(n));
                if (foamFixedBitWidth(fluidType(n)) == 128) {
                        fintLoadField(fluidType(n), retDataObj,
                                      (DataObj) fiFluidValue(afluid));
                        return fluidType(n);
                }
                expr.fiWord = fiFluidValue(afluid);

                fintSet(fluidType(n), retDataObj, expr);

                myType = fluidType(n);

                return myType;
        }
/* !! */
        case FOAM_Env: {
                int     lev;

                fintGetInt(fmt, lev);

                switch (lev) {
                        case 0: retDataObj->fiEnv = lexEnv;
                                break;
                        case 1: retDataObj->fiEnv = lexEnv->next;
                                break;
                        case 2: retDataObj->fiEnv = lexEnv->next->next;
                                break;
                        case 3: retDataObj->fiEnv = lexEnv->next->next->next;
                                break;
                        case 4: retDataObj->fiEnv = lexEnv->next->next->next->next;
                                break;
                        default: {
                                FiEnv e = lexEnv;
                                int j;

                                for (j = 0; j < lev; j++)
                                        e = e->next;
                                retDataObj->fiEnv = e;
                                break;
                        }
                        }

                myType = FOAM_Env;

                return myType;
        }

        case FOAM_CEnv: {
                union dataObj           clos;

                fintTypedEval(&clos, FOAM_Clos);
                retDataObj->fiEnv = fintClosureLexEnv(clos.fiClos);
                myType = FOAM_Env;
                break;
        }

        case FOAM_CProg: {
                union dataObj           clos;

                fintTypedEval(&clos, FOAM_Clos);
                retDataObj->fiProgPos = fintClosureProgramValue(clos.fiClos);
                myType = FOAM_Prog;
                break;
        }

        case FOAM_EInfo: {
                union dataObj           env;

                fintTypedEval(&env, FOAM_Env);
                retDataObj->fiWord = (FiWord) (env.fiEnv->info);
                myType = FOAM_Word;
                break;
        }


        case FOAM_EEnv: {
                int     n;
                union dataObj   env;
                FiEnv   e;

                fintGetInt(fmt, n);
                fintTypedEval(&env, FOAM_Env);
                for (e = env.fiEnv; n; n--, e = e->next)
                        hardAssert(e);
                retDataObj->fiEnv = e;
                myType = FOAM_Env;
                break;
        }

        case FOAM_PRef: {
                int             n;
                union dataObj           expr;
                /* Luckily, fiProgGetInfo does not look too carefully at its arg */
                fintGetInt(fmt, n);
                assert(n==0);
                fintTypedEval(&expr, FOAM_Prog);
                retDataObj->fiWord = *fintProgramData(expr.fiProgPos);
                myType = FOAM_SInt;
                break;
        }
/* !! */
        case FOAM_PushEnv:
                fintGetInt(fmt, n);
                fintTypedEval(&expr, FOAM_Env);
                retDataObj->fiEnv = (FiEnv) fintAlloc(struct _FiEnv, 1);
                retDataObj->fiEnv->level = (Ptr)
                        fintAlloc(union dataObj, fintUnitLexsCount(unit, n));
                retDataObj->fiEnv->next = expr.fiEnv;
                retDataObj->fiEnv->info = (FiWord) NULL;

                myType = FOAM_Env;
                break;

        case FOAM_Clos: {
                union dataObj           env;
                union dataObj           prog0;

                fintTypedEval(&env, FOAM_Env);
                fintTypedEval(&prog0, FOAM_Prog);

                fintClosMake(retDataObj->fiClos, env, prog0);

                myType = FOAM_Clos;
                return myType;
        }
        case FOAM_Const:
                fintGetInt(fmt, n);

                hardAssert(n < fintUnitConstsCount(unit));

                fintSet(constType(n), retDataObj, constValue(n));

                myType = constType(n);

                return myType;

        case FOAM_Catch: {
                union dataObj   clos;
                union dataObj   nuffin;
                union dataObj  *rets;
                FiBool          ok;
                FiWord          val, exn = 0;


                /* Evaluate the catch expression */
                fintTypedEval(&clos, FOAM_Clos);
                (void)fintEval(&nuffin); /* ignore */


                /* Check that old-style catches are gone */
                hardAssert(fintCurrentFormat != emptyFormatSlot);


                /* Decide which type of try-block this is. */
                if (fintUnitLexsCount(unit,fintCurrentFormat) == 3) {
                        /* catch-with-value */
                        fintBlock(ok, val, exn, fintDoCall0(&clos, retDataObj));
                        rets = fintAlloc(union dataObj, 3);
                        rets[0].fiSInt  = ok;
                        rets[1].fiWord  = retDataObj->fiWord;
                        rets[2].fiWord  = exn;
                        retDataObj->ptr = rets;
                }
                else {
                        /* catch-with-no-value */
                        fintVoidBlock(ok, exn, fintDoCall0(&clos, retDataObj));
                        rets = fintAlloc(union dataObj, 2);
                        rets[0].fiSInt  = ok;
                        rets[1].fiWord  = exn;
                        retDataObj->ptr = rets;
                }


                /* Tell the caller where we've put our value */
                myType = FOAM_Ptr;
                break;
        }
        case FOAM_Cast: {
                /*
                 * The job of the FOAM cast instruction is to change the
                 * type under which a value is viewed. It is important
                 * that this operation DOES NOT alter the information
                 * associated with the value unless it cannot be avoided.
                 * Some loss of data is inevitable if we view DFlos as
                 * SFlos or SInts as Bools.
                 *
                 * For C-like coercions with information loss, such as
                 *
                 *     anInt  = (int)aDFlo;
                 *     anSFlo = (float)anInt;
                 *
                 * we use the built-in convert() operations instead of
                 * pretend. The FOAM cast instruction is not used for
                 * this kind of value manipulation.
                 */
                dataType        frType, toType;

                fintGetByte(toType);

                frType = fintEval(&expr);

                if (frType == FOAM_RepCell || toType == FOAM_RepCell) {
                        if (frType == toType)
                                *retDataObj = expr;
                        else if (toType == FOAM_RepCell) {
                                if (foamIsFixedBitType(frType))
                                        retDataObj->fiBits128 = fintBitsGet(&expr, frType);
                                else switch ((int)frType) {
#define FINT_REP_FROM(tag, member) case FOAM_##tag: \
        *retDataObj = fiRepCellFrom##tag(expr.member); break
                                FINT_REP_FROM(Word, fiWord);
                                FINT_REP_FROM(Box, fiBox);
                                FINT_REP_FROM(Bool, fiBool);
                                FINT_REP_FROM(Char, fiChar);
                                FINT_REP_FROM(Byte, fiByte);
                                FINT_REP_FROM(HInt, fiHInt);
                                FINT_REP_FROM(SInt, fiSInt);
                                FINT_REP_FROM(SFlo, fiSFlo);
                                FINT_REP_FROM(DFlo, fiDFlo);
#undef FINT_REP_FROM
                                        default:
                                                comsgFatal(
                                                        NULL,
                                                        ALDOR_E_ExplicitMsg,
                                                        "Unsupported RepCell source carrier");
                                        }
                        }
                        else if (foamIsFixedBitType(toType))
                                fintBitsSet(retDataObj, toType, expr.fiBits128);
                        else switch ((int)toType) {
#define FINT_REP_TO(tag, member) case FOAM_##tag: \
        retDataObj->member = fiRepCellTo##tag(expr); break
                        FINT_REP_TO(Word, fiWord);
                        FINT_REP_TO(Box, fiBox);
                        FINT_REP_TO(Bool, fiBool);
                        FINT_REP_TO(Char, fiChar);
                        FINT_REP_TO(Byte, fiByte);
                        FINT_REP_TO(HInt, fiHInt);
                        FINT_REP_TO(SInt, fiSInt);
                        FINT_REP_TO(SFlo, fiSFlo);
                        FINT_REP_TO(DFlo, fiDFlo);
#undef FINT_REP_TO
                                default:
                                        comsgFatal(
                                                NULL, ALDOR_E_ExplicitMsg,
                                                "Unsupported RepCell target carrier");
                                }
                        myType = toType;
                        break;
                }

                if (foamIsFixedBitType(frType) || foamIsFixedBitType(toType) ||
                    frType == FOAM_Box || toType == FOAM_Box) {
                        int fromWidth = frType == FOAM_Box
                                                ? FOAM_BOX_CARRIER_BITS
                                                : foamFixedBitWidth(frType);
                        int toWidth = toType == FOAM_Box
                                              ? FOAM_BOX_CARRIER_BITS
                                              : foamFixedBitWidth(toType);
                        FiBits128 bits = fiBitsFrom64(0);
                        if (foamIsFixedBitType(frType))
                                bits = fintBitsGet(&expr, frType);
                        else
                                switch ((int) frType) {
                                case FOAM_Box:
                                        bits.lo = expr.fiBox;
                                        break;
                                case FOAM_SFlo:
                                        if (toWidth != 32)
                                                comsgFatal(
                                                        NULL,
                                                        ALDOR_E_ExplicitMsg,
                                                        "unsupported SFlo bitcast width");
                                        bits.lo = fiBits32FromSFlo(expr.fiSFlo);
                                        break;
                                case FOAM_DFlo:
                                        if (toWidth != 64)
                                                comsgFatal(
                                                        NULL,
                                                        ALDOR_E_ExplicitMsg,
                                                        "unsupported DFlo bitcast width");
                                        bits.lo = fiBits64FromDFlo(expr.fiDFlo);
                                        break;
                                case FOAM_SInt:
                                        bits.lo = (FiWord) expr.fiSInt;
                                        break;
                                case FOAM_Word:
                                        bits.lo = expr.fiWord;
                                        break;
                                case FOAM_Byte:
                                        bits.lo = expr.fiByte;
                                        break;
                                case FOAM_Char:
                                        bits.lo = expr.fiChar;
                                        break;
                                case FOAM_Bool:
                                        bits.lo = expr.fiBool != 0;
                                        break;
                                case FOAM_HInt:
                                        bits.lo = (unsigned short) expr.fiHInt;
                                        break;
                                default:
                                        comsgFatal(
                                                NULL, ALDOR_E_ExplicitMsg,
                                                strPrintf(
                                                        "unsupported scalar bitcast source %d",
                                                        frType));
                                }
                        if (foamIsFixedBitType(toType))
                                fintBitsSet(retDataObj, toType, bits);
                        else
                                switch ((int) toType) {
                                case FOAM_Box:
                                        retDataObj->fiBox = (FiBox) bits.lo;
                                        break;
                                case FOAM_SFlo:
                                        if (fromWidth != 32)
                                                comsgFatal(
                                                        NULL,
                                                        ALDOR_E_ExplicitMsg,
                                                        "unsupported SFlo bitcast width");
                                        retDataObj->fiSFlo = fiSFloFromBits32(
                                                (FiBits32) bits.lo);
                                        break;
                                case FOAM_DFlo:
                                        if (fromWidth != 64)
                                                comsgFatal(
                                                        NULL,
                                                        ALDOR_E_ExplicitMsg,
                                                        "unsupported DFlo bitcast width");
                                        retDataObj->fiDFlo =
                                                fiDFloFromBits64(bits.lo);
                                        break;
                                case FOAM_SInt:
                                        retDataObj->fiSInt =
                                                fiBitsToSInt(bits.lo);
                                        break;
                                case FOAM_Word:
                                        retDataObj->fiWord = (FiWord) bits.lo;
                                        break;
                                case FOAM_Byte:
                                        retDataObj->fiByte = (FiByte) bits.lo;
                                        break;
                                case FOAM_Char:
                                        retDataObj->fiChar = (FiChar) bits.lo;
                                        break;
                                case FOAM_Bool:
                                        retDataObj->fiBool =
                                                bits.lo != 0 || bits.hi != 0;
                                        break;
                                case FOAM_HInt:
                                        retDataObj->fiHInt =
                                                fiBitsToHInt(bits.lo);
                                        break;
                                default:
                                        comsgFatal(
                                                NULL, ALDOR_E_ExplicitMsg,
                                                strPrintf(
                                                        "unsupported scalar bitcast target %d",
                                                        toType));
                                }
                        myType = toType;
                        break;
                }

                switch ((int)frType) {
                case FOAM_SFlo:
                        switch ((int)toType) {
                        case FOAM_SFlo:
                                retDataObj->fiSFlo = expr.fiSFlo;
                                break;
                        case FOAM_DFlo:
                                retDataObj->fiDFlo = expr.fiSFlo;
                                break;
                        case FOAM_SInt:
                        case FOAM_Word:
                                retDataObj->fiSInt = fiSFloToWord(expr.fiSFlo);
                                break;
                        case FOAM_HInt:
                                retDataObj->fiHInt = (FiHInt) expr.fiSFlo;
                                break;
                        default:
                                bug("FintEval: Cast from %d to %d unimplemented.", frType, toType);
                        }
                        break;
                case FOAM_DFlo:
                        switch ((int)toType) {
                        case FOAM_DFlo:
                                retDataObj->fiDFlo = expr.fiDFlo;
                                break;
                        case FOAM_SFlo:
                                retDataObj->fiSFlo = (FiSFlo) expr.fiDFlo;
                                break;
                        case FOAM_SInt:
                        case FOAM_Word:
                                retDataObj->fiSInt = (FiWord)
                                        fiBoxDFlo(expr.fiDFlo);
                                break;
                        case FOAM_HInt:
                                retDataObj->fiHInt = (FiHInt) expr.fiDFlo;
                                break;
                        default:
                                bug("FintEval: Cast from %d to %d unimplemented.", frType, toType);
                        }
                        break;
                case FOAM_SInt:
                        switch ((int)toType) {
                        case FOAM_Word:
                                retDataObj->fiWord = expr.fiSInt;
#if AXL_EDIT_1_1_12p6_18
                                goto castDone;
#endif
                        case FOAM_SFlo:
                                retDataObj->fiSFlo = fiWordToSFlo(expr.fiSInt);
                                goto castDone;
                        case FOAM_DFlo:
                                retDataObj->fiDFlo = fiUnBoxDFlo(expr.fiSInt);
                                goto castDone;
                        }
                        /* NO BREAK !*/
                case FOAM_Word:
                        switch ((int)toType) {
                        case FOAM_SInt:
                                retDataObj->fiSInt = expr.fiWord;
#if AXL_EDIT_1_1_12p6_18
                                goto castDone;
#endif
                        case FOAM_SFlo:
                                retDataObj->fiSFlo = fiWordToSFlo(expr.fiSInt);
                                goto castDone;
                        case FOAM_DFlo:
                                retDataObj->fiDFlo = fiUnBoxDFlo(expr.fiSInt);
                                goto castDone;
                        }
                        /* NO BREAK !*/
                default:{
                        int frSize = 0, toSize = 0;

                        hardAssert(toType != FOAM_SFlo &&
                               toType != FOAM_DFlo);
                        if (frType == FOAM_NOp && toType== FOAM_NOp) break;
                        fintGetTypeSize(frSize, frType);
                        fintGetTypeSize(toSize, toType);

                        /* $$ !! not portable */
                        if (frSize == sizeof(FiChar)) {
                                if (toSize == sizeof(FiChar))
                                        retDataObj->fiChar = expr.fiChar;

                                else if (toSize == sizeof(FiHInt))
                                        retDataObj->fiHInt = expr.fiChar;
                                else if (toSize == sizeof(FiWord))
                                        retDataObj->fiWord = expr.fiChar;
                                else
                                        bug("FintEval: Cast from %d to %d unimplemented.", frType, toType);

                        }
                        else if (frSize == sizeof(FiHInt)) {
                                if (toSize == sizeof(FiChar))
                                        retDataObj->fiChar = expr.fiHInt;
                                else if (toSize == sizeof(FiHInt))
                                        retDataObj->fiHInt = expr.fiHInt;

                                else if (toSize == sizeof(FiWord))
                                        retDataObj->fiWord = expr.fiHInt;
                                else
                                        bug("FintEval: Cast from %d to %d unimplemented.", frType, toType);
                        }
                        else if (frSize == sizeof(FiWord)) {
                                if (toSize == sizeof(FiChar))
                                        retDataObj->fiChar = (FiChar) expr.fiWord;
                                else if (toSize == sizeof(FiHInt))
                                        retDataObj->fiHInt = (FiHInt) expr.fiWord;
                                else if (toSize == sizeof(FiWord))
                                        retDataObj->fiWord = expr.fiWord;

                                else
                                        bug("FintEval: Cast from %d to %d unimplemented.", frType, toType);
                        }
                        else
                                bug("FintEval: Cast from %d to %d unimplemented.", frType, toType);

                        break;
                        }
                }
        castDone:
                myType = toType;

                return myType;
        }

        case FOAM_Nil: {
                retDataObj->_fiNil = (FiNil) 0;
                myType = FOAM_Nil;
                return myType;
        }

        case FOAM_Char:
        case FOAM_Byte:
                fintGetByte(n);
                retDataObj->fiByte = (FiByte) n;
                myType = tag;
                return myType;

        case FOAM_Bool:
                fintGetByte(n);
                retDataObj->fiBool = (FiByte) n;
                myType = tag;
                return myType;

        case FOAM_HInt:
                fintGetHInt(n);
                retDataObj->fiHInt = (FiHInt)n;
                /* fintGetHInt(retDataObj->fiHInt); */
                myType = FOAM_HInt;
                return myType;

        case FOAM_SInt:
                fintGetSInt(retDataObj->fiSInt);
                myType = FOAM_SInt;
                return myType;

        case FOAM_BInt: {
                bool    neg;
                U16     static_data[4];
                U16     *data;
                int     slen, bi;
                long n;

                fintGetByte(neg);
                fintGetInt(fmt, slen);
                data = (slen <= 4) ? static_data :
                        (U16*) stoAlloc(OB_Other, slen*sizeof(int));

                for (bi = 0; bi < slen; bi++) {
                        fintGetHInt(n);
                        data[bi] = (U16)n;
                }
                retDataObj->fiBInt = (FiBInt) bintFrPlacevS((bool) neg,
                                                            slen, data);
                if (slen > 4)
                        stoFree(data);
                myType = FOAM_BInt;
                return myType;
        }

        case FOAM_SFlo:
                retDataObj->fiSFlo = (FiSFlo) fintRdSFloat();
                myType = FOAM_SFlo;
                return myType;

        case FOAM_DFlo:
                retDataObj->fiDFlo = (FiDFlo) fintRdDFloat();
                myType = FOAM_DFlo;
                return myType;

        case FOAM_BVal: /* Nullary builtin values share the existing selector tape. */
        case FOAM_BCall:
                myType = fintEvalBCall(retDataObj,argc);
                return myType;

       case FOAM_Arr: {
                int i;

                fintGetByte(type);
                argc--;

                switch ((int)type) {

                case FOAM_Char:
                        retDataObj->fiArr = (Ptr) fiArrNew_Char(argc+1);
                        break;

/* Now we create only array of chars */
#ifdef FALSE
                case FOAM_Bool:
                        retDataObj->fiArr = (Ptr) fiArrNew_Bool(argc+1);
                        break;
                case FOAM_Byte:
                        retDataObj->fiArr = (Ptr) fiArrNew_Byte(argc+1);
                        break;
                case FOAM_HInt:
                        retDataObj->fiArr = (Ptr) fiArrNew_HInt(argc+1);
                        break;
                case FOAM_SInt:
                        retDataObj->fiArr = (Ptr) fiArrNew_SInt(argc+1);
                case FOAM_SFlo:
                        retDataObj->fiArr = (Ptr) fiArrNew_SFlo(argc+1);
                        break;
                case FOAM_DFlo:
                        retDataObj->fiArr = (Ptr) fiArrNew_DFlo(argc+1);
                        break;
                case FOAM_Word:
                        retDataObj->fiArr = (Ptr) fiArrNew_Word(argc+1);
                        break;
#endif
                default:
                        bug("fintEval: array of type %d unimplemented", type);
                }

                for (n = 0; n < argc; n++) {
                        fintGetSInt(i);
                        /* fintASetElem(type, retDataObj, n, expr); !!*/
                        ((char *)(retDataObj->fiArr))[n] = charFrAscii(i);
                }
                ((char *)(retDataObj->fiArr))[argc] = '\0';

                myType = FOAM_Arr;
                break;
        }

        case FOAM_ANew:
                fintGetByte(type);
                fintEvalIndex(&expr);
                if (foamIsPointerFreeRepresentation(type)) {
                        retDataObj->fiArr = fiArrNewScalar(expr.fiSInt * fintStorageSize(type));
                        myType = FOAM_Arr;
                        break;
                }

                switch ((int)type) {
                case FOAM_BInt:
                        retDataObj->fiArr = (Ptr) fiArrNew_BInt(expr.fiSInt);
                        break;
                case FOAM_Word:
                        retDataObj->fiArr = (Ptr) fiArrNew_Word(expr.fiSInt);
                        break;
                case FOAM_Box:
                        retDataObj->fiArr = (Ptr) fiArrNew_Box(expr.fiSInt);
                        break;
                case FOAM_Env:
                        retDataObj->fiArr = (Ptr) fiArrNew_Env(expr.fiSInt);
                        break;
                case FOAM_Clos:
                        retDataObj->fiArr = (Ptr) fiArrNew_Clos(expr.fiSInt);
                        break;
                case FOAM_Rec:
                        retDataObj->fiArr = (Ptr) fiArrNew_Rec(expr.fiSInt);
                        break;
                case FOAM_Ptr:
                        retDataObj->fiArr = (Ptr) fiArrNew_Ptr(expr.fiSInt);
                        break;
                case FOAM_Arr:
                        retDataObj->fiArr = (Ptr) fiArrNew_Arr(expr.fiSInt);
                        break;
                case FOAM_RRec:
                        retDataObj->fiArr = (Ptr) fiArrNew_RRec(expr.fiSInt);
                        break;
                case FOAM_TR:
                        retDataObj->fiArr = (Ptr) fiArrNew_TR(expr.fiSInt);
                        break;
                default:
                        bug("fintEval: array of type %d unimplemented", type);
                }

                myType = FOAM_Arr;
                break;

        case FOAM_AElt: {
                union dataObj           elem;

                fintGetByte(type);
                fintEvalIndex(&elem);
                fintTypedEval(&expr, FOAM_Arr);

                fintAGetElem(type, retDataObj, &expr, elem.fiSInt);

                myType = type;

                break;
        }

        case FOAM_RRElt: {
                FiSInt field;
                union dataObj format, record;

                fintGetInt(fmt, field);
                fintTypedEval(&format, FOAM_Word);
                fintTypedEval(&record, FOAM_RRec);
                FiSInt *offsets = (FiSInt *)format.fiWord;
                if (!offsets || field < 0 || field >= offsets[-1])
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "raw record field index out of range");
                retDataObj->fiWord = fiRawRecordElt(record.fiPtr, field, offsets);

                myType = FOAM_Word;
                break;
        }

        case FOAM_RRNew: {
                FiSInt fields;
                union dataObj format;

                fintGetInt(fmt, fields);
                fintTypedEval(&format, FOAM_Word);
                FiSInt *offsets = (FiSInt *)format.fiWord;
                if (!offsets || fields < 0 || fields != offsets[-1])
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "raw record format does not match field count");
                retDataObj->fiPtr = fiRawRecordNew(fields, offsets);

                myType = FOAM_RRec;
                break;
        }

        case FOAM_RNew: {
                long i, bSize;

                fintGetInt(fmt, n);

                hardAssert(fintUnitLexsCount(unit, n));

                retDataObj->fiRec = (FiRec)
                        stoAlloc(OB_Other, fintUnitFmtSize(unit,n));

                bSize = fintUnitFmtSize(unit, n);
                for (i = 0; i < bSize; i++)
                         ((UByte *) retDataObj->fiRec)[i] = 0;

                myType = FOAM_Rec;
                break;
        }
        case FOAM_RElt: {
                int slot;

                fintGetInt(fmt, n);
                fintTypedEval(&expr, FOAM_Rec);
                fintGetInt(fmt, slot);

                type = fmtType0(n, slot);

                assert((DataObj)(expr.fiRec) != NULL);

                fintLoadField(type, retDataObj, (char *)expr.fiRec +
                        fmtOffset(&fintUnitLexLevels(unit)[n].fmtLex[slot]));

                myType = type;

                break;
        }

        case FOAM_TRNew: {
                int isz, asz, sz;
                fintGetInt(fmt, n);
                fintEvalIndex(&expr);
                hardAssert(fintUnitLexsCount(unit, n));

                sz  = fintUnitLexsCount(unit,n) - 1;
                isz = lexFormat(n, int0);
                asz = sz - isz;
                CBool pointerFree = true;
                for (int i=1; i<fintUnitLexsCount(unit,n); ++i)
                        if (!foamIsPointerFreeRepresentation(fmtType0(n,i))) pointerFree=false;
                retDataObj->fiTR = (FiTR)
                        stoAlloc(pointerFree ? STO_SCALAR_CODE : OB_Other, fintUnitFmtSize(unit,n) +
                                  fintUnitLexLevels(unit)[n].tailStride * expr.fiSInt);

                myType = FOAM_TR;
                break;
        }
        case FOAM_IRElt: {
                int slot;

                fintGetInt(fmt, n);
                fintTypedEval(&expr, FOAM_TR);
                fintGetInt(fmt, slot);

                type = fmtType0(n, slot + 1);

                assert((DataObj)(expr.fiTR) != NULL);

                fintLoadField(type, retDataObj, (char *)expr.fiTR +
                        fmtOffset(&fintUnitLexLevels(unit)[n].fmtLex[slot+1]));

                myType = type;

                break;
        }

        case FOAM_TRElt: {
                union dataObj idx;
                long slot;
                int isz, asz, sz;
                fintGetInt(fmt, n);
                fintTypedEval(&expr, FOAM_TR);
                fintEvalIndex(&idx);
                fintGetInt(fmt, slot);
                sz  = fintUnitLexsCount(unit,n) - 1;
                isz = lexFormat(n, int0);
                asz = sz - isz;

                type = fmtType0(n, slot+isz+1);
                fintLoadField(type, retDataObj, (char *)expr.fiTR +
                        fintUnitLexLevels(unit)[n].tailOffset +
                        fintUnitLexLevels(unit)[n].tailStride * idx.fiSInt +
                        fmtOffset(&fintUnitLexLevels(unit)[n].fmtLex[slot+isz+1]));

                myType = type;

                break;
        }

        case FOAM_EElt: {
                int format, lev, n, i;
                FiEnv           env;

                fintGetInt(fmt, format);
                fintTypedEval(&expr, FOAM_Env);
                fintGetInt(fmt, lev);
                fintGetInt(fmt, n);

                env = expr.fiEnv;
                for (i = 0; i < lev; i++) {
                        env = env->next;
                        hardAssert(env);
                }

                type = fmtType0(format, n);
                /* !! now the offset is ignored */
                fintLoadField(type, retDataObj, (char *)env->level +
                        fmtOffset(&fintUnitLexLevels(unit)[format].fmtLex[n]));

                myType = type;

                break;
        }

        case FOAM_MFmt: {
                /* Save the existing format */
                int format = fintCurrentFormat;

                fintGetInt(fmt, fintCurrentFormat);
                // A scalar tuple must agree with the enclosing physical format.
                auto scalarStart=ip;
                int childTag,childFmt,childArgc;
                fintGetTagFmtArgc(childTag,childFmt,childArgc);
                while(childTag==FOAM_NonAssoc)
                        fintGetTagFmtArgc(childTag,childFmt,childArgc);
                if(childTag==FOAM_BCall) {
                        unsigned selector;
                        fintGetHInt(selector);
                        FoamOpInfo info{};
                        if(selector>=FOAM_BVAL_LIMIT) {
                                if(!foamOpInfo(selector,info) || info.resultCount()<2
                                   || fintCurrentFormat<=0 || fintCurrentFormat>=fintUnitLexLevelsCount(unit)
                                   || fintUnitLexsCount(unit,fintCurrentFormat)!=int(info.resultCount()))
                                        comsgFatal(NULL,ALDOR_E_ExplicitMsg,"scalar operation result format mismatch");
                                for(unsigned i=0;i<info.resultCount();++i)
                                        if(fmtType0(fintCurrentFormat,i)!=info.result(i).type)
                                                comsgFatal(
                                                        NULL,
                                                        ALDOR_E_ExplicitMsg,
                                                        "scalar operation result format mismatch");
                        }
                }
                ip=scalarStart;
                dataType tupleType = fintEval(&expr, fintCurrentFormat);
                /* Retain fintTypedEval's debug check at the explicit-format
                 * boundary as well as its historical Word/Nil allowances. */
                assert(tupleType == FOAM_NOp || tupleType == FOAM_Word ||
                       tupleType == FOAM_Nil);
                retDataObj->mFmt = (MFmt) stoAlloc(OB_Other, sizeof(struct mFmt));

                retDataObj->mFmt->fmt = fintCurrentFormat;
                retDataObj->mFmt->values = expr.ptr;
                myType = FOAM_NOp;

                /* Restore the old format */
                fintCurrentFormat = format;
                break;
        }
        case FOAM_Values:
                if (argc) {
                        retDataObj->ptr = fintAlloc(union dataObj, argc);

                        for (n = 0; n < argc; n++)
                                (void)fintEval(retDataObj->ptr + n);
                }
                else
                        retDataObj->ptr = 0;

                myType = FOAM_NOp;

                break;

        case FOAM_RRFmt: {
                FiProgPos     valuesPos = ip;
                int           valuesTag, valuesFmt, fields;
                union dataObj values;

                fintGetTagFmtArgc(valuesTag, valuesFmt, fields);
                if (valuesTag != FOAM_Values || fields < 0 ||
                    fields > std::numeric_limits<int>::max() - 2)
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "invalid raw record format");
                (void) valuesFmt;
                ip = valuesPos;
                fintTypedEval(&values, FOAM_NOp);

                // Preserve the vector count beside the offsets so dynamic
                // RRNew/RRElt accesses can reject malformed field indices.
                FiSInt *storage = (FiSInt *) stoAlloc(
                        OB_Other, sizeof(FiSInt) * size_t(fields + 2));
                storage[0] = fields;
                FiSInt *offsets = storage + 1;
                FiSInt  total = 0;
                for (int i = 0; i < fields; ++i) {
                        FiSInt size = values.ptr[i].fiSInt;
                        if (size < 0 ||
                            total > std::numeric_limits<FiSInt>::max() - size)
                                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                           "invalid raw record field size");
                        offsets[i] = total;
                        total += size;
                }
                offsets[fields] = total;
                retDataObj->fiWord = (FiWord) offsets;
                myType = FOAM_Word;
                break;
        }

        case FOAM_PCall: {
                union dataObj   expr1, expr2, expr3, expr4;
                fintGetInt(fmt, n);  /* protocol */
                fintGetByte(type);
                (void)fintEval(&expr);

                switch ((int)expr.fiSInt) {
                case FINT_FOREIGN_fiFluidCell:
                        fintTypedEval(&expr1, FOAM_Word);
                        retDataObj->fiWord = fiFluidCell(expr1.fiWord);
                        break;
                case FINT_FOREIGN_fputs:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Word);
                        retDataObj->fiWord = (FiWord)
                            fputs((char *) expr1.fiArr, (FILE *) expr2.fiWord);
                        break;
                case FINT_FOREIGN_fputss:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_SInt);
                        fintTypedEval(&expr3, FOAM_SInt);
                        fintTypedEval(&expr4, FOAM_Word);
                        retDataObj->fiSInt = (FiSInt)
                            fputss((char *) expr1.fiArr,
                            (int)expr2.fiSInt,(int) expr3.fiSInt, (FILE *) expr4.fiWord);
                        break;
                case FINT_FOREIGN_fgetss:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_SInt);
                        fintTypedEval(&expr3, FOAM_SInt);
                        fintTypedEval(&expr4, FOAM_Word);
                        retDataObj->fiSInt = (FiSInt)
                            fgetss((char *) expr1.fiArr,
                            (int)expr2.fiSInt, (int)expr3.fiSInt, (FILE *) expr4.fiWord);
                        break;
                case FINT_FOREIGN_isatty:
                        fintTypedEval(&expr1, FOAM_SInt);
                        retDataObj->fiSInt =
                                (FiSInt) isatty((int) expr1.fiSInt);
                        break;
                case FINT_FOREIGN_fileno:
                        fintTypedEval(&expr1, FOAM_Ptr);
                        retDataObj->fiSInt = (FiSInt) fileno((FILE *) expr1.fiPtr);
                        break;
                case FINT_FOREIGN_stdinFile:
                        retDataObj->fiWord = (FiWord) stdinFile();
                        break;
                case FINT_FOREIGN_stdoutFile:
                        retDataObj->fiWord = (FiWord) stdoutFile();
                        break;
                case FINT_FOREIGN_stderrFile:
                        retDataObj->fiWord = (FiWord) stderrFile();
                        break;
                case FINT_FOREIGN_formatSInt:
                        fintTypedEval(&expr1, FOAM_SInt);
                        retDataObj->fiWord =(FiWord)formatSInt(expr1.fiSInt);
                        break;
                case FINT_FOREIGN_formatBInt:
                        fintTypedEval(&expr1, FOAM_BInt);
                        retDataObj->fiWord =(FiWord)formatBInt(expr1.fiBInt);
                        break;
                case FINT_FOREIGN_formatSFloat:
                        fintTypedEval(&expr1, FOAM_SFlo);
                        retDataObj->fiWord =(FiWord)formatSFloat(expr1.fiSFlo);
                        break;
                case FINT_FOREIGN_formatDFloat:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiWord =(FiWord)formatDFloat(expr1.fiDFlo);
                        break;

                /* Old debugging system */
                case FINT_FOREIGN_fiGetDebugVar:
                        retDataObj->fiWord = fiGetDebugVar();
                        break;
                case FINT_FOREIGN_fiSetDebugVar:
                        fintTypedEval(&expr1, FOAM_Word);
                        fiSetDebugVar(expr1.fiWord);
                        retDataObj->fiWord = (FiWord) 0;
                        break;

                /* New debugging system */
                case FINT_FOREIGN_fiGetDebugger:
                        fintTypedEval(&expr1, FOAM_SInt);
                        retDataObj->fiClos =
                                (FiClos)fiGetDebugger((FiDbgTag) expr1.fiSInt);
                        break;
                case FINT_FOREIGN_fiSetDebugger:
                        fintTypedEval(&expr1, FOAM_SInt);
                        fintTypedEval(&expr2, FOAM_Clos);
                        fiSetDebugger((FiDbgTag) expr1.fiSInt, (FiWord)expr2.fiClos);
                        retDataObj->fiWord = (FiWord) 0;
                        break;

                case FINT_FOREIGN_fputc:
                        fintTypedEval(&expr1, FOAM_SInt);
                        fintTypedEval(&expr2, FOAM_Word);
                        retDataObj->fiWord = (FiWord)
                            fputc((int)expr1.fiSInt, (FILE *) expr2.fiWord);
                        break;

                case FINT_FOREIGN_fgets:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_SInt);
                        fintTypedEval(&expr3, FOAM_Word);
                        retDataObj->fiWord = (FiWord) fgets(
                                (char *) expr1.fiArr, (int) expr2.fiSInt,
                                (FILE *) expr3.fiWord);
                        break;

                case FINT_FOREIGN_fiPowf:
                        /* fiPowf is the FOAM word-carrier adapter, not the
                         * native C powf signature.  Preserve that interface
                         * in the interpreter as well. */
                        fintTypedEval(&expr1, FOAM_Word);
                        fintTypedEval(&expr2, FOAM_Word);
                        retDataObj->fiWord = fiPowf(expr1.fiWord, expr2.fiWord);
                        break;

                case FINT_FOREIGN_fiSystemVoid: {
                        fintTypedEval(&expr1, FOAM_Word);
                        [[maybe_unused]] int status = system((char *) expr1.fiWord);
                        break;
                }

                case FINT_FOREIGN_sqrt:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            sqrt(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_pow:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        fintTypedEval(&expr2, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            pow(expr1.fiDFlo, expr2.fiDFlo);
                        break;

                case FINT_FOREIGN_log:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            log(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_log10:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            log10(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_exp:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            exp(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_sin:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            sin(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_cos:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            cos(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_tan:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            tan(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_sinh:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            sinh(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_cosh:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            cosh(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_tanh:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            tanh(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_asin:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            asin(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_acos:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            acos(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_atan:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            atan(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_atan2:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        fintTypedEval(&expr2, FOAM_DFlo);
                        retDataObj->fiDFlo = (FiDFlo)
                            atan2(expr1.fiDFlo, expr2.fiDFlo);
                        break;

                case FINT_FOREIGN_fopen:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Arr);
                        retDataObj->fiWord = (FiWord)
                            fopen((char *)expr1.fiArr, (char *)expr2.fiArr);
                        break;

                case FINT_FOREIGN_fclose:
                        fintTypedEval(&expr1, FOAM_Word);
                        retDataObj->fiSInt = (FiSInt)
                            fclose((FILE*)expr1.fiWord);
                        break;

                case FINT_FOREIGN_fflush:
                        fintTypedEval(&expr1, FOAM_Word);
                        retDataObj->fiSInt = (FiSInt)
                            fflush((FILE*)expr1.fiWord);
                        break;

                case FINT_FOREIGN_fiFflush:
                        fintTypedEval(&expr1, FOAM_Word);
                        fiFflush(expr1.fiWord);
                        break;

                case FINT_FOREIGN_fgetc:
                        fintTypedEval(&expr1, FOAM_Word);
                        retDataObj->fiSInt = (FiSInt)
                            fgetc((FILE *)expr1.fiWord);
                        break;

                case FINT_FOREIGN_fseek:
                        fintTypedEval(&expr1, FOAM_Word);
                        fintTypedEval(&expr2, FOAM_Word);
                        fintTypedEval(&expr3, FOAM_Word);
                        retDataObj->fiSInt = (FiSInt)
                                fseek((FILE *)expr1.fiWord,
                                        expr2.fiWord,
                                        expr3.fiWord);
                        break;

                case FINT_FOREIGN_ftell:
                        fintTypedEval(&expr1, FOAM_Word);
                        retDataObj->fiSInt = (FiSInt)ftell((FILE *)expr1.fiWord);
                        break;

                case FINT_FOREIGN_strLength:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            strLength((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_fiStrHash:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            strHash((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_fiDoubleHexPrintToString:
                        fintTypedEval(&expr1, FOAM_Word);
                        retDataObj->fiWord = (FiWord)
                            fiDoubleHexPrintToString(expr1.fiWord);
                        break;

                case FINT_FOREIGN_fiInitialiseFpu:
                        fiInitialiseFpu();
                        /* we lie ... */
                        retDataObj->fiSInt = 0;
                        break;

                case FINT_FOREIGN_fiIeeeGetRoundingMode:
                        retDataObj->fiWord = (FiWord)
                            fiIeeeGetRoundingMode();
                        break;

                case FINT_FOREIGN_fiIeeeSetRoundingMode:
                        fintTypedEval(&expr1, FOAM_Word);
                        retDataObj->fiWord = (FiWord)
                            fiIeeeSetRoundingMode(expr1.fiWord);
                        break;

                case FINT_FOREIGN_fiIeeeGetExceptionStatus:
                        retDataObj->fiWord = (FiWord)
                            fiIeeeGetExceptionStatus();
                        break;

                case FINT_FOREIGN_fiIeeeSetExceptionStatus:
                        fintTypedEval(&expr1, FOAM_Word);
                        retDataObj->fiWord = (FiWord)
                            fiIeeeSetExceptionStatus(expr1.fiWord);
                        break;

                case FINT_FOREIGN_fiIeeeGetEnabledExceptions:
                        retDataObj->fiWord = (FiWord)
                            fiIeeeGetEnabledExceptions();
                        break;

                case FINT_FOREIGN_fiIeeeSetEnabledExceptions:
                        fintTypedEval(&expr1, FOAM_Word);
                        retDataObj->fiWord = (FiWord)
                            fiIeeeSetEnabledExceptions(expr1.fiWord);
                        break;

                case FINT_FOREIGN_fiDFloMantissa:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiBInt = (FiBInt)
                            fiDFloMantissa(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_fiDFloExponent:
                        fintTypedEval(&expr1, FOAM_DFlo);
                        retDataObj->fiBInt = (FiBInt)
                            fiDFloExponent(expr1.fiDFlo);
                        break;

                case FINT_FOREIGN_fiSFloMantissa:
                        fintTypedEval(&expr1, FOAM_SFlo);
                        retDataObj->fiBInt = (FiBInt)
                            fiSFloMantissa(expr1.fiSFlo);
                        break;

                case FINT_FOREIGN_fiSFloExponent:
                        fintTypedEval(&expr1, FOAM_SFlo);
                        retDataObj->fiBInt = (FiBInt)
                            fiSFloExponent(expr1.fiSFlo);
                        break;


                /* ------ Operating System Interface ------- */

                case FINT_FOREIGN_osRun:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            osRun((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_osRunConcurrent:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Word);
                        fintTypedEval(&expr3, FOAM_Word);
                        fintTypedEval(&expr4, FOAM_Word);
                        retDataObj->fiSInt = (FiSInt)
                            osRunConcurrent((MutString) expr1.fiArr,
                                            (FILE **) expr2.fiWord,
                                            (FILE **) expr3.fiWord,
                                            (FILE **) expr4.fiWord);
                        break;

                case FINT_FOREIGN_osRunQuoteArg:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Word);
                        retDataObj->fiSInt = (FiSInt)
                            osRunQuoteArg((MutString) expr1.fiArr,
                                            (int (*)(int)) expr2.fiWord);
                        break;

                case FINT_FOREIGN_osCpuTime:
                        retDataObj->fiSInt = (FiSInt) osCpuTime();
                        break;

                case FINT_FOREIGN_osDate:
                        retDataObj->fiArr = (FiArr) osDate();
                        break;

                case FINT_FOREIGN_osGetEnv:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiArr = (FiArr)
                            osGetEnv((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_osPutEnv:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            osPutEnv((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_osPutEnvIsKept:
                        retDataObj->fiBool = (FiBool)
                                osPutEnvIsKept();
                        break;

                case FINT_FOREIGN_osCurDirName:
                        retDataObj->fiArr = (FiArr)
                            osCurDirName();
                        break;
                case FINT_FOREIGN_osTmpDirName:
                        retDataObj->fiArr = (FiArr)
                            osTmpDirName();
                        break;

                case FINT_FOREIGN_osFnameDirEqual:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Arr);
                        retDataObj->fiBool = (FiBool)
                            osFnameDirEqual((MutString) expr1.fiArr,
                                            (MutString) expr2.fiArr);
                        break;
                case FINT_FOREIGN_osSubdir:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Arr);
                        fintTypedEval(&expr3, FOAM_Arr);
                        osSubdir((MutString) expr1.fiArr,
                                 (MutString) expr2.fiArr,
                                 (MutString) expr3.fiArr);
                        break;

                case FINT_FOREIGN_osSubdirLength:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            osSubdirLength((MutString) expr1.fiArr,
                                            (MutString) expr2.fiArr);
                        break;

                case FINT_FOREIGN_osFnameParse:
                        fintTypedEval(&expr1, FOAM_Word);
                        fintTypedEval(&expr2, FOAM_Arr);
                        fintTypedEval(&expr3, FOAM_Arr);
                        fintTypedEval(&expr4, FOAM_Arr);
                        osFnameParse((MutString *) expr1.fiArr,
                                     (MutString) expr2.fiArr,
                                     (MutString) expr3.fiArr,
                                     (MutString) expr4.fiArr);
                        break;

                case FINT_FOREIGN_osFnameParseSize:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            osFnameParseSize((MutString) expr1.fiArr,
                                             (MutString) expr2.fiArr);
                        break;

                case FINT_FOREIGN_osFnameUnparse:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Word);
                        fintTypedEval(&expr3, FOAM_Bool);
                        retDataObj->fiSInt = (FiSInt)
                            osFnameUnparse((MutString) expr1.fiArr,
                                            (MutString *) expr2.fiWord,
                                           (bool)expr3.fiBool);
                        break;

                case FINT_FOREIGN_osFnameUnparseSize:
                        fintTypedEval(&expr1, FOAM_Word);
                        fintTypedEval(&expr2, FOAM_Bool);
                        retDataObj->fiSInt = (FiSInt)
                            osFnameUnparseSize((MutString *) expr1.fiWord,
                                               (bool)expr2.fiBool);
                        break;

                case FINT_FOREIGN_osFnameTempSeed:
                        retDataObj->fiSInt = (FiSInt)
                                osFnameTempSeed();
                        break;
                case FINT_FOREIGN_osFnameTempDir:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiArr = (FiArr)
                            osFnameTempDir((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_osIsInteractive:
                        fintTypedEval(&expr1, FOAM_Word);
                        retDataObj->fiBool = (FiBool)
                            osIsInteractive((FILE *) expr1.fiWord);
                        break;

                case FINT_FOREIGN_osFileRemove:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            osFileRemove((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_osFileRename:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            osFileRename((MutString) expr1.fiArr,
                                            (MutString) expr2.fiArr);
                        break;

                case FINT_FOREIGN_osFileIsThere:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiBool = (FiBool)
                            osFileIsThere((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_osFileHash:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            osFileHash((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_osFileSize:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            osFileSize((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_osDirIsThere:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiBool = (FiBool)
                            osDirIsThere((MutString) expr1.fiArr);
                        break;

                case FINT_FOREIGN_osDirSwap:
                        fintTypedEval(&expr1, FOAM_Arr);
                        fintTypedEval(&expr2, FOAM_Arr);
                        fintTypedEval(&expr3, FOAM_SInt);

                        retDataObj->fiSInt = (FiSInt)
                            osDirSwap((MutString) expr1.fiArr,
                                      (MutString) expr2.fiArr,
                                      (FiSInt) expr3.fiSInt);
                        break;

                case FINT_FOREIGN_osIncludePath:
                        retDataObj->fiArr = (FiArr)
                            osIncludePath();
                        break;
                case FINT_FOREIGN_osLibraryPath:
                        retDataObj->fiArr = (FiArr)
                            osLibraryPath();
                        break;
                case FINT_FOREIGN_osExecutePath:
                        retDataObj->fiArr = (FiArr)
                            osExecutePath();
                        break;

                case FINT_FOREIGN_osPathLength:
                        fintTypedEval(&expr1, FOAM_Arr);
                        retDataObj->fiSInt = (FiSInt)
                            osPathLength((MutString) expr1.fiArr);
                        break;
                case FINT_FOREIGN_osPathParse:
                        fintTypedEval(&expr1, FOAM_Word);
                        fintTypedEval(&expr2, FOAM_Arr);
                        fintTypedEval(&expr3, FOAM_Arr);
                        osPathParse((MutString *) expr1.fiWord,
                                    (MutString) expr2.fiArr,
                                    (MutString) expr3.fiArr);
                        break;
                case FINT_FOREIGN_gcTimer: {
                        retDataObj->fiWord = (FiWord) gcTimer();
                        break;
                        }
                case FINT_FOREIGN_fiRaiseException: {
                        fintTypedEval(&expr1, FOAM_Word);
                        fiRaiseException(expr1.fiWord);
                        break;
                        }
                case FINT_FOREIGN_osAllocShow: {
                        osAllocShow();
                        break;
                        }
                case FINT_FOREIGN_osAlloc: {
                        fintTypedEval(&expr1, FOAM_Ptr);
                        retDataObj->fiPtr = osAlloc((unsigned long *)expr1.fiPtr);
                        break;
                        }
                case FINT_FOREIGN_osFree: {
                        fintTypedEval(&expr1, FOAM_Ptr);
                        osFree((FiPtr)expr1.fiPtr);
                        break;
                        }
                case FINT_FOREIGN_osMemMap: {
                        fintTypedEval(&expr1, FOAM_SInt);
                        retDataObj->fiArr = (FiArr)osMemMap((int)expr1.fiSInt);
                        break;
                        }
                default:
                        /* Pity we can't get the PCall name ... */
                        bug("fintEval: %s PCall (called from <%s> in [%s])\n",
                                (expr.fiSInt) == -1 ?
                                        "undeclared" : "unimplemented",
                                prog->name, prog->unit->name);
                }

                myType = type;
                break;
        }

        default:
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                    strPrintf("unsupported interpreter FOAM instruction %s in %s; normalized input with Return required",
                              foamInfo(tag).str, prog->name));
                NotReached(myType = FOAM_Nil);
        }

        return myType;
}

/* Store in retDataObj a reference to a global, a local, a lexVar, ...
 * NOTE: here retDataType != NULL
 */
local dataType
fintGetReference(Ref pDataObj)
{
        int fmt, tag, n, argc;
        dataType myType = 0;

        fintGetTagFmt(tag, fmt);

        switch (tag) {
        case FOAM_Glo:
                fintGetInt(fmt, n);

                hardAssert(n < fintUnitGlobsCount(unit));

                *pDataObj = &(globValue(n));
                myType = globType(n);
                break;

        case FOAM_Loc:

                fintGetInt(fmt, n);

                hardAssert(progInfoFmtLoc(prog) &&
                       n < progInfoLocsCount(prog));

                *pDataObj = &(locValue(n));
                myType = locType(n);
                break;

        case FOAM_Par:

                fintGetInt(fmt, n);

                hardAssert(progInfoFmtPar(prog) &&
                       n < progInfoParsCount(prog));

                *pDataObj = &(parValue(n));
                myType = parType(n);
                break;

        case FOAM_Lex: {
                int lev;
                fintGetInt(fmt, lev);
                fintGetInt(fmt, n);
                FiEnv env = lexEnv;
                for (int i = 0; i < lev; ++i) env = env->next;
                int format = progInfoDEnv(prog)[lev];
                int type = lexType(lev, n);
                DataObj field = (DataObj)((char *)env->level +
                        fmtOffset(&fintUnitLexLevels(unit)[format].fmtLex[n]));
                *pDataObj = field;
                return type;
        }

        case FOAM_Fluid: {
                FiFluid         afluid;
                fintGetInt(fmt, n);

                hardAssert(n < fintUnitFluidsCount(unit));

                afluid = fiGetFluid(fluidId(n));

                *pDataObj = foamFixedBitWidth(fluidType(n)) == 128
                        ? (DataObj)fiFluidValue(afluid)
                        : (DataObj) &(afluid->value);
                myType = fluidType(n);
                break;
        }

        case FOAM_Const:

                fintGetInt(fmt, n);

                hardAssert(n < fintUnitConstsCount(unit));

                *pDataObj = &(constValue(n));
                myType = constType(n);

                break;

        case FOAM_AElt: {
                union dataObj           elem;
                union dataObj           expr;
                int             type;

                fintGetByte(type);
                fintEvalIndex(&elem);
                fintTypedEval(&expr, FOAM_Arr);

                fintAGetElemRef(type, *pDataObj, &expr, elem.fiSInt);

                myType = type;

                break;
              }

        case FOAM_RRElt: {
                FiSInt field;
                union dataObj format, record;

                fintGetInt(fmt, field);
                fintTypedEval(&format, FOAM_Word);
                fintTypedEval(&record, FOAM_RRec);
                FiSInt *offsets = (FiSInt *)format.fiWord;
                if (!offsets || field < 0 || field >= offsets[-1])
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   "raw record field index out of range");
                *pDataObj = (DataObj)((char *)record.fiPtr + offsets[field]);

                myType = FOAM_Word;
                break;
        }

        case FOAM_RElt: {
                int             slot;
                union dataObj           expr;

                fintGetInt(fmt, n);
                fintTypedEval(&expr, FOAM_Rec);
                fintGetInt(fmt, slot);

                assert((DataObj)(expr.fiRec)!=NULL);
                *pDataObj = (DataObj)((char *)expr.fiRec +
                        fmtOffset(&fintUnitLexLevels(unit)[n].fmtLex[slot]));

                myType = fmtType0(n, slot);

                break;
        }

        case FOAM_IRElt: {
                int             slot;
                union dataObj           expr;

                fintGetInt(fmt, n);
                fintTypedEval(&expr, FOAM_TR);
                fintGetInt(fmt, slot);


                assert((DataObj)(expr.fiTR) != NULL);
                *pDataObj = (DataObj)((char *)expr.fiTR +
                        fmtOffset(&fintUnitLexLevels(unit)[n].fmtLex[slot+1]));

                myType = fmtType0(n, slot + 1);

                break;
        }
        case FOAM_TRElt: {
                long            slot;
                union dataObj   expr, idx;
                int             isz, asz, sz;

                fintGetInt(fmt, n);
                fintTypedEval(&expr, FOAM_TR);
                fintEvalIndex(&idx);
                fintGetInt(fmt, slot);
                sz  = fintUnitLexsCount(unit,n) - 1;
                isz = lexFormat(n, int0);
                asz = sz - isz;

                myType = fmtType0(n, slot + isz + 1);
                assert((DataObj)(expr.fiTR) != NULL);
                *pDataObj = (DataObj)((char *)expr.fiTR +
                        fintUnitLexLevels(unit)[n].tailOffset +
                        fintUnitLexLevels(unit)[n].tailStride * idx.fiSInt +
                        fmtOffset(&fintUnitLexLevels(unit)[n].fmtLex[slot+isz+1]));


                break;
        }

        case FOAM_CEnv: {
                union dataObj           clos;

                fintTypedEval(&clos, FOAM_Clos);
                *pDataObj = (DataObj) &clos.fiClos->env;
                myType = FOAM_Env;
                break;
        }

        case FOAM_CProg: {
                union dataObj           clos;

                fintTypedEval(&clos, FOAM_Clos);
                *pDataObj = (DataObj) &clos.fiClos->prog;
                myType = FOAM_Prog;
                break;
        }

        case FOAM_EInfo: {
                union dataObj           env;

                fintTypedEval(&env, FOAM_Env);
                *pDataObj = (DataObj) &(env.fiEnv->info);
                myType = FOAM_Word;
                break;
        }

        case FOAM_EElt: {
                int format, lev, n, i;
                FiEnv           env;
                union dataObj           expr;
                dataType        type;

                fintGetInt(fmt, format);
                fintTypedEval(&expr, FOAM_Env);
                fintGetInt(fmt, lev);
                fintGetInt(fmt, n);

                env = expr.fiEnv;
                for (i = 0; i < lev; i++) {
                        env = env->next;
                        hardAssert(env);
                }

                type = fmtType0(format, n);
                /* !! now the offset is ignored */
                *pDataObj = (DataObj)((char *)env->level +
                        fmtOffset(&fintUnitLexLevels(unit)[format].fmtLex[n]));

                myType = type;

                break;
        }
        case FOAM_PRef: {
                union dataObj           expr;
                int             n;

                fintGetInt(fmt, n);
                assert(n==0);
                fintTypedEval(&expr, FOAM_Prog);
                *pDataObj = (DataObj) fintProgramData(expr.fiProgPos);
                myType = FOAM_SInt;
                break;
        }

        case FOAM_Values: {
                dataType        type;

                fintGetInt(fmt, argc);
                *pDataObj = fintAlloc(DataObj, argc);

                for (n = 0; n < argc; n++)
                        type = fintGetReference((((Ref) *pDataObj) + n));

                myType = FOAM_NOp;
                break;
        }
        default:
                bug("reference to %d unimplemented...", tag);
                NotReached(myType = FOAM_Nil);
        }

        return myType;
}

local void
fintSetMFmt(DataObj ref, DataObj expr)
{
        int     i, n;
        int     fmt = expr->mFmt->fmt;
        DataObj values = expr->mFmt->values;


        /* Hack, due to bad foam generation */
        if (!values) {
                fintFree(expr->mFmt);
                return;
        }

        /* Check that old-style catch expressions are dead */
        hardAssert(fmt >= 0);


        /* How many fields in this multi? */
        n = fintUnitLexsCount(unit,fmt);


        /* Copy each value into its destination reference */
        for (i = 0; i < n; i++)
                fintSet(fmtType0(fmt, i), ((Ref) ref)[i], values[i]);


        /* Clean up */
        fintFree(values);
        fintFree(expr->mFmt);
}

local dataType
fintDoCall0(DataObj clos, DataObj retDataObj)
{
        return fintDoCall(clos, retDataObj, int0);
}

local dataType
fintDoCall1(DataObj clos, DataObj retDataObj, DataObj arg1)
{
        return fintDoCall(clos, retDataObj, 1, arg1);
}

local dataType
fintDoCall(DataObj clos, DataObj retDataObj, int argc, ...)
{
        DataObj *argv;
        dataType type;
        va_list argp;
        int i;

        argv = (DataObj *) stoAlloc(OB_Other, argc * sizeof(DataObj));

        va_start(argp, argc);
        for (i = 0; i<argc; i++) argv[i] = va_arg(argp, DataObj);
        va_end(argp);

        type = fintDoCallN(clos, retDataObj, argc, argv);
        stoFree(argv);

        return type;
}

local dataType
fintDoCallN(DataObj clos, DataObj retDataObj, int argc, DataObj *argv,
            FintInterpreterExit *exit, const FiWord *savedInput)
{
        ProgInfo prog0 = fintClosureProgInfo(clos->fiClos);
        FiEnv    env   = fintClosureLexEnv(clos->fiClos);
        dataType declaredReturnType = progInfoRetType(prog0);
        FiDynamicScope scopeBase = fiThreadState.dynamicScopes;
        enum FintExitKind exitKind = FINT_EXIT_NORMAL_RETURN;
        DataObj         sp0;
        DataObj         oldStack;
        int             nFluids, i;

        size_t inputBytes=prog0->dataInputCount<0 ? 0 : size_t(prog0->dataInputCount)*2*sizeof(FiWord);
        FiWord *input=inputBytes ? (FiWord*)alloca(inputBytes) : NULL;
        if(input) {
                if(savedInput) memcpy(input,savedInput,inputBytes);
                else {
                        memset(input, 0, inputBytes);
                        fiDataBufferCapture(input, argv[0]->fiWord,
                                            prog0->dataInputCount);
                }
        }

        stackAlloc(sp0, 0 + PAR_OFFSET);
        oldStack = stack;

        /* NB all arguments are words, right? */
        for (i = 0; i < argc; i++)
                fintSet(progInfoFmtPar(prog0)[i].type, sp0 + i + PAR_OFFSET, *argv[i]);

        sp = sp0;

        stackFrameAlloc(argc);    /* creates a frame for argc param. */
        hardAssert(sp <= stack + stackCapacity(stack));

        stackFrameIp(bp) = ip;

        /* set globals and env for the call */
        prog    = prog0;
        unit    = prog->unit;
        tape    = fintUnitTape(unit);
        labels  = progInfoLabels(prog);
        labelFmt = progInfoLabelFmt(prog);
        ip      = progInfoSeq(prog);

        if (progInfoLocsCount(prog))
                stackAlloc(locValues, progInfoLocsCount(prog));

        fintInstallDataInput(input);

        nFluids = progInfoDFluidsCount(prog);

        if (exit) exit->kind = FINT_EXIT_NORMAL_RETURN;
        if (nFluids) {
                fintEnterFluidEnv(env, nFluids);
                (void)fintStmt(retDataObj);
                fiDynamicScopeUnwindTo(scopeBase);
        }
        else {
                fintMakeActivationEnv(prog, env, clos->fiClos, &lexEnv, &lev0);

                exitKind = fintRunTailChain(retDataObj, scopeBase, exit);
        }
        if (exitKind == FINT_EXIT_COMPILED_TAIL)
                return declaredReturnType; /* tail runner already freed this frame */
        fintReleaseActivationEnv(prog);
        stackFrameFree();

        return declaredReturnType;

}

/*****************************************************************************
 *
 * :: Storage management
 *
 ****************************************************************************/

local void
unitFree(FintUnit unit)
{
        fmtGlobalsFree(unit);
        fmtConstantsFree(unit);
        fmtFluidsFree(unit);
        lexLevelsFree(unit);
}

local Fmt
fmtAlloc(int nDecls)
{
        if (nDecls)
                return (Fmt) fintAlloc(struct fmt, nDecls);
        return NULL;
}

local void
fmtFree(Fmt fmt)
{
        if (fmt) {
                strFree(fmtId(fmt));
                stoFree(fmt);
        }
}

local void
fmtGlobalsFree(FintUnit unit)
{
        ShDataObj       * globValues = fintUnitGlobValues(unit);
        int             globCount = fintUnitGlobsCount(unit);
        int             n;

        for (n = 0; n < globCount; n++)
                shDataObjFree(globValues[n]);

        fmtFree(fintUnitGlobs(unit));
        fintFree0(globValues);
}

local void
fmtConstantsFree(FintUnit unit)
{
        int n;

        for (n = 0; n < fintUnitConstsCount(unit); n++)
                if (constType(n) == FOAM_Prog) {
                        ProgInfo p = constValue(n).progInfo;

                        fintFree0(progInfoLabels(p));
                        fintFree0(progInfoFmtLoc(p));
                        fintFree0(progInfoFmtPar(p));
                        fintFree0(progInfoDFluid(p));
                        fintFree0(progInfoDEnv(p));

                        fintFree(p);
                }


        fmtFree(fintUnitConsts(unit));
}

local void
fmtFluidsFree(FintUnit unit)
{
        fmtFree(fintUnitFluids(unit));
}

local void
lexLevelsFree(FintUnit unit)
{
        LexLevels       l = fintUnitLexLevels(unit);
        int             levCount = fintUnitLexLevelsCount(unit);
        int             n;

        for (n = 0; n < levCount ; n++)
                fmtFree((Fmt) l->fmtLex);

        fintFree0(l);

}

local void
fintInitForeignGlobValue(DataObj retDataObj, int n)
{
        if (!fintForeignTable[n].isConst)
                retDataObj->fiSInt =(FiSInt) fintForeignTable[n].funct;
        else {
                switch(fintForeignTable[n].funct) {

                case FINT_FOREIGN_osIoRdMode:
                        retDataObj->fiArr = (FiArr) osIoRdMode;
                        break;
                case FINT_FOREIGN_osIoWrMode:
                        retDataObj->fiArr = (FiArr) osIoWrMode;
                        break;
                case FINT_FOREIGN_osIoApMode:
                        retDataObj->fiArr = (FiArr) osIoApMode;
                        break;
                case FINT_FOREIGN_osIoRbMode:
                        retDataObj->fiArr = (FiArr) osIoRbMode;
                        break;
                case FINT_FOREIGN_osIoWbMode:
                        retDataObj->fiArr = (FiArr) osIoWbMode;
                        break;
                case FINT_FOREIGN_osIoAbMode:
                        retDataObj->fiArr = (FiArr) osIoAbMode;
                        break;
                case FINT_FOREIGN_osIoRubMode:
                        retDataObj->fiArr = (FiArr) osIoRubMode;
                        break;
                case FINT_FOREIGN_osIoWubMode:
                        retDataObj->fiArr = (FiArr) osIoWubMode;
                        break;
                case FINT_FOREIGN_osIoAubMode:
                        retDataObj->fiArr = (FiArr) osIoAubMode;
                        break;

                case FINT_FOREIGN_osObjectFileType:
                        retDataObj->fiArr = (FiArr) osObjectFileType;
                        break;
                case FINT_FOREIGN_osExecFileType:
                        retDataObj->fiArr = (FiArr) osExecFileType;
                        break;

                case FINT_FOREIGN_osFnameNParts:
                        retDataObj->fiSInt = (FiSInt) osFnameNParts;
                        break;

                default:
                        bug("fintForeignInitGlobalValue: bad foreign const.");
                }
        }
}

local ShDataObj
shDataObjAdd(AInt type, MutString id, int protocol, int globNum, FintUnit curUnit)
{
        int             n = 0;
        ShDataObj       new_;
        bool            found = false;
        FintUnit        u = NULL;
        MutString          id_orig = NULL;
        new_ = shDataObjFind(type, id, protocol);

        /* !! Hack: resolving globals we look also in the current unit.
         * This because a bug in genfoam generate 2 globals with the
         * same name in the same unit.
         * Once the bug has been fixed, the globNum par. can be removed
         * hack 03450
         */

        if (new_ == NULL) {
                u = curUnit;
                for (n = 0; n < globNum; n++)
                        if (!strcmp(id, fintUnitGlobs(u)[n].id)) {
                                new_ = fintUnitGlobValues(u)[n];
                                new_->refCounter++;
                                break;
                        }
        }

        if (new_ != NULL) {
                fintLinkDEBUG((void)fprintf(dbOut, "(linked glob %s)\n", id););
                return new_;
        }


        /*
         * Create an new shared object initialised with the value
         * -1 (see next paragraph). We expect that the object will
         * be initialised with its correct value later on.
         *
         * The main exceptions to this are foreign imports (usually
         * the target of a PCall). If we recognise the name of the
         * identifer as a foreign import the shared object will be
         * initialised with its index in fintForeignTable. Since 0
         * is a valid index, we use -1 to indicate failure.
         *
         * Future work: keep the unresolved identifier names around
         * somewhere handy so that fintEval can give a better bug
         * report when it hits an unrecognised PCall.
         */
        new_ = (ShDataObj) stoAlloc(OB_Other, sizeof(struct shDataObj));
        new_->dataObj.fiWord = -1; /* Don't use 0 here!!! */
        new_->refCounter = 1;

        /* Handle mangled names if necessary */
        if (protocol == FOAM_Proto_C) {
                MutString tmp = strchr(id, '-');
                if (tmp) {
                        id_orig = id;
                        id = strCopy(id);
                        id[tmp - id_orig] = '\0';
                }
        }
        if (protocol == FOAM_Proto_Init)
                lazyLibGet(id);
        else {
                found = false;
                for (n=0; fintForeignTable[n].string; n++)
                        if (id[0] == fintForeignTable[n].string[0] &&
                            !strcmp(id, fintForeignTable[n].string)) {
                                found = true;
                                break;
                        }

                if (found) {
                    fintInitForeignGlobValue(&(new_->dataObj), n);
                    fintLinkDEBUG((void)fprintf(dbOut, "(Resolved foreign %s)\n",
                                        fintForeignTable[n].string););
                } else {
                        fintLinkDEBUG({printf("Could not resolve: %s\n", id);});
                }
        }

        if (id_orig)
                strFree(id);

        return new_;
}

local ShDataObj
shDataObjFind(AInt type, MutString id, int protocol)
{
        ShDataObj obj = NULL;
        List<FintUnit>    ul;
        FintUnit        u;
        int m, n;

        /* NB: Should worry about protocol and check type */
        for (ul = cdr(fintUnitList); ul; ul = cdr(ul)) {
                u = car(ul);
                m = fintUnitGlobsCount(u);
                for (n = 0; n < m ; n++) {
                        if (strcmp(id, fintUnitGlobs(u)[n].id) == 0) {
                                obj = fintUnitGlobValues(u)[n];
                                obj->refCounter++;
                        }
                }
                if (obj) break;
        }
        return obj;
}

local ShDataObj
shDataObjFindBis(AInt type, String id, int protocol)
{
        ShDataObj obj = NULL;
        List<FintUnit>    ul;
        FintUnit        u;
        int m, n;

        /* NB: Should worry about protocol and check type */
        /* this one looks in the current one too
         * see hack 03450
         */
        for (ul = fintUnitList; ul; ul = cdr(ul)) {
                u = car(ul);
                m = fintUnitGlobsCount(u);
                for (n = 0; n < m ; n++) {
                        if (strcmp(id, fintUnitGlobs(u)[n].id) == 0) {
                                obj = fintUnitGlobValues(u)[n];
                                obj->refCounter++;
                        }
                }
                if (obj) break;
        }
        return obj;
}

/* Embedding boundary used by mixed-mode hosts.  Construct the ordinary
 * interpreter closure representation from loaded FOAM procedure metadata;
 * callers then pass this FiClos through generated generic C code. */
void
fintBridgePrepare(void)
{
        /* fintFile normally frees its loaded units on return.  An embedding
         * host calls this before loading FOAM so executable metadata survives
         * until escaped closures can be released (no finalizer exists yet). */
        fintHasInterpreterClosures = true;
        fintBridgeEnabled = true;
}

FiClos
fintBridgeMakeClosure(char *procedureName)
{
        ProgInfo found = NULL;
        if (!fintInitialized || !procedureName || !mainUnit)
                return NULL;
        for (int i = 0; i < fintUnitConstsCount(mainUnit); ++i) {
                if (fintUnitConsts(mainUnit)[i].type != FOAM_Prog)
                        continue;
                ProgInfo candidate = fintUnitConstValues(mainUnit)[i].progInfo;
                if (candidate && strcmp(candidate->name, procedureName) == 0) {
                        if (found && found != candidate)
                                return NULL;
                        found = candidate;
                }
        }
        if (!found || !fintUniformBridgeProcedure(found))
                return NULL;

        /* The unit initializer has already made the normal first-class
         * closure, including the unit's lexical environment. Reuse it instead
         * of manufacturing an entry environment with a missing DEnv chain. */
        for (int i = 0; i < fintUnitGlobsCount(mainUnit); ++i) {
                if (fintUnitGlobs(mainUnit)[i].type != FOAM_Clos)
                        continue;
                FiClos closure =
                        fintUnitGlobValues(mainUnit)[i]->dataObj.fiClos;
                struct fintClosureEntry *entry = fintClosureEntry(closure);
                if (entry && entry->prog == found)
                        return closure;
        }

        /* A zero-sized DEnv needs no captured unit environment. For all
         * other procedures, absence of the initialized closure is explicit. */
        UByte denv = progInfoDEnv(found)[0];
        if (fintUnitLexsCount(mainUnit, denv) != 0)
                return NULL;

        FiClos closure = (FiClos) fintAlloc(struct _FiClos, 1);
        closure->prog = fintInterpreterProgramFor(found);
        closure->env = NULL;
        return closure;
}

/* Bind an interpreted procedure to an existing compiled lexical chain.  This
 * is intentionally an embedding API: callers must supply a chain produced
 * with the canonical typed layout and matching FOAM lexical format. Invocation
 * metadata is in the procedure adapter, never in this lexical chain. */
FiClos
fintBridgeMakeClosureInEnv(char *procedureName, FiEnv captured)
{
        ProgInfo found = NULL;
        if (!fintInitialized || !procedureName || !mainUnit)
                return NULL;
        int capturedLevels = 0;
        for (FiEnv level = captured; level; level = level->next)
                ++capturedLevels;
        for (int i = 0; i < fintUnitConstsCount(mainUnit); ++i) {
                if (fintUnitConsts(mainUnit)[i].type != FOAM_Prog)
                        continue;
                ProgInfo candidate = fintUnitConstValues(mainUnit)[i].progInfo;
                if (candidate && strcmp(candidate->name, procedureName) == 0) {
                        if (found && found != candidate)
                                return NULL;
                        found = candidate;
                }
        }
        if (!found || !fintUniformBridgeProcedure(found))
                return NULL;
        if (progInfoDEnvsCount(found) > capturedLevels + 1)
                return NULL;
        FiClos closure = (FiClos) fintAlloc(struct _FiClos, 1);
        closure->prog = fintInterpreterProgramFor(found);
        closure->env = captured;
        return closure;
}

void
fintBridgeSetActive(int active)
{
        if (active && !fintInitialized) {
                (void) fprintf(
                        stderr,
                        "cannot activate an uninitialized interpreter bridge\n");
                abort();
        }
        fiThreadState.interpreterContext = active ? (void *) &prog : NULL;
}

local void
shDataObjFree(ShDataObj obj)
{
        hardAssert(obj->refCounter > 0);
        if (--obj->refCounter == 0) fintFree(obj);
}


local DataObj
stackNew(size_t capacity)
{
        if (capacity > std::numeric_limits<FiWord>::max() ||
            capacity > SIZE_MAX / sizeof(union dataObj))
                bug("Interpreter stack allocation is too large");
        DataObj segment = fintAlloc(union dataObj, capacity);
        segment[0].fiWord = FiWord(capacity);
        stackNext(segment) = NULL;
        stackPrevious(segment) = NULL;
        return segment;
}

local void
stackEnsure(size_t num)
{
        size_t available = stackCapacity(stack) - size_t(sp - stack);
        /* Keep the existing spare cells: call arguments are staged before
         * stackFrameAlloc installs its header and extra sentinel cell. */
        if (num >= available || available - num <= 10)
                stackChain(num);
}

local void
stackChain(size_t num)
{
        if (num > SIZE_MAX - STACK_METADATA - 11)
                bug("Interpreter stack allocation is too large");
        size_t capacity = std::max(size_t(STACK_SIZE), num + STACK_METADATA + 11);
        DataObj next = stackNext(stack);
        if (!next || stackCapacity(next) < capacity) {
                /* Forward segments are inactive reusable storage. No live
                 * frame is moved or released when that cache is replaced. */
                fintChainedStackFree(next);
                next = stackNew(capacity);
                stackNext(stack) = next;
                stackPrevious(next) = stack;
                fintLinkDEBUG(
                  (void)fprintf(dbOut,"Allocating a new stack of size %zu\n",
                                capacity);
                  );
        }
        stack = next;
        sp = stack + STACK_METADATA;
}

/****************************************************************************
 *
 * Unit loading procedures
 *
 ***************************************************************************/


/* Assumes that the next tag in tape is DDecl. Reads all the decls and put them
 * in the fmt passed. Returns the number of decls read.
 */
/* "tswi" or "tswibp" */
local int
fintReadFmt(Fmt * pFmt, int *usage)
{
        int tag, fm, argc, n, i, slen;
        Fmt     fmt;

        fintGetTagFmtArgc(tag, fm, argc);
        hardAssert(tag == FOAM_DDecl);
        argc -= 1;
        fmt = fmtAlloc(argc);
        /* Usage field */
        fintGetByte(n);
        if (usage) *usage = n;
        *pFmt = fmt;

        for (i = 0; i < argc; i++, fmt++) {
                /* Tag */
                fintGetTagFmt(tag, fm);
                hardAssert(tag == FOAM_Decl || tag == FOAM_GDecl);
                /* Type */
                fintGetByte(n);
                fmtType(fmt) = FOAM_START + n;
                /* id */
                fintGetInt(fm, slen);
                fmtId(fmt) = fintRdChars(slen);
                /* symeIndex -- ignore */
                fintGetSInt(n);
                /* Format */
                fintGetInt(fm, n);
                fmtFormat(fmt) = n;
                if (tag == FOAM_Decl) {
                        /* Default protocol */
                        fmtProtocol(fmt) = FOAM_Proto_Foam;
                } else {
                        /* Direction -- ignore */
                        fintGetByte(n);
                        /* Protocol */
                        fintGetByte(n);
                        fmtProtocol(fmt) = FOAM_PROTO_START + n;
                }
        }

        return argc;
}

local void
fintLoadGlobalsFmt(FintUnit unit)
{
        int n, i;

        n = fintReadFmt(&fintUnitGlobs(unit));
        fintUnitGlobsCount(unit) = n;

        fintLinkDEBUG((void)fprintf(dbOut, "Read globals: %d\n", n););

        fintUnitGlobValues(unit) = (ShDataObj *)
                fintAlloc(ShDataObj, n);

        for (i = 0; i < n; i++)
                fintUnitGlobValues(unit)[i] =
                        shDataObjAdd(globType(i), globId(i),
                                     globProtocol(i), i, unit);
}

local void
fintLoadConstantsFmt(FintUnit unit)
{
        int n;

        n = fintReadFmt(&fintUnitConsts(unit));
        fintUnitConstsCount(unit) = n;
        fintUnitConstValues(unit) = (DataObj)
                stoAlloc(OB_Other, sizeof(*(unit->constValues)) * n);

        fintLinkDEBUG((void)fprintf(dbOut, "Read constants: %d\n", n););

}

local void
fintLoadFluidsFmt(FintUnit unit)
{
        int n;

        skipProg(NULL, -1, NULL); /* skip the unused format */
        n = fintReadFmt(&fintUnitFluids(unit));
        fintUnitFluidsCount(unit) = n;

        fintLinkDEBUG((void)fprintf(dbOut, "Read fluids: %d\n", n););
}

local void
fintLoadLexLevels(FintUnit unit, int nLexLevels)
{
        int             n, j;
        LexLevels       lexLevels;
        Fmt             * pFmt;

        fintUnitLexLevelsCount(unit) = nLexLevels;
        lexLevels = (LexLevels) fintAlloc(lexLevel, nLexLevels);

        fintUnitLexLevels(unit) = lexLevels;

        for (j = 0; j < POS_LEX_FMT ; j++) {
                lexLevels[j].fmtLexsCount = 0;
                lexLevels[j].fmtLex = 0;
                lexLevels[j].fmtSize = 0;
        }

        for (; j < nLexLevels ; j++) {
                pFmt = &(lexLevels[j].fmtLex);
                int usage;
                n = fintReadFmt(pFmt, &usage);
                lexLevels[j].fmtLexsCount = n;
                size_t offset = 0, alignment = 1;
                bool trailing = usage == FOAM_DDecl_TrailingArray;
                int    header = trailing ? fmtFormat(*pFmt) : n;
                size_t tailAlignment = 1;
                if (trailing)
                        for (int i = header + 1; i < n; ++i) {
                                size_t a =
                                        fintStorageAlign(fmtType(&(*pFmt)[i]));
                                if (a > tailAlignment)
                                        tailAlignment = a;
                        }
                lexLevels[j].tailOffset = lexLevels[j].tailStride = 0;
                for (int i = trailing ? 1 : 0; i < n; ++i) {
                        if (trailing && i == header + 1) {
                                offset = (offset + tailAlignment - 1) /
                                         tailAlignment * tailAlignment;
                                lexLevels[j].tailOffset = (int) offset;
                                offset = 0;
                        }
                        Fmt    field = &(*pFmt)[i];
                        size_t a = fintStorageAlign(fmtType(field));
                        offset = (offset + a - 1) / a * a;
                        fmtOffset(field) = (int) offset;
                        offset += fintStorageSize(fmtType(field));
                        if (a > alignment)
                                alignment = a;
                }
                if (trailing) {
                        size_t stride = (offset + tailAlignment - 1) /
                                        tailAlignment * tailAlignment;
                        lexLevels[j].tailStride = (int) stride;
                        offset = lexLevels[j].tailOffset + fiNARY * stride;
                        lexLevels[j].fmtSize =
                                (int) ((offset + alignment - 1) / alignment *
                                               alignment -
                                       fiNARY * stride);
                }
                else
                        lexLevels[j].fmtSize =
                                n ? (int) ((offset + alignment - 1) /
                                           alignment * alignment)
                                  : sizeof(FiPtr);

                fintLinkDEBUG((void)fprintf(dbOut, "Level: %d, read %d lexicals\n", j, n););
        }
}

/****************************************************************************
 *
 * SkipProg
 *
 ***************************************************************************/

/* Skip a procedure while checking its label definitions and references. */
local void
skipProg(FiProgPos * pLabels, int nLabels, UByte * labelRefs, bool *usesOwnEnv)
{
        int     fi, si, tag, argc, format, bi;
        String argf;
        bool    neg;
        bool    isNary;

        fintGetByte(tag);
        format = FOAM_FORMAT_GET(tag);
        tag    = FOAM_FORMAT_REMOVE(tag, format);

        isNary = (foamInfo(tag).argc == FOAM_NARY);

        if (!isNary)
                argc = foamInfo(tag).argc;
        else
                fintGetInt(format, argc);

        if (tag == FOAM_Env && usesOwnEnv) {
                long level;
                fintGetInt(format, level);
                if (level == 0) *usesOwnEnv = true;
                return;
        }

        if (tag == FOAM_Label) {
                long n;
                fintGetInt(format, n);
                if (nLabels >= 0) {
                        if (n < 0 || n >= nLabels)
                                comsgFatal(
                                        NULL, ALDOR_E_ExplicitMsg,
                                        strPrintf(
                                                "invalid FOAM label definition %ld: declared label range is [0, %d)",
                                                n, nLabels));
                        pLabels[n] = ip; /* next instruction */
                }
                return;
        }

        argf  = foamInfo(tag).argf;

        for (fi = si = 0; si < argc; fi++, si++) {
                int     af = argf[fi], slen;
                long n;
                if (af == '*') af = argf[--fi];
                switch (argf[fi]) {
                case 't':
                        fintGetByte(n);
                        break;
                case 'o':
                        fintGetHInt(n);
                        break;
                case 'p':
                        fintGetByte(n);
                        break;
                case 'b':
                        fintGetByte(n);
                        break;
                case 'D':
                        fintGetByte(n);
                        break;
                case 'h':
                        fintGetHInt(n);
                        break;
                case 'w':
                        fintGetSInt(n);
                        break;
                case 'X':
                        fintGetInt(int0, n);
                        break;
                case 'F':
                        fintGetInt(int0, n);
                        labelFmt = FOAM_FORMAT_FOR(n);
                        break;
                case 'L':
                        fintGetInt(labelFmt, n);
                        if (nLabels >= 0) {
                                if (n < 0 || n >= nLabels)
                                        comsgFatal(
                                                NULL, ALDOR_E_ExplicitMsg,
                                                strPrintf(
                                                        "invalid FOAM label reference %ld: declared label range is [0, %d)",
                                                        n, nLabels));
                                labelRefs[n] = 1;
                        }
                        break;
                case 'i':
                        fintGetInt(format, n);
                        break;
                case 's':
                        fintGetInt(format, slen);
                        ip += slen;
                        break;
                case 'f':
                        /* foamToSFlo(foam) = fintRdSFloat();*/
                        ip += XSFLOAT_BYTES;
                        break;
                case 'd':
                        /* foamToDFlo(foam) = fintRdDFloat();*/
                        ip += XDFLOAT_BYTES;
                        break;
                case 'n': {
                        fintGetByte(neg);
                        fintGetInt(format, slen);
                        for (bi = 0; bi < slen; bi++)
                                fintGetHInt(n);

                        break;
                }
                case 'C':
                        skipProg(pLabels, nLabels, labelRefs, usesOwnEnv);
                        break;
                default:
                        bugBadCase(argf[fi]);
                }
        }
        return;
}

/****************************************************************************
 *
 * General utility
 *
 ***************************************************************************/

local SFloat
fintRdSFloat(void)
{
        XSFloat *       pxs;
        SFloat          s;

        pxs = (XSFloat *) fintGetn(XSFLOAT_BYTES);
        xsfToNative(pxs, &s);

        return s;
}

local DFloat
fintRdDFloat(void)
{
        XDFloat *       pxd;
        DFloat          d;

        pxd = (XDFloat *) fintGetn(XDFLOAT_BYTES);
        xdfToNative(pxd, &d);

        return d;
}

local MutString
fintRdChars(int cc)
{
        MutString  s;

        s = strAlloc(cc);
        (void)fintGetChars(s, cc);
        s = strnFrAscii(s,cc);

        return s;
}

local MutString
fintGetn(Length n)
{
        UByte   *s = tape + ip;
        ip += n;
        return (MutString) s;
}

local void
fintPushFluids(int nFluids)
{
        int i, fluidNo;

        stackAlloc(fluidValues, nFluids);
        (void) fiDynamicScopeEnter(FI_DYN_FLUID);

        for (i = 0; i < nFluids; i++) {
                fluidNo = progInfoDFluid(prog)[i];
                fluidValue(i) = foamFixedBitWidth(fluidType(fluidNo)) == 128
                        ? fiAddFluidBits128(fluidId(fluidNo))
                        : fiAddFluid(fluidId(fluidNo));
        }
}
/****************************************************************************
 *
 * Aldor interface
 *
 ***************************************************************************/

local bool tfHasPrintFlag;

/* This function is called from Aldor in interactive mode. It looks if the absyn
 * generated from a line of Aldor source has a return type that can be a rhs.
 * In this case it generates an assignment "%<line> := <absyn>", so that the
 * user can use %<line> as an identified.
 * Return value: the original ab if his type isn't a rhs, else the new absyn
 * with the assignment.
 *
 * NB: This is all very gross and unpleasant.  A better idea would be a
 * way of calling some precompiled foam so we can set up exception
 * handling at the Aldor level (not down here where no bugger knows what is
 * happening).
 */

AbSyn
wrapAssignIfNeeded(AbSyn ab, int stepNo)
{
        return fintWrap(ab, stepNo);
}

AbSyn
fintWrap(AbSyn ab, int stepNo)
{
        TForm   type = abTUnique(ab);

        if (tfIsUnknown(type) || tfIsNone(type))
                return ab;

        if (fintHistory && tfIsGeneral(type))
                ab = fintWrapHistory(ab, stepNo);

        if (fintVerbose)
                ab = fintWrapVerbose(ab);

        return ab;
}

local AbSyn
fintWrapHistory(AbSyn ab, int stepNo)
{
        Stab    stab = stabFile();
        TForm   type = abTUnique(ab);

        char    idStr[3 * sizeof(int) + 3];
        Symbol  newId;
        AbSyn   abId, abAssign;
        Syme    syme;

        (void)snprintf(idStr, sizeof idStr, "%%%d", stepNo);

        newId = Symbol::intern(idStr);

        abId = abNewId(SrcPos::none, newId);
        abUse(abId) = AB_Use_Assign;

        syme = stabDefLexVar(stab, newId, type);
        stabSetSyme(stab, abId, syme, ablogTrue());

        abSetState(abId, AB_State_HasUnique);
        abTUnique(abId) = type;

        abAssign = abNewAssign(SrcPos::none, abId, ab);
        abSetState(abAssign, AB_State_HasUnique);
        abTUnique(abAssign) = type;
        abUse(abAssign) = AB_Use_Assign;

        return abAssign;
}

local AbSyn
fintWrapVerbose(AbSyn ab)
{
        TForm   type = tfDefineeType(abTUnique(ab));
        Stab    stab = stabFile();
        AbSyn   op;

        if (tfSatDom(type)) {
                /* printf("(domain ???)\n"); */
/*              ab = abNew(AB_Apply, SrcPos::none, 2,
 *                               abNewId(SrcPos::none, ssymDomainName),
 *                               ab);
 */
        }

        else if (tfSatCat(type))
                /*printf("(category ???)\n") */;

        else if (abTag(ab) == AB_Define)
                /* Definitions are printed specially. */;

        else if ((tfHasPrintFlag = tfHasPrint(stab, type)) == true) {
                /* (print << ab)$type */
                op = abNewQualify(SrcPos::none, abNewId(SrcPos::none, ssymPrint),
                                  tfExpr(type));
                ab = abNewApply2(SrcPos::none, op,
                                 abNewId(SrcPos::none, ssymThePrint), ab);

                (void)typeInferAs(stab, ab, tfUnknown);
                abSetState(ab, AB_State_HasUnique);
                abTUnique(ab) = type;
        }

        return ab;
}


void
fintPrintType(FILE * fout, AbSyn ab)
{
        TForm tf = abTUnique(ab);
        MutString s;

        if (!fintVerbose || !tfIsValue(tf)) return;

        /* if (tfIsId(tf) && abIsTheId(tfIdSym(tf), ssymTextWriter)) return; */

        if (abTag(ab) == AB_Define) {
                AbSyn   abId;
                AbSyn   abComma;
                Length  ai;

                if (abTag(ab->abDefine.lhs) == AB_Declare)
                {
                        abId = ab->abDefine.lhs->abDeclare.id;
                        (void)fprintf(fout, "Defined %s", (abLeafSym(abId)).string());
                        tf = abTUnique(ab->abDefine.lhs);
                }
                else if (abTag(ab->abDefine.lhs) == AB_Comma)
                {
                        abComma = ab->abDefine.lhs;
                        (void)fprintf(fout, "Defined (");
                        for (ai = 0; ai < abArgc(abComma); ai++)
                        {
                                abId = abArgv(abComma)[ai];
                                (void)fprintf(fout, "%s%s",
                                        (ai == 0) ? "" : ", ",
                                        (abLeafSym(abId)).string()
                                        );
                        }
                        (void)fprintf(fout, ")");
                }
                else
                {
                        abId = ab->abDefine.lhs;
                        (void)fprintf(fout, "Defined %s", (abLeafSym(abId)).string());
                        tf = abTUnique(ab->abDefine.lhs);
                }
        }
        else if (!tfHasPrintFlag)
                (void)fprintf(fout, "  ()");

        s =tfPrettyClippedIn(tf, fintMsgLimit, int0);
        (void)fprintf(fout, " @ %s\n", s);
        strFree(s);
}

/* Declare a new option for the interactive mode.
 * Example:
 *      FINT_DECLARE_OPTION(verbose, "verbose")
 * creates the following declarations:
 *      MutString verboseOpt = "verbose";
 *      Length verboseOptLen = strLength(verboseOpt);
 */

#define FINT_DECLARE_OPTION(var, str)  \
         String Abut(var,Opt) = str;   \
         Length Abut(var,OptLen) = strLength(Abut(var,Opt))

void
fintParseOptions(MutString str)
{
        FINT_DECLARE_OPTION(verbose, "verbose");
        FINT_DECLARE_OPTION(history, "history");
        FINT_DECLARE_OPTION(confirm, "confirm");
        FINT_DECLARE_OPTION(timings, "timing");
        FINT_DECLARE_OPTION(msgLimit, "msg-limit");
        FINT_DECLARE_OPTION(runGbc, "gc");
        FINT_DECLARE_OPTION(help, "help");
        FINT_DECLARE_OPTION(options, "options");
        FINT_DECLARE_OPTION(shell, "shell");
        FINT_DECLARE_OPTION(cd, "cd");
        FINT_DECLARE_OPTION(exntrace, "exntrace");

        while (*str && *str == ' ') str++;

        if (!strncmp(str, verboseOpt, verboseOptLen)) {
                str += verboseOptLen;
                if (!strncmp(str, " on", 3)) fintVerbose = true;
                else if (!strncmp(str, " off", 4)) fintVerbose = false;
                (void)comsgFPrintf(osStdout, ALDOR_M_FintOptionState, verboseOpt,
                             fintVerbose ? "on" : "off");
                return;
        }

        if (!strncmp(str, historyOpt, historyOptLen)) {
                str += historyOptLen;
                if (!strncmp(str, " on", 3)) fintHistory = true;
                else if (!strncmp(str, " off", 4)) fintHistory = false;
                return;
        }

        if (!strncmp(str, confirmOpt, confirmOptLen)) {
                str += confirmOptLen;
                if (!strncmp(str, " on", 3)) fintConfirm = true;
                else if (!strncmp(str, " off", 4)) fintConfirm = false;
                (void)comsgFPrintf(stdout, ALDOR_M_FintOptionState, confirmOpt,
                             fintConfirm ? "on" : "off");
                return;
        }

        if (!strncmp(str, timingsOpt, timingsOptLen)) {
                str += timingsOptLen;
                if (!strncmp(str, " on", 3)) fintTimings = true;
                else if (!strncmp(str, " off", 4)) fintTimings = false;
                (void)comsgFPrintf(stdout, ALDOR_M_FintOptionState, timingsOpt,
                             fintTimings ? "on" : "off");
                return;
        }

        if (!strncmp(str, msgLimitOpt, msgLimitOptLen)) {
                int limit;
                str += msgLimitOptLen;

                if (scmdScanInteger(str, &limit))
                        fintMsgLimit = (limit ? limit : ABPP_UNCLIPPED);

                if (fintMsgLimit == ABPP_UNCLIPPED)
                        (void)comsgFPrintf(osStdout, ALDOR_M_FintOptionState,
                                     msgLimitOpt, "none");
                else
                        (void)comsgFPrintf(osStdout, ALDOR_M_FintOptionValue,
                                     msgLimitOpt, fintMsgLimit);
                return;
        }
        if (!strncmp(str, exntraceOpt, exntraceOptLen)) {
                int mode;
                str += exntraceOptLen;

                if (scmdScanInteger(str, &mode))
                        fintExntraceMode = (mode ? mode : 0);
                if (fintExntraceMode < 0 ) fintExntraceMode = 0;
                if (fintExntraceMode > 2 ) fintExntraceMode = 2;

                (void)comsgFPrintf(osStdout, ALDOR_M_FintOptionValue,
                                     exntraceOpt, fintExntraceMode);
                return;
        }

        if (!strncmp(str, runGbcOpt, runGbcOptLen)) {
                (void)comsgFPrintf(osStdout, ALDOR_M_FintGbcStart);
                fintFreeJunk();
                stoGc();
                (void)comsgFPrintf(osStdout, ALDOR_M_FintGbcEnd);
                if (fintVerbose) phGrandTotals(true);

                return;
        }

        if (!strncmp(str, optionsOpt, optionsOptLen)) {
                int     argc, iargc;
                MutString  *argv;

                str += optionsOptLen;
                cmdParseOptions     (str, &argc, &argv);
                iargc = cmdArguments(int0, argc, argv);
                cmdFreeOptions      (argc, argv);

                if (argc > iargc)
                        (void)comsgFPrintf(osStdout, ALDOR_M_FintIntOptionsNoFile,
                                     argv[iargc]);
                return;
        }

        if (!strncmp(str, helpOpt, helpOptLen)) {
                (void)comsgFPrintf(osStdout, ALDOR_M_FintOptions,
                       verboseOpt, historyOpt, confirmOpt, timingsOpt,
                       msgLimitOpt, optionsOpt, runGbcOpt, shellOpt, cdOpt,
                       exntraceOpt, helpOpt);
                return;
        }

        if (!strncmp(str, shellOpt, shellOptLen)) {
                MutString  shellCmd;

                str += shellOptLen;

                if (!scmdScanFName(str, &shellCmd)) {
                        (void)comsgFPrintf(osStdout, ALDOR_M_ShellSyntax, shellOpt);
                        return;
                }

                (void)osRun(shellCmd);

                return;
        }

        if (!strncmp(str, cdOpt, cdOptLen)) {
                MutString  newDir;

                str += cdOptLen;

                if (!scmdScanId(str, &newDir)) {
                        (void)comsgFPrintf(osStdout, ALDOR_M_CdSyntax, cdOpt);
                        return;
                }

                if (osDirSwap(newDir, NULL, int0) == -1)
                        (void)comsgFPrintf(osStdout, ALDOR_M_InvalidDir);

                return;
        }


        (void)comsgFPrintf(osStdout, ALDOR_M_FintUnknownOpt, helpOpt);
        return;
}

/* Ask confirmation if confirm is on
 * Return: true if (the answer is 'y' || confimation is off)
 * $$ TODO: change the parameter: must be a compiler message
 */
bool
fintYesOrNo(String t)
{
        char c0;

        if (!fintConfirm) return true;

        while (true) {
                (void)fprintf(osStdout, "%s", t);
                c0 = getchar();
                while(getchar() != '\n')
                        ;

                if (c0 == 'y' || c0 == 'Y')
                        return true;
                else if (c0 == 'n' || c0 == 'N')
                        return false;
                else
                        (void)comsgFPrintf(osStdout, ALDOR_M_FintYesOrNo);
        }
        return false;
}

/****************************************************************************
 *
 * Internal debugging
 *
 ***************************************************************************/

/* Print the backtrace of all stack frames (similar to gdb)
 * With a 0 argument prints all the stack
 */
void
fintWhere(int level)
{
        int     n = 0,
                l = 1;
        DataObj bp0 = bp;

        if (level < 0) return;
        if (level == 0) level = -1;

        if (prog)
                (void)fprintf(dbOut, "#%d %8p in <%s> at unit [%s]\n", int0,
                         bp, prog->name, prog->unit->name);
        else
                (void)fprintf(dbOut, "(Unknown current prog)\n");

        while (n != level && bp0 != stackBase) {
                (void)fprintf(dbOut, "#%d %lx in <%s> at unit [%s]\n",
                        l++,
                        (ULong)stackFrameIp(bp0),
                        stackFrameProg(bp0)->name,
                        stackFrameProg(bp0)->unit->name);
                bp0 = stackFrameBp(bp0);
                n += 1;
        }

        if (bp != stack)
                (void)fprintf(dbOut, "...\n");

        return;
}


void
fintCheckCallStack(void)
{
        DataObj bp0;
        bp0 = bp;
        while (bp0 != stackBase) {
                DataObj bp1;
                bp1 = stackFrameBp(bp0);
                while (bp1 != stackBase) {
                        if (bp1 == bp0) bug("Stack is a mess");
                        bp1 = stackFrameBp(bp1);
                }
                bp0 = stackFrameBp(bp0);
        }
}


void
fintSoftAssert(char * ass, char * filename, int line_num)
{
        (void)fprintf(dbOut, "Warning: soft assertion failed, file %s line %d: %s\n",
                filename, line_num, ass);
        return;
}

void
fintHardAssert(char * ass, char * filename, int line_num)
{
        (void)fprintf(dbOut, "Warning: hard assertion failed, file %s line %d: %s\n",
                filename, line_num, ass);
        return;
}

/****************************************************************************
 *
 * fintExecMainUnit
 *
 ***************************************************************************/

local bool
fintExecMainUnit(void)
{
        union dataObj   expr;
        dataType        type;
        UByte           denv;
        int             nFluids;
        FiBool ok;
        void *oldInterpreterContext = fiThreadState.interpreterContext;
        FiDynamicScope rootDynamicScope = fiThreadState.dynamicScopes;

        /* This group of statements is needed because might be the case
         * that the previous execution has been interrupted from the user
         * (Ctrl-C, in example), therefore stack, bp and sp have the values
         * that they had when the interrupt occurred.
         */

        stack = headStack;
        bp = headStack;
        sp = headStack + STACK_METADATA;
        ip = 0;
        stackBase = sp;

        fintCurrentFormat = emptyFormatSlot;

        fintDEBUG((void)fprintf(dbOut, "Starting with bp = %p, sp = %p\n", bp,  sp););

        unit = mainUnit;
        fiThreadState.interpreterContext = (void *) &prog;

        fintEnvPush(lexEnv, NULL, NULL);
        stackFrameAlloc(int0);

        tape = fintUnitTape(unit);
        prog = constValue(int0).progInfo;
        ip = progInfoSeq(prog);
        labels = progInfoLabels(prog);
        labelFmt = progInfoLabelFmt(prog);

        denv = progInfoDEnv(prog)[0];

        if (fintUnitLexsCount(unit, denv)) {
              lev0 = (DataObj)stoAlloc(OB_Other, fintUnitFmtSize(unit, denv));
        }
        else
              lev0 = NULL;

        fintEnvPush(lexEnv, lev0, NULL);

        if (progInfoLocsCount(prog))
                stackAlloc(locValues, progInfoLocsCount(prog));


        nFluids = progInfoDFluidsCount(prog);

        if (nFluids)
                fintPushFluids(nFluids);

        /* **************************** */

        {
                FiWord  exn = 0;

                fintBlock(ok, type, exn, fintStmt(&expr));

                if (!ok) {
                        ShDataObj handler;
                        union dataObj ret, dexn;
                        lazyLibGet("rtexns");
                        (void)loadOtherUnits();
                        /*       * hack 03450 */
                        handler = shDataObjFindBis((AInt) FOAM_Clos,
                                                "aldorUnhandledException",
                                                FOAM_Proto_Foam);
                        if (handler) {
                          if (fintExntraceMode == 1 ) {
                            FILE *oldDbOut = dbOut;
                            dbOut = osStderr;
                            fprintf(dbOut, "Aldor runtime (interpreter): backtrace:\n");
                            fintWhere(FINT_BACKTRACE_CUTOFF);
                            fprintf(dbOut, "\n");
                            dbOut = oldDbOut;
                          };

                          dexn.fiWord = exn;
                          (void)fintDoCall1(&handler->dataObj, &ret, &dexn);
                          ok = true;
                        }
                }
        }
        /* **************************** */

        fiDynamicScopeUnwindTo(rootDynamicScope);

        stackFrameFree(); /* This used to cause grief on suns... */

        fintDEBUG((void)fprintf(dbOut, "Finished with bp = %p, sp = %p\n", bp, sp));

        fintDEBUG((void)fprintf(dbOut, "Program returned with value %ld of type %ld\n\n", expr.fiSInt, type));

        if (fintTailStatsEnabled)
                fprintf(osStderr, "FINT tail transfers=%lu max-frames=%lu native-span=%lu\n",
                        fintTailTransfers, fintTailMaxFrames,
                        (unsigned long)(fintTailStackHigh - fintTailStackLow));

        fiThreadState.interpreterContext = oldInterpreterContext;

        return (bool) ok;
}

/****************************************************************************
 *
 * Main external entry point
 *
 * Takes a foam tree from Aldor and evaluates it.
 * fintInit() must be called before any call to fint()
 * All used structures must be released with fintFini()
 *
 ***************************************************************************/

bool
fint(Foam foam)
{
        FiBool ok;

        hardAssert(fintInitialized);

        fintGetInitInterpTime();

        instrCounter = 0;

        foamRejectInternalExecution(foam);
        (void)loadMainUnit(foam);

        (void)loadOtherUnits();

        /* Need a _much_ better handler than this... */
        ok = fintExecMainUnit();

        /* !! We should close the archive files */

        fintStoDEBUG(stoAudit(););

        fintGetEndInterpTime();
        return (bool) ok;
}

void
fintRaiseException(char *reason, void *stuff)
{
        ShDataObj exceptionThrower;
        union dataObj ret, arg1, arg2;



        lazyLibGet("rtexns");
        (void)loadOtherUnits();
        /*       * hack 03450 */
        exceptionThrower = shDataObjFindBis(FOAM_Clos,
                                "aldorRuntimeException",
                                FOAM_Proto_Foam);
        /* Could munge into better format */
        if (!exceptionThrower) {
                (void)fprintf(stdout,
"Aldor runtime (interpreter): An Aldor runtime error occurred : %s\n\
Note: there seems to be no aldorRuntimeException function defined\n\
so it is not possible to throw an exception.\n",
                        reason);

                  /* The interpreter will exit due to an error, give backtrace if requested */

                if (fintExntraceMode == 1 ) {
                  FILE *oldDbOut = dbOut;
                  dbOut = osStderr;
                  fprintf(dbOut, "Aldor runtime (interpreter): backtrace:\n");
                  fintWhere(FINT_BACKTRACE_CUTOFF);
                  fprintf(dbOut, "\n");
                  dbOut = oldDbOut;
                };
                exit(int0);
        }
        else {
          arg1.fiWord = (FiWord) reason;
          arg2.fiWord = (FiWord) stuff;
          (void) fintDoCall(&exceptionThrower->dataObj, &ret, 2, &arg1, &arg2);
          exit(int0);
          /* Won't get past here */
        }
}

/* Assumes that the file exists */
void
fintFile(FileName fname)
{
        FintUnit        u;
        Lib             lib;

        fintInit();

        /*
         * fint mutates its library image and historically assumes that the
         * internal .ao header is at offset zero.  Do not expose the portable
         * external .ao envelope (or any future compression) to that code.
         * Normalize the external object into a private writable image first.
         */
        FILE *f = libExternalMutableImage(fname);
        if (f == NULL)
                comsgFatal(NULL, ALDOR_F_LibOutOfDate,
                           fname.unparseStaticWithout(),
                           fname.unparseStaticWithout());
        lib = libGetHeader(libNew(fname, false, f, (Offset) 0));
        loadUnitFrLib(lib);

        u = car(fintUnitList);

        /* Copy shared structures in mainUnit */

        fintUnitGlobs(mainUnit) = fintUnitGlobs(u);
        fintUnitConsts(mainUnit) = fintUnitConsts(u);
        fintUnitFluids(mainUnit) = fintUnitFluids(u);
        fintUnitLexLevels(mainUnit) = fintUnitLexLevels(u);

        fintUnitGlobsCount(mainUnit) = fintUnitGlobsCount(u);
        fintUnitConstsCount(mainUnit) = fintUnitConstsCount(u);
        fintUnitFluidsCount(mainUnit) = fintUnitFluidsCount(u);
        fintUnitLexLevelsCount(mainUnit) = fintUnitLexLevelsCount(u);

        fintUnitGlobValues(mainUnit) = fintUnitGlobValues(u);
        fintUnitConstValues(mainUnit) = fintUnitConstValues(u);

        fintUnitId(mainUnit) = fintUnitId(u);
        fintUnitTape(mainUnit) = fintUnitTape(u);
        fintUnitBuffer(mainUnit) = fintUnitBuffer(u);

        (void)loadOtherUnits();

        (void)fintExecMainUnit();

        /* !! We should close the archive files */
        libClose(lib);

        fintFini();

        fintStoDEBUG(stoAudit(););

}


/****************************************************************************
 *
 * :: Dynamic State
 *
 ***************************************************************************/

/* A suspended interpreter invocation. The legacy register window remains
 * process-global; this record owns the continuation copied at a nested
 * uniform-bridge boundary. Keeping the continuation together makes its
 * save/restore complete and lets a thread reuse storage up to maximum depth. */
typedef struct FiInterpContext {
        struct FiInterpContext *freeNext;
        void    *parent;
        Buffer  evalBuf;

        UByte   * tape;         /* interpreted string */
        FiProgPos ip;
        DataObj headStack;      /* first stack segment owned by this context */
        DataObj stack;          /* current stack */
        DataObj sp;             /* First free cell on the top of the stack. */
        DataObj bp;             /* Bottom of the current frame; refers to a
                                 * dataObj containing the old bp.
                                 */
        DataObj locValues;      /* local values in the current stack frame */
        DataObj fluidValues;    /* fluid values in the current stack frame */
        FiEnv   lexEnv;         /* current lexical environment */
        DataObj lev0;           /* lexEnv->level, used to speed up lex(0,n) */
        ProgInfo        prog;           /* progInfo for the current program */
        FiProgPos       * labels;

        DataObj stackBase;
        int     labelFmt;
        int     currentFormat;
        FintUnit unit;
        long    instructionCount;
        UShort  stepNo;
        bool    tailStatsEnabled;
        long    interpreterMode;
        bool    hasPrintFlag;
} FiInterpContext;

local void *
fintSaveState(void)
{
        void *parent = fiThreadState.interpreterContext;
        FiInterpContext *state = (FiInterpContext *)fiThreadState.interpreterStateFreeList;
        if (state)
                fiThreadState.interpreterStateFreeList = state->freeNext;
        else
                state = (FiInterpContext*) stoAlloc(OB_Other, sizeof(*state));
        memset(state, 0, sizeof(*state));
        state->parent           = parent;
        state->evalBuf          = evalBuf;
        state->tape             = tape;
        state->ip               = ip;
        state->headStack        = headStack;
        state->stack            = stack;
        state->sp               = sp;
        state->bp               = bp;
        state->locValues        = locValues;
        state->fluidValues      = fluidValues;
        state->lexEnv           = lexEnv;
        state->lev0             = lev0;
        state->prog             = prog;
        state->labels           = labels;
        state->stackBase        = stackBase;
        state->labelFmt         = labelFmt;
        state->currentFormat    = fintCurrentFormat;
        state->unit             = unit;
        state->instructionCount = instrCounter;
        state->stepNo = intStepNo;
        state->tailStatsEnabled = fintTailStatsEnabled;
        state->interpreterMode = fintMode;
        state->hasPrintFlag = tfHasPrintFlag;

        return state;
}

local void
fintRestoreState(void *s0)
{
        FiInterpContext *state = (FiInterpContext *) s0;

        evalBuf         = state-> evalBuf;
        tape            = state-> tape;
        ip              = state-> ip;
        headStack       = state-> headStack;
        stack           = state-> stack;
        sp              = state-> sp;
        bp              = state-> bp;
        locValues       = state-> locValues;
        fluidValues     = state-> fluidValues;
        lexEnv          = state-> lexEnv;
        lev0            = state-> lev0;
        prog            = state-> prog;
        labels          = state-> labels;
        stackBase       = state-> stackBase;
        labelFmt        = state-> labelFmt;
        fintCurrentFormat = state->currentFormat;
        unit            = state-> unit;
        instrCounter = state->instructionCount;
        intStepNo = state->stepNo;
        fintTailStatsEnabled = state->tailStatsEnabled;
        fintMode = (int) state->interpreterMode;
        tfHasPrintFlag = state->hasPrintFlag;
        fiThreadState.interpreterContext = state->parent;

        /* Keep only reusable storage, not roots into a completed interpreter
         * activation. The pool grows to maximum mixed-call nesting depth and
         * then reuses snapshots on subsequent bridge entries. */
        memset(state, 0, sizeof(*state));
        state->freeNext = (FiInterpContext *)fiThreadState.interpreterStateFreeList;
        fiThreadState.interpreterStateFreeList = state;
}

/* Uniform C entry for interpreted closures. The current supported bridge is
 * ordinary/reentrant and word-valued; all interpreter state is snapshotted
 * through FiThreadState before entering the segmented interpreter stack. */
/* Complete stack-backed interpreter preparation in this frame. GCC cannot
 * emit a mandatory tail call from a function using alloca. The public uniform
 * entry below owns no dynamic workspace and performs the actual transfer only
 * after this helper has published overflow words and returned. */
local FiWord
fintRunInterpreterEntry(FiEnv env, FiWord a0, FiWord a1, FiWord a2,
                        FintInterpreterExit *exit0, FiGenericEntry *tailTarget)
{
        struct fintClosureEntry *entry;
        struct _FiClos           closure;
        union dataObj            closureValue, result = {};
        union dataObj           *args;
        DataObj                 *argRefs;
        FintInterpreterExit     &exit = *exit0;
        ProgInfo                 p;
        int                      argc, i;
        void                    *saved;
        dataType                 resultType;
        bool                     voidResult;

        entry = fintPendingEntry;
        fintPendingEntry = NULL; /* Consume before reentry, allocation or GC. */
        if (!fiThreadState.interpreterContext || !entry ||
            entry->tag != fintClosureEntryTag || !entry->prog || !entry->unit) {
                (void) fprintf(
                        stderr,
                        "interpreted closure called without a live interpreter context\n");
                abort();
        }
        p = entry->prog;
        voidResult = fintUniformResultCount(p) == 0;
        argc = progInfoParsCount(p);
        if (argc < 0 || !fintUniformBridgeProcedure(p)) {
                (void) fprintf(
                        stderr,
                        "unsupported interpreted closure ABI: word-sized arguments/results and no fluids required\n");
                abort();
        }
        closure.prog = entry->program;
        closure.env = env;
        closureValue.fiClos = &closure;
        args = (union dataObj *) alloca((size_t) (argc ? argc : 1) *
                                        sizeof(*args));
        argRefs = (DataObj *) alloca((size_t) (argc ? argc : 1) *
                                     sizeof(*argRefs));
        for (i = 0; i < argc; ++i) {
                FiWord word;
                if (i == 0)
                        word = a0;
                else if (i == 1)
                        word = a1;
                else if (i == 2)
                        word = a2;
                else {
                        unsigned long extra =
                                (unsigned long) (argc - FI_GENERIC_ABI_N);
                        bool exceptional = extra > FI_GENERIC_TRANSFER_WORDS;
                        FiWord *buffer =
                                exceptional ? fiThreadState.exceptionalBuffer
                                            : fiThreadState.argBuffer;
                        word = buffer[i - FI_GENERIC_ABI_N];
                }
                fintUniformSetValue(progInfoFmtPar(p)[i].type, args + i, word);
        }
        for (i = 0; i < argc; ++i)
                argRefs[i] = &args[i];

        // Snapshot new C/D payloads before a cold state-save allocation can
        // collect or reenter Aldor and reuse the shared transfer area.
        size_t  inputBytes = p->dataInputCount < 0 ? 0
                                                   : size_t(p->dataInputCount) *
                                                             2 * sizeof(FiWord);
        FiWord *input = inputBytes ? (FiWord *) alloca(inputBytes) : NULL;
        if (input) {
                memset(input, 0, inputBytes);
                fiDataBufferCapture(input, a0, p->dataInputCount);
        }
        saved = fintSaveState();
        fiThreadState.interpreterContext = saved;
        resultType = fintDoCallN(&closureValue, &result, argc, argRefs, &exit,
                                 input);
        fintRestoreState(saved);
        if (exit.kind == FINT_EXIT_COMPILED_TAIL) {
                if (exit.argc < 0 || !exit.closure || !exit.closure->prog ||
                    (!exit.closure->prog->fcall &&
                     !(exit.dataCall && exit.closure->prog->fun)) ||
                    exit.resultCount != fintUniformResultCount(p)) {
                        (void) fprintf(
                                stderr,
                                "invalid interpreter-to-compiled transfer descriptor\n");
                        abort();
                }
                FiGenericEntry entryPoint =
                        (FiGenericEntry) (exit.dataCall && exit.closure->prog
                                                                   ->fun
                                                  ? exit.closure->prog->fun
                                                  : exit.closure->prog->fcall);
                unsigned long spill = (unsigned long) std::max(
                        std::max(0, exit.argc - FI_GENERIC_ABI_N),
                        std::max(0, exit.resultCount - 1));
                if (spill > FI_GENERIC_TRANSFER_WORDS &&
                    !exit.exceptionalPublished)
                        fiMustTailPrepareExtraBuffer(spill);
                if (exit.argc > FI_GENERIC_ABI_N) {
                        bool    exceptional = exit.argc - FI_GENERIC_ABI_N >
                                              FI_GENERIC_TRANSFER_WORDS;
                        FiWord *buffer =
                                exceptional ? fiThreadState.exceptionalBuffer
                                            : fiThreadState.argBuffer;
                        if (!exceptional || !exit.exceptionalPublished)
                                for (int i = FI_GENERIC_ABI_N; i < exit.argc;
                                     ++i)
                                        buffer[i - FI_GENERIC_ABI_N] =
                                                exit.args
                                                        ? exit.args[i].fiWord
                                                        : exit.overflow
                                                                  [i -
                                                                   FI_GENERIC_ABI_N];
                }
                /* Exceptional transfer words were published by the tail
                 * runner and capacity is reusable. No allocation occurs on
                 * subsequent transfers of this size. */
                *tailTarget = entryPoint;
                // No pointer into this helper's dynamic workspace is used by
                // the public entry after return. All arguments are now copied.
                exit.args = NULL;
                return 0;
        }
        if (resultType == FOAM_NOp && !voidResult) {
                int count = fintUniformResultCount(p);
                int format = progInfoMValFmt(p);
                /* FOAM procedure returns carry the Values array directly in
                 * the NOp union.  MFmt is a call-site wrapper, not the
                 * runtime return object. */
                DataObj values = result.ptr;
                bool exceptional = count > FI_GENERIC_TRANSFER_WORDS + 1;
                FiWord *fixedBuffer = fiThreadState.argBuffer;
                /* Keep the stable pointer slot, not a backing-store address:
                 * the specialized bridge reserve below may move or create it. */
                FiWord **buffer =
                        exceptional ? fiMustTailExtraBufferRef() : &fixedBuffer;
                if (count < 0 || !values) {
                        (void) fprintf(
                                stderr,
                                "interpreted closure returned an invalid multiple-result tuple: count=%d result=%p mfmt=%p mfmt-values=%p fmt=%d type=%ld\n",
                                count, (void *) values, (void *) result.mFmt,
                                result.mFmt ? (void *) result.mFmt->values
                                            : NULL,
                                format, (long) resultType);
                        abort();
                }
                /* Materialize the complete tuple before the grow-only reserve.
                 * No conversion or reentrant work intervenes in publication. */
                FiWord *packed = exceptional
                                         ? (FiWord *) alloca((size_t) count *
                                                             sizeof(FiWord))
                                         : NULL;
                if (exceptional) {
                        for (int i = 0; i < count; ++i)
                                packed[i] = fintUniformWordValue(
                                        fintResultFormatType(progInfoUnit(p),
                                                             format, i),
                                        values[i]);
                        fiMustTailEnsureExceptionalBuffer(
                                (unsigned long) (count - 1));
                        for (int i = 1; i < count; ++i)
                                (*buffer)[i - 1] = packed[i];
                        return packed[0];
                }
                FiWord first =
                        count ? fintUniformWordValue(
                                        fintResultFormatType(progInfoUnit(p),
                                                             format, 0),
                                        values[0])
                              : (FiWord) 0;
                for (int i = 1; i < count; ++i)
                        (*buffer)[i - 1] = fintUniformWordValue(
                                fintResultFormatType(progInfoUnit(p), format,
                                                     i),
                                values[i]);
                return first;
        }
        if (!voidResult && !fintUniformCarrierType(resultType)) {
                (void) fprintf(
                        stderr,
                        "interpreted closure returned a non-Word result\n");
                abort();
        }
        return voidResult ? (FiWord) 0
                          : fintUniformWordValue(resultType, result);
}

ALDOR_C FiWord
fintInterpreterEntry(FiEnv env, FiWord a0, FiWord a1, FiWord a2)
{
        FintInterpreterExit exit = {};
        FiGenericEntry      target = NULL;
        FiWord              result =
                fintRunInterpreterEntry(env, a0, a1, a2, &exit, &target);
        if (target) {
#if FINT_BRIDGE_HAS_MUSTTAIL
                FINT_BRIDGE_MUSTTAIL return target(exit.env, exit.physical[0],
                                                   exit.physical[1],
                                                   exit.physical[2]);
#else
                (void) fprintf(
                        stderr,
                        "-Qmusttail interpreted-to-compiled transfer requires compiler musttail support\n");
                abort();
#endif
        }
        return result;
}

/****************************************************************************
 *
 * :: Timings
 *
 ***************************************************************************/


local Millisec fintCompTime, fintInterpTime;

void
fintDisplayTimings(void)
{
        if (!fintTimings) return;

        (void)comsgFPrintf(osStdout, ALDOR_M_FintTimings, fintCompTime, fintInterpTime);
}


void
fintGetInitCompTime(void)
{
        if (!fintTimings) return;

        fintCompTime = osCpuTime();
}

local void
fintGetInitInterpTime(void)
{
        Millisec curCpuTime;

        if (!fintTimings) return;

        curCpuTime = osCpuTime();

        fintCompTime = curCpuTime - fintCompTime;
        fintInterpTime = curCpuTime;
}


local void
fintGetEndInterpTime(void)
{
        if (!fintTimings) return;

        fintInterpTime = osCpuTime() - fintInterpTime;
}

