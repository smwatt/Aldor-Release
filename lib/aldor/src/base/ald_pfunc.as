-------------------------- ald_pfunc.as ---------------------------------
--
-- Partial functions, i.e. functions that are allowed to fail on some inputs
--
-- Copyright (c) Manuel Bronstein 1995
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1995-97
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: PartialFunction: Manuel Bronstein; 23/6/95; created.
+++: Partial functions from $R$ to $S$, allowed to fail on some elements of $R$.
PartialFunction(R:Type, S:Type): with {
	+++: Returns $\sigma x$. Use only when $x$ is known to lie in the domain of
	+++: $\sigma$; otherwise this may cause an error. Use \aldor{partialApply} when
	+++: domain membership is unknown.
	apply: (%, R) -> S;
	+++: Tests whether $x$ belongs to the domain of the partial function $\sigma$.
	inDomain?: (%, R) -> Boolean;
	+++: Returns the action of $\sigma$ on $R$. Applying the returned map outside its
	+++: domain may cause an error; use \aldor{partialMapping} when domain membership is
	+++: unknown.
	mapping: % -> (R -> S);
	+++: Returns the partial-valued action of $\sigma$ on $R$.
	partialMapping: % -> (R -> Partial S);
	+++: Returns the predicate defining the domain of $\sigma$.
	predicate: % -> (R -> Boolean);
	+++: Creates the partial function $\sigma$ with $\sigma x=f(x)$ for $x\in R$.
	partialFunction: (R -> Partial S) -> %;
	+++: Creates the partial function whose domain is defined by $p$ and whose action
	+++: there is $g$:
	+++:
	+++: $$
	+++: \sigma x = \left\{ \begin{array}{ll}
	+++: g(x) & if p(x) = \true\\
	+++: \failed & if p(x) = \false\\ \end{array} \right.
	+++: $$
	partialFunction: (R -> Boolean, R -> S) -> %;
	+++: Returns $\sigma x$, or failed if $x$ is outside the domain of $\sigma$.
	partialApply: (%, R) -> Partial S;
} == add {
	Rep == Record(pred: R->Boolean, func: R->S, pfunc: R->Partial S);
	import from Rep;

	mapping(f:%):(R -> S)			== rep(f).func;
	partialMapping(f:%):(R -> Partial S)	== rep(f).pfunc;
	predicate(f:%):(R -> Boolean)		== rep(f).pred;
	apply(f:%, r:R):S			== mapping(f)(r);
	partialApply(f:%, r:R):Partial S	== partialMapping(f)(r);
	inDomain?(f:%, r:R):Boolean		== predicate(f)(r);

	(u:%) = (v:%):Boolean == {
		import from Pointer;
		(u pretend Pointer) =$Pointer (v pretend Pointer);
	}

	partialFunction(f:R -> Partial S):% == {
		import from Partial S;
		per [(r:R):Boolean +-> ~failed? f r, (r:R):S +-> retract f r,f];
	}

	partialFunction(p:R -> Boolean, g:R -> S):% == {
		per [p, g, (r:R):Partial S +-> [g r]];
	}
}
