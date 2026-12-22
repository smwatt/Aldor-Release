#include "algebra"


-- Historical documentation: ResidueClassRing: Marc Moreno Maza, Steve Wilson; June 2004;
-- created.
+++: Implementations of the commutative residue class ring $R/p$. The canonical
+++: pre-image of $x$ is an element $r$ of $R$ whose residue is $x$ and which
+++: equals its canonical associate.
define ResidueClassRing(R: CommutativeRing, p: R): Category == CommutativeRing with {
        modularRep: R -> %;
	++ `modularRep(r)' returns the residue class of `r'
        canonicalPreImage: % -> R;
	++ `canonicalPreImage(x)' returns `r' such that
	++ `modularRep(r)' returns `x' and `unitNormal(r) = (u, r, v)'
	++ where u, v belong to `R'
        if R has EuclideanDomain then {
		symmetricPreImage: % -> R;
		++ see Kaltofen Monagan ISSAC 1999
		if R has SourceOfPrimes then {
			import from R pretend SourceOfPrimes;
			if prime?(p) then {
				Field;
			}
				
		}

        }
	
}
