/*****************************************************************************
 *
 * foamc_dispatch.h: Semantic dispatch for the FOAM interpreter, NOT numeric
 * FOAM selectors.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Semantic dispatch for the FOAM interpreter, NOT numeric FOAM selectors.
 * A small mapping from resolved FoamOpDescriptor to foamc_operation is needed
 * at the integration boundary. No operation is assigned a wire number here.
 */
#ifndef ALDOR_FOAMC_DISPATCH_H
#define ALDOR_FOAMC_DISPATCH_H
#include "foamc_core.h"
#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
        FOAMC_OP_NOT,
        FOAMC_OP_AND,
        FOAMC_OP_OR,
        FOAMC_OP_XOR,
        FOAMC_OP_ANDNOT,
        FOAMC_OP_ORNOT,
        FOAMC_OP_NAND,
        FOAMC_OP_NOR,
        FOAMC_OP_XNOR,
        FOAMC_OP_EQ,
        FOAMC_OP_NE,
        FOAMC_OP_LT,
        FOAMC_OP_LE,
        FOAMC_OP_GT,
        FOAMC_OP_GE,
        FOAMC_OP_CMP,
        FOAMC_OP_SHL,
        FOAMC_OP_SHR,
        FOAMC_OP_SAR,
        FOAMC_OP_ROTL,
        FOAMC_OP_ROTR,
        FOAMC_OP_REVERSE1,
        FOAMC_OP_REVERSE8,
        FOAMC_OP_COMPRESS,
        FOAMC_OP_EXPAND,
        FOAMC_OP_EXTRACT,
        FOAMC_OP_INSERT,
        FOAMC_OP_CONCAT,
        FOAMC_OP_POPCOUNT,
        FOAMC_OP_CLZ,
        FOAMC_OP_CTZ,
        FOAMC_OP_ADD,
        FOAMC_OP_SUB,
        FOAMC_OP_MUL,
        FOAMC_OP_NEG,
        FOAMC_OP_ABS,
        FOAMC_OP_MIN,
        FOAMC_OP_MAX,
        FOAMC_OP_GCD,
        FOAMC_OP_LENGTH,
        FOAMC_OP_ISZERO,
        FOAMC_OP_ISNEG,
        FOAMC_OP_ISPOS,
        FOAMC_OP_QUO,
        FOAMC_OP_REM,
        FOAMC_OP_DIV,
        FOAMC_OP_MOD,
        FOAMC_OP_ZERO_EXTEND,
        FOAMC_OP_SIGN_EXTEND,
        FOAMC_OP_TRUNCATE,
        FOAMC_OP_INT_TO_NAT_SAT,
        FOAMC_OP_NAT_TO_INT_SAT,
        FOAMC_OP_ADD_MOD,
        FOAMC_OP_SUB_MOD,
        FOAMC_OP_MUL_MOD,
        FOAMC_OP_NEG_MOD,
        FOAMC_OP_INV_MOD,
        FOAMC_OP_MULINV_MOD,
        FOAMC_OP_POW_MOD,
        FOAMC_OP_ADD_STEP,
        FOAMC_OP_SUB_STEP,
        FOAMC_OP_MUL_HILO,
        FOAMC_OP_MUL_ADD_WIDE,
        FOAMC_OP_DIV_HILO,
        FOAMC_OP_DIV_STEP,
        FOAMC_OP_SHL_HILO,
        FOAMC_OP_SHR_HILO,
        FOAMC_OP_SAR_HILO,
        FOAMC_OP_FADD,
        FOAMC_OP_FSUB,
        FOAMC_OP_FMUL,
        FOAMC_OP_FDIV,
        FOAMC_OP_FMULADD,
        FOAMC_OP_FSQRT,
        FOAMC_OP_FNEG,
        FOAMC_OP_FABS,
        FOAMC_OP_FNEXT,
        FOAMC_OP_FPREV,
        FOAMC_OP_FCMP,
        FOAMC_OP_FEQ,
        FOAMC_OP_FNE,
        FOAMC_OP_FLT,
        FOAMC_OP_FLE,
        FOAMC_OP_FGT,
        FOAMC_OP_FGE,
        FOAMC_OP_FISZERO,
        FOAMC_OP_FISNEG,
        FOAMC_OP_FISPOS,
        FOAMC_OP_FISFINITE,
        FOAMC_OP_FISINF,
        FOAMC_OP_FISNAN,
        FOAMC_OP_FSIGNBIT,
        FOAMC_OP_FCOPYSIGN,
        FOAMC_OP_CHAR_VALID,
        FOAMC_OP_CHAR_CMP,
        FOAMC_OP_CHAR_EQ,
        FOAMC_OP_CHAR_NE,
        FOAMC_OP_CHAR_LT,
        FOAMC_OP_CHAR_LE,
        FOAMC_OP_CHAR_GT,
        FOAMC_OP_CHAR_GE,
        FOAMC_OP_CHAR_NEXT,
        FOAMC_OP_CHAR_PREV
} foamc_operation;

typedef union {
        foamc_bits128 bits;
        float         f32;
        double        f64;
} foamc_value;
typedef struct {
        foamc_operation op;
        unsigned
                width; /* declared operand width: BitsN or 32/64 for floating */
        foamc_signedness      signedness;
        foamc_arithmetic_mode mode;
        unsigned aux_width;    /* conversion target width, where applicable */
        unsigned start, count; /* field ops: provisional literal parameters */
} foamc_request;
typedef struct {
        unsigned count; /* 1 normally; 2 for Div and selected wide operations */
        foamc_value values[3];
} foamc_result;
/* This generic request interface does not encode FOAM checked-result tuples.
 * Checked BCall signatures are resolved by the scalar registry/evaluator. */
foamc_status foamc_eval(const foamc_request *request, const foamc_value *args,
                        unsigned argument_count, foamc_result *result);
#ifdef __cplusplus
}
#endif
#endif
