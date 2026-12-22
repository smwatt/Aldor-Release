/*****************************************************************************
 *
 * foam.h: First Order Abstract Machine -- FOAM code.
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

#ifndef _FOAM_H_
#define _FOAM_H_

# include "axlgen.h"


/*****************************************************************************
 *
 * :: Tags used in linear and tree forms
 *
 ****************************************************************************/

// Any is valid in backend-neutral data; an executable query never returns it.
enum class FoamHostEnv : unsigned char {
        Any = 0,
        FoamInterpreter = 1,
        C99 = 2,
        CommonLisp = 3,
        Scheme = 4
};

enum foamTag {
        FOAM_START,
                /*
                 * If FOAM_DATA_START is ever changed so that it is not
                 * equal to zero then otIsFoamConst() MUST be updated.
                 */
                FOAM_DATA_START = FOAM_START,

                        FOAM_Nil = FOAM_DATA_START,
                        FOAM_Char,
                        FOAM_Bool,
                        FOAM_Byte,
                        FOAM_HInt,
                        FOAM_SInt,
                        FOAM_SFlo,
                        FOAM_DFlo,
                        FOAM_Word,
                        FOAM_Arb,

                        FOAM_Int8,
                        FOAM_Int16,
                        FOAM_Int32,
                        FOAM_Int64,
                        FOAM_Int128,

                FOAM_DATA_LIMIT,
                FOAM_CONTROL_START = FOAM_DATA_LIMIT,

                        FOAM_NOp = FOAM_CONTROL_START,    /* No operation */
                        FOAM_BVal,       /* Builtin value        */
                        FOAM_Ptr,
                        FOAM_CProg,
                        FOAM_CEnv,
                        FOAM_Loose,
                        FOAM_EEnsure,    /* Turn a lazy env into a real one */
                        FOAM_EInfo,      /* Information from environment */
                        FOAM_Kill,       /* Crush a pointer reference  */
                        FOAM_Free,       /* Free memory and pointer    */
                        FOAM_Return,     /* Return a value from a Prog */
                        FOAM_Cast,
                        FOAM_ANew,
                        FOAM_RRNew,      /* New raw record */
                        FOAM_RRec,       /* Raw record literal */
                        FOAM_Clos,
                        FOAM_Set,        /* Update value         */
                        FOAM_Def,        /* Constant defn        */
                        FOAM_AElt,       /* Array element        */
                        FOAM_If,         /* If then else         */
                        FOAM_Goto,
                        FOAM_Throw,
                        FOAM_Catch,
                        FOAM_Protect,
                        FOAM_Unit,       /* A top-level piece of code */
                        FOAM_PushEnv,
                        FOAM_PopEnv,
                        FOAM_MFmt,       /* Indicate multiple values */
                        FOAM_RRFmt,      /* Raw record (dynamic) format */

                FOAM_CONTROL_LIMIT,

/* ===========> FFO_ORIGIN (start of multi-format instructions) <=========== */

                FOAM_VECTOR_START = FOAM_CONTROL_LIMIT,

                        FOAM_Unimp = FOAM_VECTOR_START,
                        FOAM_GDecl,
                        FOAM_Decl,
                        FOAM_BInt,

                FOAM_VECTOR_LIMIT,
                FOAM_INDEX_START        = FOAM_VECTOR_LIMIT,

                        FOAM_Par = FOAM_INDEX_START,
                        FOAM_Loc,        /* Local reference      */
                        FOAM_Glo,        /* Global reference     */
                        FOAM_Fluid,      /* Fluid reference      */
                        FOAM_Const,      /* Constant reference   */
                        FOAM_Env,        /* Lexical environment  */
                        FOAM_EEnv,
                        FOAM_RNew,
                        FOAM_PRef,
                        FOAM_TRNew,      /* Records with trailing arrays */
                        FOAM_RRElt,      /* Raw record element */
                        FOAM_Label,

                FOAM_INDEX_LIMIT,
                FOAM_MULTINT_START = FOAM_INDEX_LIMIT,

                        FOAM_Lex = FOAM_MULTINT_START,/* Lexical reference   */
                        FOAM_RElt,       /* Record element      */
                        FOAM_IRElt,      /* Initial recorld elt */
                        FOAM_TRElt,      /* Trailing RElt */
                        FOAM_EElt,       /* Environment element */
                        FOAM_CFCall,     /* Closed Fun Call */
                        FOAM_OFCall,     /* Open Fun Call */

                FOAM_MULTINT_LIMIT,
                FOAM_NARY_START = FOAM_MULTINT_LIMIT,

                        FOAM_DDecl = FOAM_NARY_START,
                        FOAM_DFluid,
                        FOAM_DEnv,
                        FOAM_DDef,
                        FOAM_DFmt,
                        FOAM_Rec,
                        FOAM_Arr,
                        FOAM_TR,
                        FOAM_Select,
                        FOAM_PCall,      /* Call        by protocol  */
                        FOAM_BCall,      /* Builtin call      */
                        FOAM_CCall,      /* Closure call      */
                        FOAM_OCall,      /* Open    call      */
                        FOAM_Seq,        /* Sequence of computations */
                        FOAM_Values,     /* Multiple values   */
                        FOAM_Prog,

                FOAM_NARY_LIMIT,

        /* Frozen legacy wire bound AND unset-kind sentinel. */
        FOAM_LIMIT = FOAM_NARY_LIMIT,
        FOAM_Bits1 = FOAM_LIMIT + 1,
        FOAM_Bits2, FOAM_Bits4, FOAM_Bits8,
        FOAM_Bits16, FOAM_Bits32, FOAM_Bits64, FOAM_Bits128,
        FOAM_BitsOp,
        FOAM_ScalarOp,
        FOAM_NonAssoc,           /* Structural association boundary, not a builtin. */
        FOAM_Box,                /* Tagged Word; current native adapters use 64 bits. */
        FOAM_RepCell,            /* Internal bounded scalar storage, not a Box. */
        FOAM_TAG_LIMIT
};

typedef enum foamTag           FoamTag;

/* Wire tags retain their historical ordinals. Type families, intrinsic
 * widths and physical target representations are separate questions. */
static inline bool foamIsBitsType(int tag) {
        return tag >= FOAM_Bits1 && tag <= FOAM_Bits128;
}
static inline bool foamIsFixedIntegerType(int tag) {
        return tag >= FOAM_Int8 && tag <= FOAM_Int128;
}
static inline bool foamIsFixedBitType(int tag) {
        return foamIsBitsType(tag) || foamIsFixedIntegerType(tag);
}
/* Intrinsic width of the fixed bit carriers (Bits and legacy Int literals).
 * Zero for every other family, including Box, Word and floating carriers. */
static inline int foamFixedBitWidth(int tag) {
        if (foamIsBitsType(tag)) return 1 << (tag - FOAM_Bits1);
        if (foamIsFixedIntegerType(tag)) return 8 << (tag - FOAM_Int8);
        return 0;
}
static inline unsigned foamIntrinsicWidth(int tag) {
        switch (tag) {
        case FOAM_Char: case FOAM_Byte: return BYTE_BITS;
        case FOAM_HInt: return 16;
        case FOAM_SFlo: return 32;
        case FOAM_DFlo: return 64;
        default: return foamFixedBitWidth(tag);
        }
}
/* Positive proof about stored contents, never an inference from byte width. */
static inline bool foamIsPointerFreeRepresentation(int tag) {
        return foamIsBitsType(tag) || foamIsFixedIntegerType(tag) ||
               tag == FOAM_Bool || tag == FOAM_Byte || tag == FOAM_Char ||
               tag == FOAM_HInt || tag == FOAM_SInt || tag == FOAM_SFlo ||
               tag == FOAM_DFlo;
}
// B41.0a: declared representation, not equality of widths or an ABI proof.
static inline bool foamIsWordRepresentation(int tag) {
        return tag==FOAM_Word || tag==FOAM_Bool;
}
// Physical reference carrier, not a claim of ownership or pointer-free payload.
static inline bool foamIsReferenceCarrier(int tag) {
        return tag==FOAM_Nil || tag==FOAM_Ptr || tag==FOAM_Rec || tag==FOAM_Arr ||
               tag==FOAM_RRec || tag==FOAM_TR || tag==FOAM_Clos || tag==FOAM_Env ||
               tag==FOAM_Prog || tag==FOAM_BInt;
}
namespace aldor::scalar {
// Explicit target facts; zero means unknown. No compiler-host sizeof inference.
struct Target {
        unsigned wordWidth=0, sintWidth=0;
        bool asciiCharacters=false;
        unsigned floatWidth=0, pointerWidth=0, boxWidth=0;
        unsigned boxRepresentation=0; // Unknown unless the selected target supplies it.
};
}
/* Physical bit width for the explicitly supplied target; zero means unknown.
 * Small Bits carriers occupy a byte. Box and pointer widths are independent
 * target facts, not properties of Word and not compiler-host sizeof values. */
static inline unsigned foamRepresentationWidth(int tag, const aldor::scalar::Target &target) {
        if (foamIsWordRepresentation(tag)) return target.wordWidth;
        if (tag==FOAM_Box) return target.boxWidth;
        if (tag==FOAM_SInt) return target.sintWidth;
        if (foamIsReferenceCarrier(tag) || tag==FOAM_CEnv || tag==FOAM_CProg)
                return target.pointerWidth;
        unsigned bits=foamIntrinsicWidth(tag);
        return bits && bits<BYTE_BITS ? BYTE_BITS : bits;
}
static inline bool foamIsScalarLiteralTag(int tag) {
        return tag < FOAM_DATA_LIMIT || foamIsBitsType(tag);
}
/* New opcodes are local to BitsOp; legacy builtin ordinals are unchanged. */
enum foamBitsOperation {
        FOAM_BITS_AND, FOAM_BITS_OR, FOAM_BITS_XOR, FOAM_BITS_NOT,
        FOAM_BITS_EQ, FOAM_BITS_SEXT, FOAM_BITS_ZEXT
};
#define FOAM_WIRE_EXTENSION 239
static inline int foamWireTag(int tag, int format) {
        return tag > FOAM_LIMIT ? FOAM_WIRE_EXTENSION + tag - FOAM_Bits1
             : tag + format * (FOAM_LIMIT - FOAM_VECTOR_START);
}
static inline int foamWireFormat(int wire) {
        return wire >= FOAM_WIRE_EXTENSION || wire < FOAM_VECTOR_START ? 0
             : (wire - FOAM_VECTOR_START) / (FOAM_LIMIT - FOAM_VECTOR_START);
}
extern int foamWireDecode(int wire, int format);

static_assert(FOAM_LIMIT == 83 && FOAM_VECTOR_START == 44);
static_assert(FOAM_NonAssoc == 94 && FOAM_WIRE_EXTENSION + FOAM_NonAssoc - FOAM_Bits1 == 249);
static_assert(FOAM_Box == 95 && FOAM_WIRE_EXTENSION + FOAM_Box - FOAM_Bits1 == 250);
static_assert(FOAM_WIRE_EXTENSION + FOAM_TAG_LIMIT - FOAM_Bits1 <= 256);

enum foamBValTag {
        FOAM_BVAL_START,
                FOAM_BVal_BoolFalse = FOAM_BVAL_START,
                FOAM_BVal_BoolTrue,
                FOAM_BVal_BoolNot,
                FOAM_BVal_BoolAnd,
                FOAM_BVal_BoolOr,
                FOAM_BVal_BoolEQ,
                FOAM_BVal_BoolNE,

                FOAM_BVal_CharSpace,
                FOAM_BVal_CharNewline,
                FOAM_BVal_CharTab,
                FOAM_BVal_CharMin,
                FOAM_BVal_CharMax,
                FOAM_BVal_CharIsDigit,
                FOAM_BVal_CharIsLetter,
                FOAM_BVal_CharEQ,
                FOAM_BVal_CharNE,
                FOAM_BVal_CharLT,
                FOAM_BVal_CharLE,
                FOAM_BVal_CharLower,
                FOAM_BVal_CharUpper,
                FOAM_BVal_CharOrd,
                FOAM_BVal_CharNum,

                FOAM_BVal_SFlo0,
                FOAM_BVal_SFlo1,
                FOAM_BVal_SFloMin,
                FOAM_BVal_SFloMax,
                FOAM_BVal_SFloEpsilon,
                FOAM_BVal_SFloIsZero,
                FOAM_BVal_SFloIsNeg,
                FOAM_BVal_SFloIsPos,
                FOAM_BVal_SFloEQ,
                FOAM_BVal_SFloNE,
                FOAM_BVal_SFloLT,
                FOAM_BVal_SFloLE,
                FOAM_BVal_SFloNegate,
                FOAM_BVal_SFloPrev,
                FOAM_BVal_SFloNext,
                FOAM_BVal_SFloPlus,
                FOAM_BVal_SFloMinus,
                FOAM_BVal_SFloTimes,
                FOAM_BVal_SFloTimesPlus,
                FOAM_BVal_SFloDivide,
                FOAM_BVal_SFloRPlus,
                FOAM_BVal_SFloRMinus,
                FOAM_BVal_SFloRTimes,
                FOAM_BVal_SFloRTimesPlus,
                FOAM_BVal_SFloRDivide,
                FOAM_BVal_SFloDissemble,
                FOAM_BVal_SFloAssemble,

                FOAM_BVal_DFlo0,
                FOAM_BVal_DFlo1,
                FOAM_BVal_DFloMin,
                FOAM_BVal_DFloMax,
                FOAM_BVal_DFloEpsilon,
                FOAM_BVal_DFloIsZero,
                FOAM_BVal_DFloIsNeg,
                FOAM_BVal_DFloIsPos,
                FOAM_BVal_DFloEQ,
                FOAM_BVal_DFloNE,
                FOAM_BVal_DFloLT,
                FOAM_BVal_DFloLE,
                FOAM_BVal_DFloNegate,
                FOAM_BVal_DFloPrev,
                FOAM_BVal_DFloNext,
                FOAM_BVal_DFloPlus,
                FOAM_BVal_DFloMinus,
                FOAM_BVal_DFloTimes,
                FOAM_BVal_DFloTimesPlus,
                FOAM_BVal_DFloDivide,
                FOAM_BVal_DFloRPlus,
                FOAM_BVal_DFloRMinus,
                FOAM_BVal_DFloRTimes,
                FOAM_BVal_DFloRTimesPlus,
                FOAM_BVal_DFloRDivide,
                FOAM_BVal_DFloDissemble,
                FOAM_BVal_DFloAssemble,

                FOAM_BVal_Byte0,
                FOAM_BVal_Byte1,
                FOAM_BVal_ByteMin,
                FOAM_BVal_ByteMax,

                FOAM_BVal_HInt0,
                FOAM_BVal_HInt1,
                FOAM_BVal_HIntMin,
                FOAM_BVal_HIntMax,

                FOAM_BVal_SInt0,
                FOAM_BVal_SInt1,
                FOAM_BVal_SIntMin,
                FOAM_BVal_SIntMax,
                FOAM_BVal_SIntIsZero,
                FOAM_BVal_SIntIsNeg,
                FOAM_BVal_SIntIsPos,
                FOAM_BVal_SIntIsEven,
                FOAM_BVal_SIntIsOdd,
                FOAM_BVal_SIntEQ,
                FOAM_BVal_SIntNE,
                FOAM_BVal_SIntLT,
                FOAM_BVal_SIntLE,
                FOAM_BVal_SIntNegate,
                FOAM_BVal_SIntPrev,
                FOAM_BVal_SIntNext,
                FOAM_BVal_SIntPlus,
                FOAM_BVal_SIntMinus,
                FOAM_BVal_SIntTimes,
                FOAM_BVal_SIntTimesPlus,
                FOAM_BVal_SIntMod,
                FOAM_BVal_SIntQuo,
                FOAM_BVal_SIntRem,
                FOAM_BVal_SIntDivide,
                FOAM_BVal_SIntGcd,
                FOAM_BVal_SIntPlusMod,
                FOAM_BVal_SIntMinusMod,
                FOAM_BVal_SIntTimesMod,
                FOAM_BVal_SIntTimesModInv,
                FOAM_BVal_SIntLength,
                FOAM_BVal_SIntShiftUp,
                FOAM_BVal_SIntShiftDn,
                FOAM_BVal_SIntBit,
                FOAM_BVal_SIntNot,
                FOAM_BVal_SIntAnd,
                FOAM_BVal_SIntOr,
                FOAM_BVal_SIntXOr,

                FOAM_BVal_WordTimesDouble,
                FOAM_BVal_WordDivideDouble,
                FOAM_BVal_WordPlusStep,
                FOAM_BVal_WordTimesStep,

                FOAM_BVal_BInt0,
                FOAM_BVal_BInt1,
                FOAM_BVal_BIntIsZero,
                FOAM_BVal_BIntIsNeg,
                FOAM_BVal_BIntIsPos,
                FOAM_BVal_BIntIsEven,
                FOAM_BVal_BIntIsOdd,
                FOAM_BVal_BIntIsSingle,
                FOAM_BVal_BIntEQ,
                FOAM_BVal_BIntNE,
                FOAM_BVal_BIntLT,
                FOAM_BVal_BIntLE,
                FOAM_BVal_BIntNegate,
                FOAM_BVal_BIntPrev,
                FOAM_BVal_BIntNext,
                FOAM_BVal_BIntPlus,
                FOAM_BVal_BIntMinus,
                FOAM_BVal_BIntTimes,
                FOAM_BVal_BIntTimesPlus,
                FOAM_BVal_BIntMod,
                FOAM_BVal_BIntQuo,
                FOAM_BVal_BIntRem,
                FOAM_BVal_BIntDivide,
                FOAM_BVal_BIntGcd,
                FOAM_BVal_BIntSIPower,
                FOAM_BVal_BIntBIPower,
                FOAM_BVal_BIntPowerMod,
                FOAM_BVal_BIntLength,
                FOAM_BVal_BIntShiftUp,
                FOAM_BVal_BIntShiftDn,
                FOAM_BVal_BIntShiftRem,
                FOAM_BVal_BIntBit,

                FOAM_BVal_PtrNil,
                FOAM_BVal_PtrIsNil,
                FOAM_BVal_PtrMagicEQ,
                FOAM_BVal_PtrEQ,
                FOAM_BVal_PtrNE,

                FOAM_BVal_FormatSFlo,
                FOAM_BVal_FormatDFlo,
                FOAM_BVal_FormatSInt,
                FOAM_BVal_FormatBInt,

                FOAM_BVal_ScanSFlo,
                FOAM_BVal_ScanDFlo,
                FOAM_BVal_ScanSInt,
                FOAM_BVal_ScanBInt,

                FOAM_BVal_SFloToDFlo,
                FOAM_BVal_DFloToSFlo,
                FOAM_BVal_ByteToSInt,
                FOAM_BVal_SIntToByte,
                FOAM_BVal_HIntToSInt,
                FOAM_BVal_SIntToHInt,
                FOAM_BVal_SIntToBInt,
                FOAM_BVal_BIntToSInt,
                FOAM_BVal_SIntToSFlo,
                FOAM_BVal_SIntToDFlo,
                FOAM_BVal_BIntToSFlo,
                FOAM_BVal_BIntToDFlo,
                FOAM_BVal_PtrToSInt,
                FOAM_BVal_SIntToPtr,

                FOAM_BVal_ArrToSFlo,
                FOAM_BVal_ArrToDFlo,
                FOAM_BVal_ArrToSInt,
                FOAM_BVal_ArrToBInt,

                FOAM_BVal_PlatformRTE,
                FOAM_BVal_PlatformOS,
                FOAM_BVal_Halt,

                FOAM_BVal_RoundZero,
                FOAM_BVal_RoundNearest,
                FOAM_BVal_RoundUp,
                FOAM_BVal_RoundDown,
                FOAM_BVal_RoundDontCare,

                FOAM_BVal_SFloTruncate,
                FOAM_BVal_SFloFraction,
                FOAM_BVal_SFloRound,

                FOAM_BVal_DFloTruncate,
                FOAM_BVal_DFloFraction,
                FOAM_BVal_DFloRound,

                FOAM_BVal_StoForceGC,
                FOAM_BVal_StoInHeap,
                FOAM_BVal_StoIsWritable,
                FOAM_BVal_StoMarkObject,
                FOAM_BVal_StoRecode,
                FOAM_BVal_StoNewObject,
                FOAM_BVal_StoATracer,
                FOAM_BVal_StoCTracer,
                FOAM_BVal_StoShow,
                FOAM_BVal_StoShowArgs,

                FOAM_BVal_TypeInt8,
                FOAM_BVal_TypeInt16,
                FOAM_BVal_TypeInt32,
                FOAM_BVal_TypeInt64,
                FOAM_BVal_TypeInt128,

                FOAM_BVal_TypeNil,
                FOAM_BVal_TypeChar,
                FOAM_BVal_TypeBool,
                FOAM_BVal_TypeByte,
                FOAM_BVal_TypeHInt,
                FOAM_BVal_TypeSInt,
                FOAM_BVal_TypeBInt,
                FOAM_BVal_TypeSFlo,
                FOAM_BVal_TypeDFlo,
                FOAM_BVal_TypeWord,
                FOAM_BVal_TypeClos,
                FOAM_BVal_TypePtr,
                FOAM_BVal_TypeRec,
                FOAM_BVal_TypeArr,
                FOAM_BVal_TypeTR,

                FOAM_BVal_RawRepSize,

                FOAM_BVal_SizeOfInt8,
                FOAM_BVal_SizeOfInt16,
                FOAM_BVal_SizeOfInt32,
                FOAM_BVal_SizeOfInt64,
                FOAM_BVal_SizeOfInt128,

                FOAM_BVal_SizeOfNil,
                FOAM_BVal_SizeOfChar,
                FOAM_BVal_SizeOfBool,
                FOAM_BVal_SizeOfByte,
                FOAM_BVal_SizeOfHInt,
                FOAM_BVal_SizeOfSInt,
                FOAM_BVal_SizeOfBInt,
                FOAM_BVal_SizeOfSFlo,
                FOAM_BVal_SizeOfDFlo,
                FOAM_BVal_SizeOfWord,
                FOAM_BVal_SizeOfClos,
                FOAM_BVal_SizeOfPtr,
                FOAM_BVal_SizeOfRec,
                FOAM_BVal_SizeOfArr,
                FOAM_BVal_SizeOfTR,

                FOAM_BVal_ListNil,
                FOAM_BVal_ListEmptyP,
                FOAM_BVal_ListHead,
                FOAM_BVal_ListTail,
                FOAM_BVal_ListCons,

#if EDIT_1_0_n1_06
                FOAM_BVal_NewExportTable,
                FOAM_BVal_AddToExportTable,
                FOAM_BVal_FreeExportTable,
#endif
#if EDIT_1_0_n1_AB
                FOAM_BVal_ssaPhi,
#endif
        /* Aldor canonical-word 32-bit type-code combiner. */
        FOAM_BVal_AldorHash32Combine,

        /* D072B1 typed Box operations; appended to preserve old ordinals. */
        FOAM_BVal_BoxBits32,
        FOAM_BVal_BoxInt32,
        FOAM_BVal_BoxFlo32,
        FOAM_BVal_BoxBits128,
        FOAM_BVal_BoxRec,
        FOAM_BVal_UnboxBits32,
        FOAM_BVal_UnboxInt32,
        FOAM_BVal_UnboxFlo32,
        FOAM_BVal_UnboxBits128,
        FOAM_BVal_UnboxRec,
        FOAM_BVal_IsBoxBits32,
        FOAM_BVal_IsBoxInt32,
        FOAM_BVal_IsBoxFlo32,
        FOAM_BVal_IsBoxBits128,
        FOAM_BVal_IsBoxRec,
        /* D072C 64-bit scalar Box operations; appended for AO29 stability. */
        FOAM_BVal_BoxBits64,
        FOAM_BVal_BoxInt64,
        FOAM_BVal_BoxNat64,
        FOAM_BVal_BoxFlo64,
        FOAM_BVal_UnboxBits64,
        FOAM_BVal_UnboxInt64,
        FOAM_BVal_UnboxNat64,
        FOAM_BVal_UnboxFlo64,
        FOAM_BVal_IsBoxBits64,
        FOAM_BVal_IsBoxInt64,
        FOAM_BVal_IsBoxNat64,
        FOAM_BVal_IsBoxFlo64,
        /* Bounded constructors are appended AO29-compatible BCalls. */
        FOAM_BVal_Box32Bits64,
        FOAM_BVal_Box32Int64,
        FOAM_BVal_Box32Nat64,
        FOAM_BVal_Box32Flo64,
        FOAM_BVal_Box32Bits128,
        FOAM_BVal_Box64Bits128,
        /* D073 Pair operations use Pair-coded managed Box references. */
        FOAM_BVal_Pair_New,
        FOAM_BVal_Pair_Car,
        FOAM_BVal_Pair_Cdr,
        FOAM_BVal_Pair_SetCar,
        FOAM_BVal_Pair_SetCdr,
        FOAM_BVal_BoxPair,
        FOAM_BVal_UnboxPair,
        FOAM_BVal_IsBoxPair,
        /* D075 Arr references use MNode/code-7, appended for AO29 stability. */
        FOAM_BVal_BoxArr,
        FOAM_BVal_UnboxArr,
        FOAM_BVal_IsBoxArr,
        /* D078 Het references use MNode/code-4, appended for AO29 stability. */
        FOAM_BVal_BoxHet,
        FOAM_BVal_UnboxHet,
        FOAM_BVal_IsBoxHet,
        /* D079 Gar references use MNode/code-3, appended for AO29 stability. */
        FOAM_BVal_BoxGar,
        FOAM_BVal_UnboxGar,
        FOAM_BVal_IsBoxGar,
        /* B41.7a: backend/link queries append stable AO29 ordinals. */
        FOAM_BVal_HostEnvironment,
        FOAM_BVal_HostHasNativeIntegers,
        FOAM_BVal_HostHasGmpProvider,
        FOAM_BVal_HostUsesBdwGc,
        /* B41.7b: signed immediate IData, not generic Int64 boxing. */
        FOAM_BVal_TryBoxIData,
        FOAM_BVal_UnboxIData,
        FOAM_BVal_IsBoxIData,
        /* Compiler-private scalar transfer operations. Old ordinals stay fixed. */
        FOAM_BVal_RepCellLow,
        FOAM_BVal_RepCellHigh,
        FOAM_BVal_RepCellJoin,
        FOAM_BVal_DataBufferPrepare,
        FOAM_BVal_DataBufferEnsure,
        FOAM_BVal_DataBufferGet,
        FOAM_BVal_DataBufferSet,
        FOAM_BVal_DataBufferCapture,
        FOAM_BVal_DataCall,
        /* REP1 pure representation queries; existing AO ordinals stay fixed. */
        FOAM_BVal_SFixBits,
        FOAM_BVal_SFloBits,
        FOAM_BVAL_LIMIT
};
constexpr bool
foamHostQuery(unsigned op)
{
        return op >= FOAM_BVal_HostEnvironment && op <= FOAM_BVal_HostUsesBdwGc;
}
constexpr bool
foamRepresentationQuery(unsigned op)
{
        return op == FOAM_BVal_SFixBits || op == FOAM_BVal_SFloBits;
}
// Shared by folding and backends; unknown/unsupported targets leave out intact.
extern bool foamRepresentationParameter(unsigned op, const aldor::scalar::Target &, AInt &out);
/* Persistent target requirements, distinct from transient optimizer facts. */
extern bool foamBoxProfileSupported(unsigned, const aldor::scalar::Target &);
extern unsigned foamNativeBoxProfile();

static_assert(FOAM_BVAL_START == 0);
static_assert(FOAM_BVAL_LIMIT <= 2048, "legacy builtins exceed family zero");

enum foamProtoTag {
   FOAM_PROTO_START,
        FOAM_Proto_Foam = FOAM_PROTO_START,
        FOAM_Proto_Fortran,
        FOAM_Proto_C,
        FOAM_Proto_Lisp,
        FOAM_Proto_Init,
        FOAM_Proto_Include,
        FOAM_Proto_Other,
   FOAM_PROTO_LIMIT
};

enum foamDDeclTag {
        FOAM_DDecl_LocalEnv,
        FOAM_DDecl_NonLocalEnv,
        FOAM_DDecl_Param,
        FOAM_DDecl_Local,
        FOAM_DDecl_Fluid,
        FOAM_DDecl_Multi,
        FOAM_DDecl_Union,
        FOAM_DDecl_Record,
        FOAM_DDecl_TrailingArray,
        FOAM_DDecl_Consts,
        FOAM_DDecl_Global,
        FOAM_DDecl_FortranSig,
        FOAM_DDecl_CSig,
   FOAM_DDECL_LIMIT
};

enum foamGDeclDirTag {
        FOAM_GDecl_Export,
        FOAM_GDecl_Import
};

typedef enum foamBValTag       FoamBValTag;
typedef enum foamProtoTag      FoamProtoTag;
typedef enum foamDDeclTag      FoamDDeclTag;
typedef enum foamGDeclDirTag   FoamGDeclDirTag;

enum foamHaltCode {
        FOAM_Halt_BadDependentType      = 101,
        FOAM_Halt_NeverReached          = 102,
        FOAM_Halt_BadUnionCase          = 103,
        FOAM_Halt_AssertFailed          = 104,
        FOAM_Halt_BadFortranRecursion   = 105,
        FOAM_Halt_BadPointerWrite       = 106
};

#ifdef __cplusplus
# include <cassert>
# include <cstddef>
# include <cstdint>
# include <type_traits>

union foam;
union foamArg;

/*
 * Pointer-sized C++ handle for the Store-backed FOAM representation.
 * Node layout and Store allocation remain unchanged.
 */
class Foam {
      public:
        Foam() = default;
        constexpr Foam(std::nullptr_t) noexcept : rep_(nullptr)
        {
        }

        static Foam
        fromPointer(void *p) noexcept
        {
                return Foam(p);
        }
        static Foam
        fromPacked(AInt bits) noexcept
        {
                return Foam(bits);
        }
        void *
        asPointer() const noexcept
        {
                return rep_;
        }
        AInt
        packed() const noexcept
        {
                return static_cast<AInt>(
                        reinterpret_cast<std::uintptr_t>(rep_));
        }

        foam *
        operator->() const noexcept
        {
                return rep_;
        }
        bool
        isNull() const noexcept
        {
                return rep_ == nullptr;
        }
        explicit
        operator bool() const noexcept
        {
                return !isNull();
        }

        FoamTag  tag() const noexcept;
        Length  &argc() const noexcept;
        foamArg *argv() const noexcept;

        friend bool
        operator==(Foam a, Foam b) noexcept
        {
                return a.rep_ == b.rep_;
        }
        friend bool
        operator!=(Foam a, Foam b) noexcept
        {
                return !(a == b);
        }
        friend bool
        operator==(Foam a, std::nullptr_t) noexcept
        {
                return a.isNull();
        }
        friend bool
        operator!=(Foam a, std::nullptr_t) noexcept
        {
                return !a.isNull();
        }

      private:
        explicit Foam(void *p) noexcept : rep_(reinterpret_cast<foam *>(p))
        {
        }
        explicit Foam(AInt bits) noexcept
            : rep_(reinterpret_cast<foam *>(static_cast<std::uintptr_t>(bits)))
        {
        }
        foam *rep_;
};

static_assert(sizeof(Foam) == sizeof(void *));
static_assert(alignof(Foam) == alignof(void *));
static_assert(std::is_trivially_copyable_v<Foam>);
static_assert(std::is_standard_layout_v<Foam>);
#endif

/*
 * Compiler object declarations that depend on Foam being a complete C++
 * handle.  Keep this include after the handle definition: axlobs.h includes
 * several headers with Foam members by value.
 */
# include "axlobs.h"

/******************************************************************************
 *
 * :: Structures for interpreting FOAM tree forms.
 *
 ******************************************************************************/

/*
 * Generic views.
 */

struct foamHdr {
        BPack(FoamTag)          tag;
        BPack(UByte)            mark;    /* Foam Audit tag */
        BPack(UByte)            dvMark;  /* deadvar elim tag */
        /* Semantic flags survive optimizer scratch use. Keeping these in the
         * scratch union makes a definition number or pointer an invalid bool
         * and can change dead-code decisions in optimized compiler builds. */
        bool                    pure;
        bool                    fixed;
        bool                    lazy;
        SrcPos                  pos;     /* src pos of FOAM_Seq elements */
        union {
                OptInfo         opt;     /* info for optimizer */
                Symbol          sym;     /* ... to be used in genc */
                int             defNo;   /* Used by of_copyp.c (see file) */
                UdInfoList      defList; /* Reaching definitions (of_copyp.c)*/
                ExpInfo         expInfo; /* for common subexpr elimination */
                InvInfo         invInfo; /* for loop optimization */
#if EDIT_1_0_n1_AB
                FoamUses        fuses;   /* foamLoc pointer to SSA use list */
#endif
        } info;
        int                     defnId;  /* Implementation info (for defns) */
        Syme                    syme;    /* syme for imports */
        Length                  argc;
};

union foamArg {
        Foam      code;
        AInt      data;
        MutString str;
        BInt      bint;
};

struct foamGen {
        struct foamHdr  hdr;
        foamArg         argv[NARY];
};


# define foamNewNil()           foamNew(FOAM_Nil, (int) 0)

struct foamNil {
        struct foamHdr          hdr;
};


# define foamNewChar(c)         foamNew(FOAM_Char, 1, (AInt)(c))

struct foamChar {
        struct foamHdr          hdr;
        AInt                    CharData;
};


# define foamNewBool(b)          foamNew(FOAM_Bool, 1, (AInt)(b))

struct foamBool {
        struct foamHdr          hdr;
        AInt                    BoolData;
};


# define foamNewByte(b)         foamNew(FOAM_Byte, 1, (AInt)(b))

struct foamByte {
        struct foamHdr          hdr;
        AInt                    ByteData;
};


# define foamNewHInt(h)         foamNew(FOAM_HInt, 1, (AInt)(h))

struct foamHInt {
        struct foamHdr          hdr;
        AInt                    HIntData;
};


# define foamNewSInt(i)         foamNew(FOAM_SInt, 1, (AInt)(i))

struct foamSInt {
        struct foamHdr          hdr;
        AInt                    SIntData;
};

# define foamNewBInt(b)         foamNew(FOAM_BInt, 1, (b))

struct foamBInt {
        struct foamHdr          hdr;
        BInt                    BIntData;
};

extern Foam     foamNewSFlo(SFloat);
# define foamToSFlo(foam)       ((foam)->foamSFlo.SFloData)

struct foamSFlo {
        struct foamHdr          hdr;
        SFloat                  SFloData;
};

extern Foam     foamNewDFlo(DFloat);
# define foamToDFlo(foam)       ((foam)->foamDFlo.DFloData)

struct foamDFlo {
        struct foamHdr          hdr;
        DFloat                  DFloData;
};

struct foamWord {
        struct foamHdr          hdr;
        AInt                    data;
};

struct foamArb {
        struct foamHdr          hdr;
        AInt                    data[2];
};

struct foamArr {
        struct foamHdr          hdr;
        AInt                    baseType;
        AInt                    eltv[NARY];
};

struct foamRec {
        struct foamHdr          hdr;
        AInt                    format;
        Foam                    eltv[NARY];
};

struct foamRRec {
        struct foamHdr          hdr;
        AInt                    nargs;
        Foam                    fmt; /* FOAM_Values holding raw sizes */
        Foam                    values; /* FOAM_Values holding raw values */
};

#ifdef NEW_FORMATS
#define foamNewProg(x,m,t,f,ib,p,l,fl,le,b) \
        foamNew(FOAM_Prog, 13, (AInt)(x),(AInt)(m),(AInt)(t),(AInt)(f),\
                (AInt)(ib), (AInt)0, (AInt)0, (AInt)0, (AInt)(p), l, fl, le, b)
#else
#define foamNewProg(x,m,t,f,ib,p,l,fl,le,b) \
        foamNew(FOAM_Prog, 13, (AInt)(x),(AInt)(m),(AInt)(t),(AInt)(f),\
                (AInt)(ib), (AInt)0, (AInt)0, (AInt)0 , p, l, fl, le, b)
#endif

struct foamProg {
        struct foamHdr          hdr;
        AInt                    endOffset;
        AInt                    nLabels;
        AInt                    retType;
        AInt                    format;
        AInt                    infoBits;

        AInt                    size;
        AInt                    time;       /* estimated exec. time       */
        AInt                    auxInfo;

#ifdef NEW_FORMATS
        AInt                    params;
#else
        Foam                    params;
#endif
        Foam                    locals;
        Foam                    fluids;
        Foam                    levels;
        Foam                    body;
};

#define foamNewClos(env, prog)   foamNew(FOAM_Clos,2, env, prog)

struct foamClos {
        struct foamHdr          hdr;
        Foam                    env;
        Foam                    prog;
};

#define foamNewGDecl(ty,id,f,pr,dir) foamNew(FOAM_GDecl,6,(AInt)(ty),id, \
                                             (AInt)FOAM_Nil,f, \
                                             (AInt)(pr),(AInt)(dir))
#define foamGDeclSetRType(fm,ty)        ((fm)->foamGDecl.rtype = (ty))

struct foamGDecl {
        struct foamHdr          hdr;
        AInt                    type;
        MutString                  id;
        AInt                    rtype;
        AInt                    format;         /* for rec-valued vars */
        AInt                    dir;
        AInt                    protocol;
};

#define foamNewDecl(ty,id,f) foamNew(FOAM_Decl,4,(AInt)(ty),id, \
                                     (AInt) SYME_NUMBER_UNASSIGNED, f)

struct foamDecl {
        struct foamHdr          hdr;
        AInt                    type;
        MutString                  id;
        AInt                    symeIndex;
        AInt                    format;         /* for rec-valued vars */
};

#define foamNewEmptyDDecl(u) foamNew(FOAM_DDecl, 1, (AInt) u)

struct foamDDecl {
        struct foamHdr          hdr;
        AInt                    usage;
        Foam                    argv[NARY];
};

struct foamDFluid {
        struct foamHdr          hdr;
        AInt                    argv[NARY];
};

struct foamDEnv {
        struct foamHdr          hdr;
        AInt                    argv[NARY];
};

struct foamDFmt {
        struct foamHdr          hdr;
        Foam                    argv[NARY];
};


#define foamNewDef(l,r)         foamNew(FOAM_Def, 2, l, r)

struct foamDef {
        struct foamHdr          hdr;
        Foam                    lhs;
        Foam                    rhs;
};

struct foamDDef {
        struct foamHdr          hdr;
        Foam                    argv[NARY];
};

#define foamNewPar(i)           foamNew(FOAM_Par, 1, (AInt)(i))

struct foamPar {
        struct foamHdr          hdr;
        AInt                    index;
};


#define foamNewLoc(i)           foamNew(FOAM_Loc, 1, (AInt)(i))


struct foamLoc {
        struct foamHdr          hdr;
        AInt                    index;
};


#define foamNewLex(l,i)         foamNew(FOAM_Lex, 2, (AInt)(l), (AInt)(i))

struct foamLex {
        struct foamHdr          hdr;
        AInt                    level;
        AInt                    index;
};

#define foamNewGlo(i)           foamNew(FOAM_Glo, 1, (AInt)(i))

struct foamGlo {
        struct foamHdr          hdr;
        AInt                    index;
};

#define foamNewConst(i)         foamNew(FOAM_Const, 1, (AInt)(i))

struct foamConst {
        struct foamHdr          hdr;
        AInt                    index;
};

#define foamNewFluid(i)         foamNew(FOAM_Fluid, 1, (AInt)(i))

struct foamFluid {
        struct foamHdr          hdr;
        AInt                    index;
};

#define foamNewEnv(l)           foamNew(FOAM_Env, 1, (AInt)(l))

struct foamEnv {
        struct foamHdr          hdr;
        AInt                    level;
};

#define foamNewEEnv(l,e)          foamNew(FOAM_EEnv, 2, (AInt)(l), e)

struct foamEEnv {
        struct foamHdr          hdr;
        AInt                    level;
        Foam                    env;
};

#define foamNewPRef(idx, prog)  foamNew(FOAM_PRef, 2, idx, prog)

struct foamPRef {
        struct foamHdr          hdr;
        AInt                    idx;
        Foam                    prog;
};

#define foamNewLabel(l)         foamNew(FOAM_Label, 1, (AInt)(l))

struct foamLabel {
        struct foamHdr          hdr;
        AInt                    label;
};

#define foamNewPtr(v)           foamNew(FOAM_Ptr, 1, v)

struct foamPtr {
        struct foamHdr          hdr;
        Foam                    val;
};

#define foamNewCProg(v)         foamNew(FOAM_CProg, 1, v)

struct foamCProg {
        struct foamHdr          hdr;
        Foam                    prog;
};

#define foamNewCEnv(v)          foamNew(FOAM_CEnv, 1, v)

struct foamCEnv {
        struct foamHdr          hdr;
        Foam                    env;
};

#define foamNewLoose(v)         foamNew(FOAM_Loose, 1, v)

struct foamLoose {
        struct foamHdr          hdr;
        Foam                    loc;
};

#define foamNewEEnsure(e)       foamNew(FOAM_EEnsure, 1, e)

struct foamEEnsure {
        struct foamHdr          hdr;
        Foam                    env;
};

#define foamNewEInfo(env)               foamNew(FOAM_EInfo, 1, env)

struct foamEInfo {
        struct foamHdr          hdr;
        Foam                    env;
};

#define foamNewAElt(t,a,n)      foamNew(FOAM_AElt,3,(AInt)(t),a,n)

struct foamAElt {
        struct foamHdr          hdr;
        AInt                    baseType;
        Foam                    index;
        Foam                    expr;
};

#define foamNewRRNew(f,n)       foamNew(FOAM_RRNew, 2, (AInt)n, f)

struct foamRRNew {
        struct foamHdr                  hdr;
        AInt                    argc;
        Foam                    fmt;
};


#define foamNewRRElt(r,n,f)     foamNew(FOAM_RRElt,3,(AInt)(n),f,r)

struct foamRRElt {
        struct foamHdr          hdr;
        AInt                    field;
        Foam                    fmt;
        Foam                    data;
};


#define foamNewRRFmt(f)         foamNew(FOAM_RRFmt,1,f)

struct foamRRFmt {
        struct foamHdr           hdr;
        Foam                     fmt; /* FOAM values holding raw sizes */
};


#define foamNewRElt(f,r,n)      foamNew(FOAM_RElt,3,(AInt)(f),r,(AInt)(n))

struct foamRElt {
        struct foamHdr          hdr;
        AInt                    format;
        Foam                    expr;
        AInt                    field;
};

#define foamNewIRElt(f,r,n)     foamNew(FOAM_IRElt,3,(AInt)(f),r,(AInt)(n))

struct foamIRElt {
        struct foamHdr          hdr;
        AInt                    format;
        Foam                    expr;
        AInt                    field;
};

#define foamNewTRElt(i,r,x,n)     foamNew(FOAM_TRElt,4,i,r,x,n)

struct foamTRElt {
        struct foamHdr          hdr;
        AInt                    format;
        Foam                    expr;
        Foam                    index;
        AInt                    field;
};

#define foamNewEElt(f,e,l,n)    foamNew(FOAM_EElt,4,(AInt)(f),e,(AInt)(l),(AInt)(n))

struct foamEElt {
        struct foamHdr          hdr;
        AInt                    env;
        Foam                    ref;
        AInt                    level;
        AInt                    lex;
};


#define foamNewBVal(o)          foamNew(FOAM_BVal, 1, (AInt)(o))

struct foamBVal {
        struct foamHdr          hdr;
        AInt                    builtinTag;
};


#define foamNewUnimp(s)         foamNew(FOAM_Unimp, 1, s)

struct foamUnimp {
        struct foamHdr          hdr;
        MutString                  str;
};


#define foamNewNOp()            foamNew(FOAM_NOp, (int) 0)

struct foamNOp {
        struct foamHdr          hdr;
};

#define foamNewSet(l,r)         foamNew(FOAM_Set, 2, l, r)

struct foamSet {
        struct foamHdr          hdr;
        Foam                    lhs;
        Foam                    rhs;
};

#define foamNewIf(c,l)         foamNew(FOAM_If, 2, c, l)

struct foamIf {
        struct foamHdr          hdr;
        Foam                    test;
        AInt                    label;
};

struct foamSeq {
        struct foamHdr          hdr;
        Foam                    argv[NARY];
};

#define foamNewANew(t,s)        foamNew(FOAM_ANew, 2, t, s)

struct foamANew {
        struct foamHdr          hdr;
        AInt                    eltType;
        Foam                    size;
};

#define foamNewRNew(f)          foamNew(FOAM_RNew, 1, f)

struct foamRNew {
        struct foamHdr          hdr;
        AInt                    format;
};

#define foamNewTRNew(f,s)       foamNew(FOAM_TRNew, 2, f, s)

struct foamTRNew {
        struct foamHdr          hdr;
        AInt                    format;
        Foam                    size;
};

#define foamNewCast(t, e)       foamNew(FOAM_Cast, 2, t, e)

struct foamCast {
        struct foamHdr          hdr;
        AInt                    type;
        Foam                    expr;
};

#define foamNewNonAssoc(e)      foamNew(FOAM_NonAssoc, 1, e)
struct foamNonAssoc {
        struct foamHdr hdr;
        Foam expr;
};

struct foamPCall {
        struct foamHdr          hdr;
        AInt                    protocol;
        AInt                    type;
        Foam                    op;
        Foam                    argv[NARY];
};

struct foamBCall {
        struct foamHdr          hdr;
        AInt                    op;
        Foam                    argv[NARY];
};

struct foamCCall {
        struct foamHdr          hdr;
        AInt                    type;
        Foam                    op;
        Foam                    argv[NARY];
};

struct foamOCall {
        struct foamHdr          hdr;
        AInt                    type;
        Foam                    op;
        Foam                    env;
        Foam                    argv[NARY];
};

struct foamCFCall {
        struct foamHdr          hdr;
        Foam                    clos;
        AInt                    fmt;
        AInt                    retFmt;
        Foam                    argsPtr;
};

struct foamOFCall {
        struct foamHdr          hdr;
        Foam                    prog;
        Foam                    env;
        AInt                    fmt;
        AInt                    retFmt;
        Foam                    argsPtr;
};

struct foamSelect {
        struct foamHdr          hdr;
        Foam                    op;
        AInt                    argv[NARY];     /* labels */
};

#define foamNewUnit(f,b)  foamNew(FOAM_Unit,2,f,b)

struct foamUnit {
        struct foamHdr          hdr;
        Foam                    formats;
        Foam                    defs;
};

#define foamNewKill(v)          foamNew(FOAM_Kill, 1, v)

#define foamNewPushEnv(f,p) foamNew(FOAM_PushEnv,2,f,p)

struct foamPushEnv {
        struct foamHdr          hdr;
        AInt                    format;
        Foam                    parent;
};

#define foamNewPopEnv() foamNew(FOAM_PopEnv, 0)

struct foamPopEnv {
        struct foamHdr          hdr;
};

#define foamNewMFmt(f,v)        foamNew(FOAM_MFmt, 2, f, v)

struct foamMFmt {
        struct foamHdr          hdr;
        AInt                    format;
        Foam                    value;
};

struct foamValues {
        struct foamHdr          hdr;
        Foam                    argv[NARY];
};

struct foamKill {
        struct foamHdr          hdr;
        Foam                    place;
};

#define foamNewFree(v)          foamNew(FOAM_Free, 1, v)

struct foamFree {
        struct foamHdr          hdr;
        Foam                    place;
};

#define foamNewGoto(l)          foamNew(FOAM_Goto, 1, (AInt)(l))

struct foamGoto {
        struct foamHdr          hdr;
        AInt                    label;
};

#define foamNewThrow(t,v)       foamNew(FOAM_Throw, 2, t, v)

struct foamThrow {
        struct foamHdr          hdr;
        Foam                    tag;
        Foam                    val;
};

#define foamNewCatch(r, v)      foamNew(FOAM_Catch, 2, r, v)

struct foamCatch {
        struct foamHdr          hdr;
        Foam                    ref;
        Foam                    expr;
};

#define foamNewProtect(v, e, a) foamNew(FOAM_Protect, 3, v, e, a)

struct foamProtect {
        struct foamHdr          hdr;
        Foam                    val;
        Foam                    expr;
        Foam                    after;
};

#define foamNewReturn(v)      foamNew(FOAM_Return, 1, v)

struct foamReturn {
        struct foamHdr          hdr;
        Foam                    value;
};


union foam {
        struct foamHdr          hdr;
        struct foamGen          foamGen;

        struct foamNil          foamNil;
        struct foamChar         foamChar;
        struct foamBool         foamBool;
        struct foamByte         foamByte;
        struct foamHInt         foamHInt;
        struct foamSInt         foamSInt;
        struct foamBInt         foamBInt;
        struct foamSFlo         foamSFlo;
        struct foamDFlo         foamDFlo;
        struct foamWord         foamWord;
        struct foamArb          foamArb;
        struct foamArr          foamArr;
        struct foamRec          foamRec;
        struct foamRRec         foamRRec;
        struct foamProg         foamProg;
        struct foamClos         foamClos;

        struct foamDecl         foamDecl;
        struct foamGDecl        foamGDecl;
        struct foamDDecl        foamDDecl;
        struct foamDFluid       foamDFluid;
        struct foamDEnv         foamDEnv;
        struct foamDFmt         foamDFmt;
        struct foamDef          foamDef;
        struct foamDDef         foamDDef;

        struct foamPar          foamPar;
        struct foamLoc          foamLoc;
        struct foamLex          foamLex;
        struct foamGlo          foamGlo;
        struct foamFluid        foamFluid;
        struct foamConst        foamConst;
        struct foamEnv          foamEnv;
        struct foamEEnv         foamEEnv;
        struct foamPRef         foamPRef;
        struct foamLabel        foamLabel;
        struct foamPtr          foamPtr;
        struct foamCProg        foamCProg;
        struct foamCEnv         foamCEnv;
        struct foamLoose        foamLoose;
        struct foamEEnsure      foamEEnsure;
        struct foamEInfo        foamEInfo;
        struct foamAElt         foamAElt;
        struct foamRElt         foamRElt;
        struct foamRRElt        foamRRElt;
        struct foamIRElt        foamIRElt;
        struct foamTRElt        foamTRElt;
        struct foamEElt         foamEElt;
        struct foamBVal         foamBVal;

        struct foamUnimp        foamUnimp;
        struct foamNOp          foamNOp;
        struct foamSet          foamSet;
        struct foamIf           foamIf;
        struct foamSeq          foamSeq;
        struct foamSelect       foamSelect;
        struct foamANew         foamANew;
        struct foamRNew         foamRNew;
        struct foamRRNew        foamRRNew;
        struct foamTRNew        foamTRNew;
        struct foamCast         foamCast;
        struct foamNonAssoc     foamNonAssoc;
        struct foamPCall        foamPCall;
        struct foamBCall        foamBCall;
        struct foamCCall        foamCCall;
        struct foamOCall        foamOCall;
        struct foamCFCall       foamCFCall;
        struct foamOFCall       foamOFCall;
        struct foamPushEnv      foamPushEnv;
        struct foamPopEnv       foamPopEnv;
        struct foamMFmt         foamMFmt;
        struct foamRRFmt        foamRRFmt;
        struct foamValues       foamValues;

        struct foamUnit         foamUnit;

        struct foamKill         foamKill;
        struct foamFree         foamFree;
        struct foamGoto         foamGoto;
        struct foamThrow        foamThrow;
        struct foamCatch        foamCatch;
        struct foamProtect      foamProtect;
        struct foamReturn       foamReturn;
};

#ifdef __cplusplus
inline FoamTag
Foam::tag() const noexcept
{
        return static_cast<FoamTag>(rep_->hdr.tag);
}
inline Length &
Foam::argc() const noexcept
{
        return rep_->hdr.argc;
}
inline foamArg *
Foam::argv() const noexcept
{
        return rep_->foamGen.argv;
}
#endif

/******************************************************************************
 *
 * :: Tables of information about instructions, operations and protocols
 *
 ******************************************************************************/

struct foam_info {
        FoamTag                 tag;
        SExpr                   sxsym;
        String             str;
        short                   argc;      /* -1 => N-ary */
        String             argf;

};

#if EDIT_1_0_n1_06
#define FOAM_BVAL_MAX_ARGC    5
#define FOAM_BVAL_MAX_RETC    4
#else
#define FOAM_BVAL_MAX_ARGC    4
#define FOAM_BVAL_MAX_RETC    4
#endif

struct foamBVal_info {
        FoamBValTag             tag;
        SExpr                   sxsym;
        String             str;
        BPack(bool)             hasSideFx;
        BPack(unsigned)         argCount;
        BPack(FoamTag)          argTypes[FOAM_BVAL_MAX_ARGC];
        BPack(FoamTag)          retType;
        BPack(unsigned)         retCount;
        BPack(FoamTag)          retTypes[FOAM_BVAL_MAX_RETC];
};

struct foamProto_info {
        FoamProtoTag            tag;
        SExpr                   sxsym;
        String             str;
};

struct foamDDecl_info {
        FoamDDeclTag    tag;
        SExpr           sxsym;
        String     str;
};

extern struct foam_info      foamInfoTable[];
extern struct foamBVal_info  foamBValInfoTable[];
extern struct foamProto_info foamProtoInfoTable[];
extern struct foamDDecl_info foamDDeclInfoTable[];

#define foamInfo(tag)       (foamInfoTable    [(int)(tag)-(int)FOAM_START])
// Historical metadata only: reject before indexing even at indirect macro sites.
extern struct foamBVal_info &foamLegacyBuiltinInfo(AInt);
#define foamBValInfo(tag)   foamLegacyBuiltinInfo(tag)
#define foamProtoInfo(tag)  (foamProtoInfoTable[(int)(tag)-(int)FOAM_PROTO_START])
#define foamDDeclInfo(tag)  (foamDDeclInfoTable[(int)(tag)])

#define foamStr(tag)        (foamInfo(tag).str)
#define foamBValStr(tag)    (foamBValInfo(tag).str)
#define foamBValRetType(tag)((FoamTag) foamBValInfo(tag).retType)
#define foamProtoStr(tag)   (foamProtoInfo(tag).str)

#define foamSExpr(tag)      (foamInfo(tag).sxsym)
#define foamBValSExpr(tag)  (foamBValInfo(tag).sxsym)
#define foamProtoSExpr(tag) (foamProtoInfo(tag).sxsym)
#define foamDDeclSExpr(tag) (foamDDeclInfo(tag).sxsym)

#define foamIdTag(sym)      ((FoamTag)      symCoInfo(sym)->foamTagVal)
#define foamBValIdTag(sym)  ((FoamBValTag)  symCoInfo(sym)->foamTagVal)
#define foamProtoIdTag(sym) ((FoamProtoTag) symCoInfo(sym)->foamTagVal)

#define foamProgIndex(foam) \
        ((foam)->foamProg.levels->foamDEnv.argv[0])


/******************************************************************************
 *
 * :: Basic operations
 *
 ******************************************************************************/

/* Foam field access */
#ifdef __cplusplus
#define foamTag(foam)        ((foam).tag())
#else
#define foamTag(foam)        ((FoamTag) ((foam)->hdr.tag))
#endif
#define foamMark(foam)       ((foam)->hdr.mark)
#define foamDvMark(foam)     ((foam)->hdr.dvMark)
#define foamPos(foam)        ((foam)->hdr.pos)
#define foamOptInfo(foam)    ((foam)->hdr.info.opt)
#define foamPure(foam)       ((foam)->hdr.pure)
#define foamFixed(foam)      ((foam)->hdr.fixed)
#define foamLazy(foam)       ((foam)->hdr.lazy)
#define foamSyme(foam)       ((foam)->hdr.syme)
#define foamStab(foam)       ((foam)->hdr.info.stab)

/******************************************************************************
 *
 * :: Info Bits
 *
 *****************************************************************************/

#define IB_SIDE         (1 << 0)        /* has side effects */
#define IB_LEAF         (1 << 1)        /* prog is a leaf */
#define IB_GENERATOR    (1 << 2)        /* prog is a generator */
#define IB_GETTER       (1 << 3)        /* prog is a getter function */
#define IB_INLINEME     (1 << 4)        /* prog should be inlined */
#define IB_USESFLUIDS   (1 << 5)        /* Prog uses fluid variables */
#define IB_FORCER       (1 << 6)        /* Prog is a forcer for consts */

#define IB_INLINEINFO    (1 << 7)       /* Remaining info bits availables? */
#define IB_DONTINLINEME  (1 << 8)       /* prog should never be inlined  */
#define IB_HASCONSTS     (1 << 9)       /* prog contains some (Const ..) */
#define IB_NOOCALLS      (1 << 10)      /* prog contains no OCalls       */
#define IB_SINGLESTMT    (1 << 11)      /* prog has a single statement   */
#define IB_CALLEDONCE    (1 << 12)      /* prog is called once.          */
#define IB_NOENVUSE      (1 << 13)      /* Prog does not refer to its environment */
#define IB_LOOP_EXPANDED (1 << 14)      /* Avoid expanding scalar remainders again */
#define IB_BOX_PROFILE_SHIFT 15
#define IB_BOX_PROFILE_MASK (3 << IB_BOX_PROFILE_SHIFT)
#define foamProgBoxProfile(x) \
        (((x)->foamProg.infoBits & IB_BOX_PROFILE_MASK) >> IB_BOX_PROFILE_SHIFT)

/* Foam prog information bits */
#define foamProgIsSidingEffect(x) ((x)->foamProg.infoBits & IB_SIDE)
#define foamProgIsLeaf(x)         ((x)->foamProg.infoBits & IB_LEAF)
#define foamProgIsGenerator(x)    ((x)->foamProg.infoBits & IB_GENERATOR)
#define foamProgIsGetter(x)       ((x)->foamProg.infoBits & IB_GETTER)
#define foamProgInlineMe(x)       ((x)->foamProg.infoBits & IB_INLINEME)
#define foamProgUsesFluids(x)     ((x)->foamProg.infoBits & IB_USESFLUIDS)
#define foamProgIsForcer(x)       ((x)->foamProg.infoBits & IB_FORCER)

#define foamProgHasInlineInfo(x) ((x)->foamProg.infoBits & IB_INLINEINFO)
#define foamProgDontInlineMe(x)  ((x)->foamProg.infoBits & IB_DONTINLINEME)
#define foamProgHasConsts(x)     ((x)->foamProg.infoBits & IB_HASCONSTS)
#define foamProgHasNoOCalls(x)   ((x)->foamProg.infoBits & IB_NOOCALLS)
#define foamProgHasSingleStmt(x) ((x)->foamProg.infoBits & IB_SINGLESTMT)
#define foamProgIsCalledOnce(x)  ((x)->foamProg.infoBits & IB_CALLEDONCE)
#define foamProgHasNoEnvUse(x)   ((x)->foamProg.infoBits & IB_NOENVUSE)


#define foamProgSetHasInlineInfo(x)  ((x)->foamProg.infoBits |= IB_INLINEINFO)
#define foamProgSetLeaf(x)           ((x)->foamProg.infoBits |= IB_LEAF)
#define foamProgSetGenerator(x)      ((x)->foamProg.infoBits |= IB_GENERATOR)
#define foamProgSetGetter(x)         ((x)->foamProg.infoBits |= IB_GETTER)
#define foamProgSetInlineMe(x)       ((x)->foamProg.infoBits |= IB_INLINEME)
#define foamProgSetSide(x)           ((x)->foamProg.infoBits |= IB_SIDE)
#define foamProgSetUsesFluid(x)      ((x)->foamProg.infoBits |= IB_USESFLUIDS)
#define foamProgSetForcer(x)         ((x)->foamProg.infoBits |= IB_FORCER)

#define foamProgSetDontInlineMe(x)   ((x)->foamProg.infoBits |= IB_DONTINLINEME)
#define foamProgSetHasConsts(x)      ((x)->foamProg.infoBits |= IB_HASCONSTS)
#define foamProgSetHasNoOCalls(x)    ((x)->foamProg.infoBits |= IB_NOOCALLS)
#define foamProgSetHasSingleStmt(x)  ((x)->foamProg.infoBits |= IB_SINGLESTMT)
#define foamProgSetIsCalledOnce(x)   ((x)->foamProg.infoBits |= IB_CALLEDONCE)
#define foamProgSetNoEnvUse(x)       ((x)->foamProg.infoBits |= IB_NOENVUSE)
extern unsigned foamBoxProfile(Foam);
extern unsigned foamRequireBoxProfile(Foam, unsigned inherited = 0);

#define foamProgUnsetSide(x)         ((x)->foamProg.infoBits &= ~IB_SIDE)
#define foamProgUnsetLeaf(x)         ((x)->foamProg.infoBits &= ~IB_LEAF)

#define foamProgUnsetHasConsts(x)     ((x)->foamProg.infoBits &= ~IB_HASCONSTS)
#define foamProgUnsetHasNoOCalls(x)   ((x)->foamProg.infoBits &= ~IB_NOOCALLS)
#define foamProgUnsetHasSingleStmt(x) ((x)->foamProg.infoBits &= ~IB_SINGLESTMT)
#define foamProgUnsetIsCalledOnce(x)  ((x)->foamProg.infoBits &= ~IB_CALLEDONCE)
#define foamProgUnsetNoEnvUse(x)      ((x)->foamProg.infoBits &= ~IB_NOENVUSE)

#ifdef __cplusplus
#define foamArgc(foam)         ((foam).argc())
#define foamArgv(foam)         ((foam).argv())
#else
#define foamArgc(foam)         ((foam)->hdr.argc)
#define foamArgv(foam)         ((foam)->foamGen.argv)
#endif

/* Predefined slots in the format section of a unit. */
#define globalsSlot     0
#define constsSlot      1
#define lexesSlot       2
#define fluidsSlot      3
#ifdef NEW_FORMATS
#define paramsSlot      4
#define emptyFormatSlot 5
#define envUsedSlot     0
#define FOAM_FORMAT_START 6
#else
#define emptyFormatSlot 4
#define envUsedSlot     0
#define FOAM_FORMAT_START 5
#endif

#define foamUnitFormats(foam)   ((foam)->foamUnit.formats)
#define foamUnitGlobals(foam)   \
        (foamArgv((foam)->foamUnit.formats)[globalsSlot].code)
#define foamUnitConstants(foam) \
        (foamArgv((foam)->foamUnit.formats)[constsSlot].code)
#define foamUnitLexicals(foam)  \
        (foamArgv((foam)->foamUnit.formats)[lexesSlot].code)
#define foamUnitFluids(foam)    \
        (foamArgv((foam)->foamUnit.formats)[fluidsSlot].code)
#ifdef NEW_FORMATS
#define foamUnitParams(foam)    \
        (foamArgv((foam)->foamUnit.formats)[paramsSlot].code)
#endif

/* map a function over a foam tree */
#define foamIter(foam, arg, argumentAction)                             \
Statement( {                                                            \
        String     argf     = foamInfo(foamTag(foam)).argf;        \
        Length          _i;                                             \
                                                                        \
        for (_i = 0; _i < foamArgc(foam); _i++, argf++) {               \
                if (*argf == '*') argf--;                               \
                if (*argf == 'C') {                                     \
                          Foam   *arg = (Foam *) foamArgv(foam)+_i;     \
                          Statement(argumentAction);                    \
                 }                                                      \
        }                                                               \
})


extern void              foamInit       (void);
extern bool              foamNeedsScalarAwarePasses    (Foam);
extern bool              foamHasNonAssoc(Foam);
// Analysis/final-backend view only; never peel association boundaries for algebra.
extern Foam              foamSkipNonAssoc(Foam);
extern bool              foamHasNewBuiltins (Foam);
extern bool              foamIsNewBuiltin (Foam);
extern Foam              foamNormalizeBuiltins (Foam, Foam formats = nullptr, Foam prog = nullptr);
extern void              foamBuiltinValidate (Foam);
extern bool              foamBuiltinMustEvaluate (Foam);
extern FoamTag           foamBuiltinResultType (Foam);
extern void              foamRejectInternalExecution (Foam);
extern void              foamRejectBuiltinExecution (Foam, const char *);

extern Foam              foamNewEmpty   (FoamTag t, Length argc);

#ifdef __cplusplus
/*
 * foamNew constructs the compiler's in-memory FOAM tree.  The historical
 * C varargs interface fetched every argument as Foam even though callers
 * supplied a mixture of Foam, AInt/enums, strings and other pointers.
 * That is undefined behaviour and, on Win64/LLP64, could read a 32-bit
 * integer argument as a 64-bit pointer (for example 4 -> 0x100000004).
 *
 * Keep the convenient n-ary constructor notation, but make argument
 * transport type-safe inside the C++20 compiler.  argc is the allocated
 * arity and may exceed the number of supplied values; several builders
 * intentionally fill remaining slots later.
 */
template <class T>
inline void
foamNewSetArg(foamArg &arg, T value)
{
        using U = std::remove_cv_t<std::remove_reference_t<T>>;

        if constexpr (std::is_same_v<U, Foam>)
                arg.code = value;
        else if constexpr (std::is_enum_v<U> || std::is_integral_v<U>)
                arg.data = static_cast<AInt>(value);
        else if constexpr (std::is_pointer_v<U>)
                arg.data = static_cast<AInt>(
                        reinterpret_cast<std::uintptr_t>(value));
        else
                static_assert(!sizeof(U), "unsupported foamNew argument type");
}

// B41.0: recognize logical Bool independently of bitstrings. Raw legacy or
// foreign noncanonical payloads require a compatibility proof, not masking.
// Casts and predicate evaluation belong to the forthcoming optimizer steps.
inline bool foamBoolConstantValue(Foam foam, bool &value)
{
        if (!foam || foamTag(foam)!=FOAM_Bool || foamArgc(foam)!=1)
                return false;
        AInt payload=foam->foamBool.BoolData;
        if (payload!=0 && payload!=1) return false;
        value=payload==1;
        return true;
}

inline void foamCanonicalizeScalarLiteral(Foam foam)
{
        int width = foamFixedBitWidth(foamTag(foam));
        if (!width) return;
        for (Length i = 0; i < foamArgc(foam); ++i)
                foamArgv(foam)[i].data &= 255;
        if (width < 8) foamArgv(foam)[0].data &= (1 << width) - 1;
}

template <class... Args>
inline Foam
foamNew(FoamTag tag, Length argc, Args... args)
{
        assert(sizeof...(Args) <= static_cast<std::size_t>(argc));

        Foam foam = foamNewEmpty(tag, argc);
        Length i = 0;
        (foamNewSetArg(foamArgv(foam)[i++], args), ...);
        foamCanonicalizeScalarLiteral(foam);
        return foam;
}
#endif

extern Foam              foamNewOfList  (FoamTag t, FoamList);
extern Foam              foamNewOfList1         (FoamTag t, AInt, FoamList);

extern SrcPos            foamDefaultPosition;   /* Used by foamNewXxx */

extern void              foamFree       (Foam);
extern Foam              foamCopy       (Foam);
extern Length            foamNodeCount  (Foam);

extern int               foamNaryStart  (FoamTag);

extern bool              foamEqual      (Foam, Foam);
extern Hash              foamHash       (Foam);

extern void              foamFreeNode   (Foam);
extern Foam              foamCopyNode   (Foam);

extern bool              foamAuditAll   (Foam, UShort);
extern bool              foamAudit      (Foam);
extern void              foamAuditSetAll(void);
extern bool              foamValidateProgLabels(Foam);
extern int               foamTagLimit   (void);
extern int               foamTagSpanLength(void);

extern bool              foamIsRef      (Foam);

extern int               foamPrint      (FILE *, Foam);
extern int               foamPrintDb    (Foam);
extern void              foamDumpToFile (Foam, MutString);

/*
 * Conversion and basic I/O.
 */
extern int               foamWrSExpr    (FILE *, Foam, ULong sxioMode);
extern Foam              foamRdSExpr    (FILE *, FileName *, int *lno);

extern SExpr             foamToSExpr    (Foam);
extern Foam              foamFrSExpr    (SExpr);

extern MutString            foamToString   (Foam);
extern Foam              foamFrString   (MutString);

extern int               foamToBuffer   (Buffer, Foam);
extern Foam              foamFrBuffer   (Buffer);

extern void              foamPosToBuffer   (Buffer, Foam);
extern void              foamPosFrBuffer   (Buffer, Foam);

extern void              foamPosBufPrint   (FILE *, Buffer);

extern Foam              foamFormatsFrBuffer    (Buffer);
extern Foam              foamConstFrBuffer      (Buffer, int);
extern Length            foamConstcFrBuffer     (Buffer);
extern void              foamConstvFrBuffer     (Buffer, Length, int *);
extern void              foamConstvFrFoam       (Foam, Length, Foam *);

extern Foam              foamGetProgHdrFrBuffer (Buffer, int);

/*
 * General utilities.
 */

extern FoamTag           foamExprType   (Foam, Foam, Foam, FoamBox, FoamBox,
                                         AInt *);
extern int               foamCountSubtreesOfKind(Foam foam, FoamTag kind);
/* The optional first statement captures a new DataType entry's incoming
 * transfer words before activation allocation can invoke another call. */
extern Foam              foamDataEntryCapture(Foam prog);

#define foamIsBCallOf(fm,bv)    \
        ((fm) && foamTag(fm) == FOAM_BCall && (fm)->foamBCall.op == (bv))
#define foamLocNo(fm,n) \
        (((fm) && foamTag(fm) == FOAM_Loc) ? (fm)->foamLoc.index : -1)
#define foamParNo(fm,n) \
        (((fm) && foamTag(fm) == FOAM_Par) ? (fm)->foamPar.index : -1)

#define foamDDeclArgc(foam)     (foamArgc(foam) - 1)
#define foamBCallArgc(foam)     (foamArgc(foam) - 1)

#define foamIsDecl(foam)        (foamTag(foam) == FOAM_Decl)

#define foamTRDDeclIDeclN(ddecl)   ((ddecl)->foamDDecl.argv[0]->foamDecl.format)
#define foamTRDDeclTDeclN(ddecl)   (foamDDeclArgc(ddecl) - (1+foamTRDDeclIDeclN(ddecl)))

#define foamTRDDeclIDecl(ddecl, n) ((ddecl)->foamDDecl.argv[1+(n)])
#define foamTRDDeclTDecl(ddecl, n) ((ddecl)->foamDDecl.argv     \
                                    [1+ foamTRDDeclIDeclN(ddecl) + (n)])

static inline bool
foamTRDDeclIsPointerFree(Foam format)
{
        if (!format || format->foamDDecl.usage != FOAM_DDecl_TrailingArray)
                return false;
        /* Entry0 describes the header/tail split, not an application field. */
        for (Length i = 1; i < foamDDeclArgc(format); ++i)
                if (!foamIsPointerFreeRepresentation(
                            format->foamDDecl.argv[i]->foamDecl.type))
                        return false;
        return true;
}

/*
 * This macro can be used to strip multiple casts from an expression. Be
 * careful where you use it otherwise you may introduce bad foam sharing.
 */
#define foamDereferenceCast(foam)  \
          while (foamTag(foam) == FOAM_Cast) \
                (foam) = (foam)->foamCast.expr;



/* May free substructure. */
extern Foam              foamNotThis            (Foam);
extern bool              foamIsData             (Foam);
extern bool              foamHasSideEffect      (Foam);
extern bool              foamIsControlFlow      (Foam);

#endif /* !_FOAM_H_ */

