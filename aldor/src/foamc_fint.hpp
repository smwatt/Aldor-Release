/*****************************************************************************
 *
 * foamc_fint.hpp: C++20 typed transfer into the shared C99 implementation.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* C++20 typed transfer into the shared C99 implementation.
 * Adapted from v4. Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE. */
#ifndef ALDOR_FOAMC_FINT_HPP
#define ALDOR_FOAMC_FINT_HPP
#include "foamc_dispatch.h"
#include "foamop.h"
foamc_status foamcScalarEvaluate(FoamOp,const foamc_value *,foamc_result &);
namespace aldor::foamc {
using bits=FiBits128;
inline foamc_value to_value(bits b) noexcept { foamc_value v{};v.bits=b;return v; }
inline bits from_value(const foamc_value &v) noexcept { return v.bits; }
inline foamc_value from_foam_bits(FiBits128 b) noexcept { return to_value(b); }
inline void to_foam_bits(FiBits128 &b,const foamc_value &v) noexcept { b=v.bits; }
inline foamc_status evaluate(const foamc_request &r,const foamc_value *a,unsigned n,foamc_result &out) noexcept { return foamc_eval(&r,a,n,&out); }
}
#endif
