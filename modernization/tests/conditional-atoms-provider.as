-- Conditional exports retain selected meanings across imported substitution.
-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#pile

import from SingleInteger

PositiveGate(n: SingleInteger): with
	if n > 0 then
		rising: () -> SingleInteger
	else
		falling: () -> SingleInteger
== add
	if n > 0 then
		rising(): SingleInteger == n + 1
	else
		falling(): SingleInteger == n - 1

NestedGate(n: SingleInteger, m: SingleInteger): with
	if n > 0 and m > 0 then
		both: () -> SingleInteger
	else
		other: () -> SingleInteger
== add
	if n > 0 and m > 0 then
		both(): SingleInteger == n + m
	else
		other(): SingleInteger == -1
