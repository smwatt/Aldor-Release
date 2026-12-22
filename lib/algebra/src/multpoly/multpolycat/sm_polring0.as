--------------------------------------------------------------------------------
--
-- sm_polring0.as: A basic category constructor to define polynomial domains
-- either as finite abelian monoid rings (as in AXIOM or most computer algebra
-- systems) or simply as the results of repeated iterations of the rule
-- `R -> R[X]' (as in classical algebra textbooks) without building monomials
-- explicitely.
--
--------------------------------------------------------------------------------
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, UWO and University of Lille I, 2001
-- Copyright: Marc Moreno Maza
--------------------------------------------------------------------------------

-- cat PolynomialRing0

#include "algebra"


macro { 
      NNI == Integer;
      UPP == IndexedFreeRRing(%,NNI);
}

-- Author: Marc Moreno Maza
-- Date Createds: 09/12/97
-- Date Last Update: 12/07/01

-- Historical documentation: PolynomialRing0: Marc Moreno Maza; 08/07/01; created.
+++: Polynomial rings over $R$ with variables in $V$. For finite
+++: $V=\{v_1,…,v_l\}$ this is $R[v_1,…,v_l]$; in general monomials form
+++: the free abelian monoid on $V$, with the induced lexicographical order by
+++: default.
+++:
+++: $V$ need not satisfy VariableType: any totally ordered set can serve, including a
+++: set of algebraically independent numbers. This category provides the free-algebra
+++: operations; PolynomialRing adds differentiation, evaluation and related operations.
define PolynomialRing0(R:Join(ArithmeticType, ExpressionType),
   V: Join(TotallyOrderedType, ExpressionType)): Category == 
   	Join(PolynomialTypeRing(R, V), FreeAlgebra R) with {
        default {
	   -- this default is for commutative variables only
           univariate(P: UPP)(p: %,v: V): P == {
              ground? p => p::P;
              terms: P := 0;
              local lwz: List Cross(V, NNI);
              local d: NNI;
              for pair in support(p) repeat {
                 (r, m) := pair;
                 lwz := empty;
                 d := 0;
                 for wz in variableProduct(m) repeat {
                    (w: V, z: NNI) := wz;
                    if w = v then { 
                       d := z;
                    } else {
                       lwz := cons(wz,lwz);
                    }
                 }
                 if zero? d then {
                    m := r * m;
                 } else {
                    m := term(r,generator(lwz));
                 }
                 terms := add!(terms, m, d);
              }
              terms;
           }     
	}
     }



#if ALDORTEST

---------------------- test polring0.as --------------------------
#include "algebra"
#include "aldortest"

macro {
	B == Boolean;
        Z == Integer;
	N == Integer;
}

main():() == {
   import from String, Symbol, MachineInteger, Integer, TextWriter;

   R1 == Integer;
   R2 == SmallPrimeField(41);
   V == OrderedVariableTuple(-"x",-"y",-"z");
   x: V := variable(1)$V;
   y: V := variable(2)$V;
   z: V := variable(3)$V;
   lv: List(V) == [x,y,z];
   E1 == MachineIntegerDegreeLexicographicalExponent(V);

   import from R1, R2, E1;

   P1 == DistributedMultivariatePolynomial1(R1,V,E1);
   P2 == DistributedMultivariatePolynomial1(R2,V,E1);
   P3 == SparseIntegerMultivariatePolynomial(V);

   lr1: List(R1) == [-1,-3,6,12,-18,21,24,111,-789,103];
   lr2: List(R2) == [r1 :: R2 for r1 in lr1];
   n1: Z := (#lr1) :: Z;  
   degMax := n1;

   le1: List(E1) == [exponent(0,0,0), exponent(1,0,0), exponent(0,1,0), exponent(0,0,1), exponent(1,2,3),  exponent(3,2,1), exponent(2,3,1), exponent(1,2,0), exponent(2,1,0), exponent(1,1,1)];


   pack1 == PolynomialRing0TestPackage(R1,V,P1);
   lp1: List List Cross (R1, List V, List N)  == makeZoo(lr1,lv,degMax, n1 * n1 * n1)$pack1;
   errors: Z := PRTest(lp1,false,false)$pack1;
   if zero? errors  then {
      stdout << " OK " << newline;
   } else {
      stdout << " ERROR " << newline;
   }

   stdout << newline << "... with DMP1 mod p ... ";
   pack2 == PolynomialRing0TestPackage(R2,V,P2);
   lp2: List List Cross (R2, List V, List N)  == makeZoo(lr2,lv,degMax, n1 * n1 * n1)$pack2;
   errors: Z := PRTest(lp2,false,false)$pack2;
   if zero? errors  then {
      stdout << " OK " << newline;
   } else {
      stdout << " ERROR " << newline;
   }

--   stdout << newline << "... with RMP over Z ... ";
--   pack3 == PolynomialRing0TestPackage(R1,V,P3 pretend PolynomialRing0(R1,V));
--   lp3: List List Cross (R1, List V, List N)  == makeZoo(lr1,lv,degMax, n1)$pack3;
--   errors: Z := PRTest(lp3,false,false)$pack3;
--   if zero? errors  then {
--      stdout << " OK " << newline;
--   } else {
--      stdout << " ERROR " << newline;
--   }
--   TEST FAILED: ERROR

}


main();

stdout << endnl;

#endif
