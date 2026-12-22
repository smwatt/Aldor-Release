--------------------------------------------------------------------------------
--
-- sm_zevc.as: A basic category for multivariate polynomial exponents 
--              when the set of variables is finite.
--
--------------------------------------------------------------------------------
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, UWO, and University of Lille I, 2001
-- Copyright: Marc Moreno Maza
--------------------------------------------------------------------------------

-- cat IntegerExponentVectorCategory

#include "algebra"

macro { 
      Z == Integer;
      MI == MachineInteger;
}

-- Author: Marc Moreno Maza
-- Date Created: 09/07/01
-- Date Last Update: 10/07/01

-- Historical documentation: IntegerExponentVectorCategory: Marc Moreno Maza; 08/07/01;
-- created.
+++: Monomial exponents over the finite variable set $V$, represented by direct
+++: products of nonnegative integers. Degrees start at slot $1$; slot $0$ stores
+++: their sum, the total degree. Calling the inherited free! operation asserts that its
+++: argument will no longer be used.
define IntegerExponentVectorCategory(V: FiniteVariableType): Category == 
(    Join(ExponentCategory(V), DirectProductCategory(dim, Z)) with {
         exponent: PrimitiveArray Z -> %;
           ++ `exponent(p)' assumes that `p' has length `dim'
           ++ and that `p.0' is the sum of the `p.i' for
           ++ `i in `1..(dim-1)'. Then returns 
           ++ the exponent vector `e' such that `p.i' is
           ++ `degree(e,variable(i)$V)' for `i' in `1..(dim-1)'.
         parray: % -> PrimitiveArray Z;
           ++ `parray(e)' returns `p' such that 
           ++ `exponent(p)' returns `e'.
}   where {
      import from V;
      dim: MI == next(#$V);
})
