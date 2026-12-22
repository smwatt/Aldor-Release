----------------------------- sal_binpow.as ----------------------------------
--
-- This file provides binary powering for arithmetic systems
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: BinaryPowering: Manuel Bronstein; 22/11/94; created.
-- Historical documentation: BinaryPowering: Manuel Bronstein; 7/9/98; added small
-- characteristic method.
+++: Binary exponentiation of elements of $T$ with exponents in $Z$.
BinaryPowering(T:ArithmeticType, Z:IntegerType): with {
	+++: Returns $a^n$ by binary exponentiation. The exponent $n$ must be nonnegative.
	binaryExponentiation: (T, Z) -> T;
	+++: Returns $a^n$ by binary exponentiation, allowing storage of both $a$ and
	+++: $n$ to be destroyed or reused. The exponent must be nonnegative. Both arguments
	+++: must be locally allocated and must not share storage with other elements;
	+++: operations may create aliases.
	binaryExponentiation!: (T, Z) -> T;
} == add {
	local m1:MachineInteger			== { import from Z; machine(-1)}
	binaryExponentiation!(a:T, b:Z):T	== binPow!(1, a, b);

	if T has CopyableType and Z has CopyableType then {
		binaryExponentiation(a:T, b:Z):T == binPow!(1, copy a, copy b);
	}
	else {
		binaryExponentiation(a:T, b:Z):T == {
			assert(b >= 0);
			zero? a or one? a => a;
			u:T := 1;
			while b > 0 repeat {
				if bit?(b, 0) then {
					zero?(u := u * a) => return u;
				}
				-- don't use in-place shift if not CopyableType
				if (b := shift(b, m1)) > 0 then {
					one?(a := a * a) => return u;
				}
			}
			u;
		}
	}

	-- returns u a^n, trashes u, a and b
	local binPow!(u:T, a:T, b:Z):T == {
		assert(b >= 0);
		zero? a or one? a => a;
		while b > 0 repeat {
			if bit?(b, 0) then {
				zero?(u := times!(u, a)) => return u;
			}
			if (b := shift!(b, m1)) > 0 then {
				one?(a := times!(a, a)) => return u;
			}
		}
		u;
	}
}

