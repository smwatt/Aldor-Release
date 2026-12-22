-- Prefix/infix equivalence must preserve conditional branch ownership.
-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#pile

#library Conditions "condprov.ao"
import from Conditions, SingleInteger, Boolean

choose(n: SingleInteger): SingleInteger ==
	import from PositiveGate(n)
	if (>)(n, 0) then rising() else falling()

chooseNot(n: SingleInteger): SingleInteger ==
	import from PositiveGate(n)
	if not (n > 0) then falling() else rising()

chooseNested(n: SingleInteger, m: SingleInteger): SingleInteger ==
	import from NestedGate(n, m)
	if (>)(n, 0) and (>)(m, 0) then both() else other()

verify(value: Boolean): () ==
	not value => error "conditional atom value mismatch"

verify(choose(7) = 8)
verify(choose(-3) = -4)
verify(choose(0) = -1)
verify(chooseNot(7) = 8)
verify(chooseNot(-3) = -4)
verify(chooseNot(0) = -1)
verify(chooseNested(2, 3) = 5)
verify(chooseNested(-2, 3) = -1)
verify(chooseNested(2, -3) = -1)
verify(chooseNested(0, 0) = -1)
print << "Conditional atoms values: PASS=10 FAIL=0 SKIP=0" << newline
