------------------------------ sit_fset.as ------------------------------
-- Copyright (c) Manuel Bronstein 1997
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1997
-----------------------------------------------------------------------------

#include "algebra"


macro {
	Z	== Integer;
	TREE	== ExpressionTree;
	anon	== (-"\Box");
}

-- Historical documentation: FiniteSet: Manuel Bronstein; 17/2/97; created.
+++: Finite sets.
define FiniteSet:Category == Join(ExpressionType, TotallyOrderedType) with {
	+++: Returns the number of elements of the type.
	#: Z;
	+++: Returns p as an expression tree, using x as root variable name.
	+++:
	+++: $p$ denotes an element. $x$ denotes a name for the variables.
	apply: (%, TREE) -> TREE;
	+++: Returns the index of $p$.
	+++:
	+++: See lookup(FiniteSet).
	+++:
	+++: $p$ denotes an element.
	index: % -> Z;
	+++: Returns the element with index $j$.
	+++:
	+++: See index(FiniteSet).
	+++:
	+++: $j$ denotes an index.
	lookup: Z -> %;
	+++: Returns a random element.
	random: () -> %;
	default {
		extree(x:%):TREE== { import from String,Symbol; x extree anon; }
		(x:%) < (y:%):Boolean	== { import from Z; index x < index y; }

		apply(x:%, t:TREE):TREE == {
			import from Z, List TREE;
			ExpressionTreeSubscript [t, extree index x];
		}

		random():% == {
			import from Z;
			lookup next(random()$Z mod #$%);
		}
	}
}
