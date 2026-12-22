#include "algebra"

macro {
	SingleInteger == MachineInteger;
	CRT == ChineseRemaindering(% pretend EuclideanDomain);
}

-- Historical documentation: ModularComputation: Marc Moreno Maza, Steve Wilson; 1999-2004;
-- created.
+++: Domains that support modular algorithm such as the modular gcd algorithm. More
+++: precisely, for every element $p$ of % the operation residueClassRing returns a
+++: domain implementing the residue class ring $R / p$. In addition, if % is an
+++: Eclidean domain, the operation  combine implements the Chinese Remaindering
+++: algorithm.
ModularComputation: Category == CanonicalSimplification with {
        residueClassRing: (p: %) -> ResidueClassRing(%,p);
	if % has EuclideanDomain then {
            combine: (%, %) -> (%, %) -> %;
            ++ `combine(M1,M2)(a,b)' returns `c' such that `c mod M1'
            ++ is `a', `c mod M2' is `b' and `c mod (M1*M2)' is `c'.
            ++ This assumes that `M1' and `M2' are relatively prime.
	    if % has IntegerType then {
	        combine: (%, SingleInteger) -> (%, SingleInteger) -> %;
        	++`combine(M,m)(a,i)' returns the same `combine(M,m::%)(a,i::%)'
	    }
	}
	default {
	    if % has EuclideanDomain then {
		combine(M1: %, M2: %): (%, %) -> % == combine(M1, M2)$CRT;
		if % has IntegerType then {
		    combine(M:%, m:SingleInteger):(%, SingleInteger) -> % == {
			    combine(M, m)$CRT;
		    }
		}
	    }
	}
}
