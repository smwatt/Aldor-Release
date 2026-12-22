----------------------------- sit_freemod.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2001
-- Copyright (c) Marc Moreno Maza 2001
-- Copyright (c) INRIA 2001
-- Copyright (c) LIFL 2001
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: FreeModule: Manuel Bronstein/Marc Moreno Maza; 26/4/2001;
-- merged from UnivariateFreeFiniteAlgebra (Sumit), and DirectProductAsModule and
-- DirectSumAsModule (BasicMath).
+++: FreeModule is a category for free modules over an arbitrary arithmetic system R and
+++: with respect to an arbitrary basis. Its elements are assumed to have finite support.
+++:
+++: $R$ denotes the coefficient domain.
define FreeModule(R:Join(ArithmeticType, ExpressionType)): Category ==
	FreeLinearCombinationType R with {
	if R has Ring then Module(R pretend Ring);
        if R has GcdDomain then {
                +++: Returns the greatest common divisor of the coefficients of $m$.
                content: % -> R;
                +++: Returns $(c,c^{-1}m)$, where $c$ is the content of $m$.
                primitive: % -> (R, %);
                +++: Returns $(c,c^{-1}m)$, where $c$ is the content of $m$. The
                +++: input may be destroyed or reused. It must be locally allocated and
                +++: must not share storage with other elements; operations can create
                +++: aliases. Use the returned value after the call.
                primitive!: % -> (R, %);
                +++: Returns $c^{-1}m$, where $c$ is the content of $m$.
                primitivePart: % -> %;
                +++: Returns $c^{-1}m$, where $c$ is the content of $m$. The
                +++: input may be destroyed or reused. It must be locally allocated and
                +++: must not share storage with other elements; operations can create
                +++: aliases. Use the returned value after the call.
                primitivePart!: % -> %;
	}
	+++: Returns true if $m = r e$ for $r ∈ R$ and $e$ an element of the basis,
	+++: false otherwise.
	+++:
	+++: term?(0) returns true.
	+++:
	+++: $m$ denotes an element of the module.
	term?: % -> Boolean;
	+++: Returns the leading coefficient of $m$, or zero when $m=0$.
	+++:
	+++: See coefficients from UnivariateFreeLinearArithmeticType, nonZeroCoefficients.
	leadingCoefficient: % -> R;
	+++: Returns the trailing coefficient of $m$, or zero when $m=0$.
	trailingCoefficient: % -> R;
	if R has Field then {
		+++: Returns $r^{-1}m$, where $r$ is the leading coefficient of $m$, or zero
		+++: when $m=0$.
		monic: % -> %;
		+++: Returns $r^{-1}m$, where $r$ is the leading coefficient of $m$, or zero
		+++: when $m=0$. The input may be destroyed or reused. It must be locally allocated
		+++: and must not share storage with other elements; operations can create aliases. Use
		+++: the returned value after the call.
		monic!: % -> %;
	}
	+++: Returns a generator that produces all the nonzero coefficients of $m$.
	+++:
	+++: $m$ denotes an element of the module.
	nonZeroCoefficients: % -> Generator R;
	+++: Returns $m-r e$, where $r$ is the leading coefficient of $m$ and $e$
	+++: its corresponding basis element. Returns zero when $m=0$.
	reductum: % -> %;
	+++: Returns $m-r e$, where $r$ is the leading coefficient of $m$ and $e$
	+++: its corresponding basis element. Returns zero when $m=0$. The input may be
	+++: destroyed or reused. It must be locally allocated and must not share storage with
	+++: other elements; operations can create aliases. Use the returned value after the
	+++: call.
	reductum!: % -> %;
	+++: support(m) generates the terms of m, i.e. the smallest number of pairs $(r,e)$
	+++: where $e$ lies in the basis and whose sum is $m$.
	+++:
	+++: $m$ denotes an element of the module.
	support: % -> Generator Cross(R, %);
	default {
		term?(p:%):Boolean	== zero? reductum p;
		reductum!(p:%):%	== reductum p;

		nonZeroCoefficients(p:%):Generator R == generate {
			for term in support p repeat {
				(r, e) := term;
				yield r;
			}
		}

		map(f:R -> R)(p:%):% == {
			q:% := 0;
			for term in support p repeat {
				(c, n) := term;
				q := add!(q, f c, n);
			}
			q;
		}

		if R has Field then {
			-- TEMPORARY: WANT THOSE DEFS EVENTUALLY
			-- content(p:%):R		== 1;
			-- primitivePart(p:%):%	== p;
			-- primitive(p:%):(R, %)	== (1, p);

			monic(p:%):% == {
				import from R;
				zero? p or one?(a := leadingCoefficient p) => p;
				inv(a) * p;
			}

			monic!(p:%):% == {
				import from R;
				zero? p or one?(a := leadingCoefficient p) => p;
				times!(inv a, p);
			}
		}

		if R has GcdDomain then {
			local field?:Boolean	== R has Field;

			content(p:%):R == {
				field? => 1;
				gcd nonZeroCoefficients p;
			}

			primitivePart!(p:%):% == {
				field? => p;
				(c, q) := primitive! p;
				q;
			}

			primitivePart(p:%):% == {
				field? => p;
				(c, q) := primitive p;
				q;
			}

			primitive!(p:%):(R, %) == {
				import from R;
				field? => (1, p);
				one?(c := content p) => (c, p);
				(c, map!((r:R):R +-> quotient(r, c)) p);
			}

			primitive(p:%):(R, %) == {
				import from R;
				field? => (1, p);
				one?(c := content p) => (c, p);
				(c, map((r:R):R +-> quotient(r, c)) p);
			}
		}
	}
}

