-------------------------------------------------------------------------------
--
-- sm_midl.as: Degree-lexicographical exponent vectors 
--               of machine integers.
--
--------------------------------------------------------------------------------
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, UWO and University of Lille I, 2001
-- Copyright: Marc Moreno Maza
--------------------------------------------------------------------------------

-- ext MachineIntegerDegreeLexicographicalExponent

#include "algebra"

macro { 
      Z == Integer;
      MI == MachineInteger;
}

-- Author: Marc Moreno Maza
-- Date Created: 09/07/01
-- Date Last Update: 12/07/01


-- Historical documentation: MachineIntegerDegreeLexicographicalExponent: Marc Moreno Maza;
-- 08/07/01; created.
+++: Monomial exponents over the finite variable set $V$, ordered by the
+++: degree-lexicographical order induced by $V$. For $n=\#V$, a primitive array of
+++: $n+1$ machine integers stores the degree in variable $i$ in slot $i$, for
+++: $1≤ i≤ n$. Slot $0$ stores the sum of these degrees. Compare total degree
+++: first, then slots $1$ through $n$.
MachineIntegerDegreeLexicographicalExponent(V: FiniteVariableType): 
  MachineIntegerExponentVectorCategory(V) ==
   MachineIntegerDegreeReverseLexicographicalExponent(V) add { 
      Rep == PrimitiveArray(MI);
      import from V, Rep;
      local n__V: MI == #$V;
      (x: %) < (y: %) : Boolean == {
             xx := rep x;
             yy := rep y;
             import from Boolean;
             for i in 0..n__V repeat {
                 xx.i < yy.i => return true;
                 xx.i > yy.i => return false;
             }
             false;
      }
}
