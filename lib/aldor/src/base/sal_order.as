----------------------------- sal_order.as ----------------------------------
--
-- This file defines partially ordered types
--
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, and UWO, University of Lille I, 2001
-- Copyright: Marc Moreno Maza
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;


-- Historical documentation: PartiallyOrderedType: Marc Moreno Maza; 23/5/2001; created.
+++: Partially ordered types with a transitive strict comparison. Unequal elements may be
+++: incomparable: neither $x>y$ nor $y>x$ need hold. Equal elements are not
+++: strictly comparable.
define PartiallyOrderedType:Category == PrimitiveType with {
	+++: Tests whether $a$ is strictly smaller than $b$. If $a$ and $b$ are
	+++: incomparable, neither strict comparison holds.
	<: (%, %) -> Boolean;
	+++: Tests whether $a$ is strictly greater than $b$. If neither $a>b$ nor
	+++: $a=b$ holds, $a<b$ need not hold unless the type is totally ordered.
	>: (%, %) -> Boolean;
	+++: Tests whether $a$ is smaller than or equal to $b$.
	<=: (%, %) -> Boolean;
	+++: Tests whether $a$ is greater than or equal to $b$.
	>=: (%, %) -> Boolean;
	default {
		(a:%) > (b:%):Boolean	== ~(a <= b);
		(a:%) >= (b:%):Boolean	== (a = b) or (a > b);
		(a:%) <= (b:%):Boolean	== (a = b) or (a < b);
	}
}

