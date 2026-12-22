------------------------------ sal_intcat.as ---------------------------------
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;


-- Historical documentation: IntegerType: Manuel Bronstein; 28/9/98; created.
+++: Types representing integers.
define IntegerType:Category ==
	Join(OrderedArithmeticType, BooleanArithmeticType, HashType,
			InputType, OutputType, SerializableType) with {
		+++: Tests bit $n$ of $a$. The index $n$ must be nonnegative; bit $0$ is
		+++: the rightmost bit.
		bit?: (%, Z) -> Boolean;
		+++: Returns a copy of $a$ with bit $n$ cleared. The index $n$ must be
		+++: nonnegative; bit $0$ is the rightmost bit.
		clear: (%, Z) -> %;
		+++: Returns a copy of $a$ with bit $n$ set. The index $n$ must be
		+++: nonnegative; bit $0$ is the rightmost bit.
		set: (%, Z) -> %;
		+++: Converts a machine integer to this type.
		coerce: Z -> %;
		+++: Returns the low machine word as a MachineInteger; higher words are lost if the
		+++: value exceeds a machine word.
		machine: % -> Z;
		+++: Returns the pair (a quo b, a rem b). The divisor $b$ must be nonzero.
		divide: (%, %) -> (%, %);
		+++: Returns the unique remainder $m$ with $0 \le m < |n|$ and
		+++: $a\equiv m\pmod n$, for nonzero machine integer $n$. This specialization
		+++: permits more efficient implementations.
		mod: (%, Z) -> Z;
		+++: Returns the unique remainder $m$ with $0 ≤ m < |b|$ and
		+++: $a\equiv m\pmod b$, for $b≠0$. This is more expensive than rem and is not
		+++: guaranteed compatible with quo.
		mod: (%, %) -> %;
		+++: Returns $(a-(a$ rem $b))/b$ for nonzero $b$.
		quo: (%, %) -> %;
		+++: Returns a remainder $r$ with $-|b|<r<|b|$ and $a\equiv r\pmod b$, for
		+++: $b≠0$.
		rem: (%, %) -> %;
		+++: Tests whether the argument is even.
		even?: % -> Boolean;
		+++: Tests whether the argument is odd.
		odd?: % -> Boolean;
		+++: Returns $a! = \prod_{i=1}^a i$ for a nonnegative integer $a$.
		factorial: % -> %;
		+++: Returns a greatest common divisor of the two arguments.
		gcd: (%, %) -> %;
		+++: Returns a least common multiple of the two arguments.
		lcm: (%, %) -> %;
		integer: Literal -> %;
		+++: Returns the binary bit length $n$ of $a$: bit $n-1$ is set and every bit
		+++: $m≥ n$ is clear.
		length: % -> Z;
		+++: Returns $a+1$.
		next: % -> %;
		+++: Returns $a-1$.
		prev: % -> %;
		+++: For positive $b$, returns (found?, n). If found? is true, $a=n^b$;
		+++: otherwise,
		+++:
		+++: $$
		+++: n^b < a < (n+1)^b\,.
		+++: $$
		nthRoot: (%, %) -> (Boolean, %);
		+++: Returns a random integer.
		random: () -> %;
		+++: Returns a random integer with $n$ limbs, where $n$ is a positive size.
		random: Z -> %;
		+++: Shifts $a$ left by $n$ places when $n≥0$, or right by $-n$ places
		+++: when $n≤0$.
		shift: (%, Z) -> %;
		+++: Shifts $a$ left by $n$ places when $n≥0$, or right by $-n$ places
		+++: when $n≤0$, without copying it. The argument may be modified or lost; retain
		+++: the result before using it again, as in `x := shift!(x, n)`.
		shift!:(%, Z) -> %;
		default {
			commutative?:Boolean	== true;
			lcm(a:%, b:%):% 	== (a * b) quo gcd(a, b);
			next(a:%):%		== a + 1;
			prev(a:%):%		== a - 1;
			set(a:%, n:Z):%		== a \/ shift(1, n);
			clear(a:%, n:Z):%	== a /\ ~(shift(1, n));
			hash(a:%):Z		== machine a;
			odd?(a:%):Boolean	== ~even? a;
			shift!(a:%, n:Z):%	== shift(a, n);
			(a:%) mod (n:Z):Z	== machine(a mod (n::%));

			-- THE IMPLEMENTATION FROM Machine USES a % 2!!!
			even?(a:%):Boolean	== zero?(a /\ 1);

			factorial(n:%):% == {
				assert(n >= 0);
				m:% := 1; p := n;
				while p > 1 repeat {
					m := times!(m, p);
					p := prev p;
				}
				m;
			}

			(a:%) mod (b:%):% == {
				assert(b ~= 0);
				(r := a rem b) < 0 => r + abs b;
				r;
			}
		}
}
