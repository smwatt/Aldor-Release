------------------------------- sit_gcd.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: GcdDomain: Manuel Bronstein; 13/12/94; created.
+++: Commutative Gcd domains.
define GcdDomain: Category == IntegralDomain with {
	+++: Returns a greatest common divisor of the two arguments.
	+++:
	+++: See gcdquo.
	gcd: (%, %) -> %;
	+++: Returns a greatest common divisor of the two arguments. Both inputs may be
	+++: destroyed or reused. They must be locally allocated and must not share storage with
	+++: other elements; operations can create aliases.
	gcd!: (%, %) -> %;
	+++: Returns a greatest common divisor of all generated elements. For types such as
	+++: polynomials this can be more efficient than iterating the binary operation.
	gcd: Generator % -> %;
	+++: Returns a least common multiple of the two arguments.
	lcm: (%, %) -> %;
	+++: Returns a least common multiple of the elements in the list.
	lcm: List % -> %;
	+++: Returns $(g,y_1,y_2)$ with $g=\gcd(x_1,x_2)$ and $x_1=g y_1$,
	+++: $x_2=g y_2$.
	+++:
	+++: See gcd.
	gcdquo: (%, %) -> (%, %, %);
	+++: Returns $(g,[y_1,…,y_n])$ for the list $[x_1,…,x_n]$, with
	+++: $g=\gcd(x_1,…,x_n)$ and $x_i=g y_i$. For types such as polynomials this
	+++: can be more efficient than iterating the binary operation.
	gcdquo: List % -> (%, List %);
	default {
		gcd!(a:%, b:%):% == gcd(a, b);

		lcm(a:%, b:%):% == {
			(g, aa, bb) := gcdquo(a, b);
			aa * b;
		}

		-- note: lcm/l * gcd/l is NOT always  */l if #l > 2
		-- however, lcm(a_1,...,a_n) = g lcm(b_1,...,b_n)
		-- where g = gcd(a_1,...,a_n) and b_i = a_i / g
		-- uses iterative lcm for the b_i's
		lcm(l:List %):%	== {
			import from Boolean;
			empty? l => 1;
			empty? rest l => first l;
			empty? rest rest l => lcm(first l, first rest l);
			(g, quotients) := gcdquo l;
			m := first quotients;
			while ~empty?(quotients := rest quotients) repeat
				m := lcm(m, first quotients);
			g * m;
		}

		-- default is compute the gcd, then divide
		-- some gcd algorithms yield the cofactors (e.g. modgcd/heugcd)
		gcdquo(a:%, b:%):(%, %, %) == {
			unit?(g := gcd(a, b)) => (1, a, b);
			(g, quotient(a, g), quotient(b, g));
		}

		gcdquo(l:List %):(%, List %) == {
			unit?(g := gcd generator l) => (1, l);
			(g, [quotient(a, g) for a in l]);
		}

		-- default is iterative gcd
		-- must be coded specially where faster is possible (e.g. K[X])
		gcd(l:Generator %):% == {
			g := 0;
			for x in l repeat {
				g := gcd(g, x);
				unit? g => return 1;
			}
			g;
		}
	}
}
