--------------------------------------------------------------------------------
--
-- sm_dirprodc.as: A category for finite cartesian (or direct) product
--                of a type.
--
--------------------------------------------------------------------------------
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, UWO, and University of Lille I, 2001
-- Copyright: Marc Moreno Maza
--------------------------------------------------------------------------------

-- cat DirectProductCategory

#include "algebra"

-- Author: Marc Moreno Maza
-- Date Created: 09/07/01
-- Date Last Update: 10/07/01

-- Historical documentation: DirectProductCategory: Marc Moreno Maza; 08/07/01; created.
+++: Cartesian products of $dim$ copies of $T$. Components are indexed from
+++: firstIndex through lastIndex, so $dim=lastIndex-firstIndex+1$.
+++:
+++: Designed for multivariate monomials in at most $dim$ variables, or $dim-1$
+++: when one component stores total degree.
define DirectProductCategory(dim: MachineInteger, T: ExpressionType): 
 Category == Join(ExpressionType, CopyableType, LinearStructureType T) with {
        bracket: Tuple(T) -> %;
          ++ `bracket(t)' returns the product with components 
          ++ `element(t.i)'. This assumes that `t' has length 
          ++ `dim'.
        lastIndex: MachineInteger;
          ++ `lastIndex' returns `firstIndex + dim - 1'
          ++ that is the biggest index of a product.
        generator: % -> Generator(T);
          ++ `generator(x)' traverses `x' starting from the
          ++ component associated with `firstIndex'.
	map: ((T,T) -> T) -> (%, %) -> %;
	  ++ `map(f)(x, y)' returns the product with components
	  ++ `f(x.i, y.i)'.
        map: (T -> T) -> % -> %;
          ++ `map(f)(x)' returns the same as 
          ++ `[f(x.i) for i in firstIndex..dim]'.

        +++: Maps the function onto every component. May modify the input product.
        map!: (T -> T) -> % -> %;
        default {
            extree(x: %): ExpressionTree == {
                  import from MachineInteger, T, List(ExpressionTree);
                  ExpressionTreeList [extree (x.i) for i in firstIndex..lastIndex];
            }
        }
}
