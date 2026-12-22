--------------------------------------------------------------------------------
--
-- sm_mievc.as: A basic category for multivariate polynomial exponents 
--              when the set of variables is finite.
--
--------------------------------------------------------------------------------
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, and UWO, University of Lille I, 2001
-- Copyright: Marc Moreno Maza
--------------------------------------------------------------------------------

-- cat MachineIntegerExponentVectorCategory

#include "algebra"

macro { 
      MI == MachineInteger;
}

-- Author: Marc Moreno Maza
-- Date Created: 09/07/01
-- Date Last Update: 12/07/01

-- Historical documentation: MachineIntegerExponentVectorCategory: Marc Moreno Maza;
-- 08/07/01; created.
+++: Monomial exponents over the finite variable set $V$, represented by direct
+++: products of nonnegative machine integers. Degrees start at slot $1$; slot $0$
+++: stores their sum, the total degree.
define MachineIntegerExponentVectorCategory(V: FiniteVariableType): Category == 
     Join(ExponentCategory(V), CopyableType, HashType) with {
         +++: Asserts that the input will no longer be used.
         free!: % -> ();
         exponent: Tuple MI -> %;
           ++ `exponent(t)' assumes that `t' has length `n'
           ++ where `n' is `#$V' and returns the exponent 
           ++ vector `e' such that `element(t,i)' is
           ++ `degree(e,variable(i)$V)' for `i' in `1..n'.
         exponent: PrimitiveArray MI -> %;
           ++ `exponent(p)' assumes that `p' has length `n+1'
           ++ where `n' is `#$V' and that `p.0' is the sum of 
           ++ the `p.i' for `i in `1..n'. Then returns 
           ++ the exponent vector `e' such that `p.i' is
           ++ `degree(e,variable(i)$V)' for `i' in `1..n'.
         parray: % -> PrimitiveArray MI;
           ++ `parray(e)' returns `p' such that 
           ++ `exponent(p)' returns `e'.
}
