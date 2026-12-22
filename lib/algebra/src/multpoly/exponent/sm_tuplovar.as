------------------------------------------------------------------------------
--
-- sm_tupleovar.as: A basic constructor for sets of ordered variables
--
------------------------------------------------------------------------------
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, UWO and University of Lille I, 2001
-- Copyright: Marc Moreno Maza
--------------------------------------------------------------------------------

#include "algebra"

-- Author: Marc Moreno Maza
-- Date Created: 23/05/01
-- Date Last Update: 09/07/01

-- Historical documentation: OrderedVariableTuple: Marc Moreno Maza; 08/07/01; created.
+++: Finite ordered variables defined by the symbols in $t$, with the first symbol
+++: giving the greatest variable. Implemented by OrderedVariableList using the same
+++: symbols in the same order.
OrderedVariableTuple(t:Tuple Symbol): FiniteVariableType with {

} == (OrderedVariableList(ls) add { 

} where {
     list(x: Tuple Symbol): List(Symbol) == {
        import from MachineInteger, Tuple(Symbol), List(Symbol);
        y == [element(x,i) for i in 1..length(x)];
     }
     ls == list(t);
})
