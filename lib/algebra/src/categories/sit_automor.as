----------------------------- sit_automor.as ------------------------------
-- Copyright (c) Manuel Bronstein 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-----------------------------------------------------------------------------

#include "algebra"


macro Z	== Integer;

-- Historical documentation: Automorphism: Manuel Bronstein; 4/11/94; created.
+++: Automorphism R provides automorphisms on $R$.
+++:
+++: Arguments: $R$: the ring on which the automorphisms operate.
Automorphism(R:Ring): Group with {
	+++: Returns $σ^n x$.
	+++:
	+++: $σ$ denotes an automorphism of $R$. $x$ denotes an element of $R$.
	+++: $n$ denotes the number of times to apply (optional).
	apply: (%, R, n:Integer == 1) -> R;
	+++: Returns the map corresponding to the action of $σ$ on the ring.
	+++:
	+++: $σ$ denotes an automorphism of $R$.
	function: % -> (R -> R);
	+++: Creates $σ$ with $σ x=f(x)$ for every $x∈ R$, where $f$
	+++: must be a ring morphism. The result is not assumed invertible; trying to use its
	+++: inverse raises an error.
	morphism: (R -> R) -> %;
	+++: Creates an invertible morphism with $σ x=f(x)$ and
	+++: $σ^{-1}x=f^{-1}(x)$. Both supplied maps must be ring morphisms and inverses
	+++: of each other.
	morphism: (R -> R, R -> R) -> %;
	+++: Creates an invertible morphism with $σ^n x=g(x,n)$ for every $x∈ R$.
	+++: The supplied map must represent ring morphisms and must also be defined for
	+++: negative integers. Use this form when powers can be computed more efficiently than
	+++: by repeated iteration, for example for $σ=1_R$.
	morphism: ((R, Z) -> R) -> %;
} == add {
	macro Rep == ((R, Z) -> R);

	1				== per((r:R, n:Z):R +-> r);
	inv(f:%):%			== per((r:R, n:Z):R +-> (rep f)(r, -n));
	(f:%)^(m:Z):%			== per((r:R, n:Z):R +-> (rep f)(r,n*m));
	morphism(f:(R, Z) -> R):%	== per f;
	morphism(f:R -> R, g:R -> R):%	== per((r:R,n:Z):R +-> iterat(f,g,n,r));
	morphism(f:R -> R):%		== morphism(f, noinverse);
	local iter(f:R->R, n:Z, r:R):R	== { for i in 1..n repeat r := f r; r }
	local ptr(f:%):Pointer		== f pretend Pointer;
	(u:%) = (v:%):Boolean		== { import from Pointer;ptr u = ptr v }
	apply(f:%, r:R, n:Z):R		== { zero? n => r; (rep f)(r, n) }
	function(f:%)(r:R):R		== { import from Z; f(r, 1) }

	extree(f:%):ExpressionTree == {
		import from Pointer, MachineInteger;
		extree(ptr(f)::MachineInteger);
	}

	local noinverse(r:R):R == {
		import from String;
		error "Morphism is not invertible";
	}

	local iterat(f:R->R, g:R->R, n:Z, r:R):R == {
		n < 0 => iter(g, -n, r);
		iter(f, n, r);
	}

	(f:%) * (g:%):% == {
		import from Z;
		f = g => f^2;
		per((s:R, n:Z):R +->
			iterat((r:R):R +-> f(g(r, 1), 1),
				(r:R):R +-> (inv g)((inv f)(r, 1), 1), n, s));
	}
}
