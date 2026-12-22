#include "algebra"

macro {
	NonNegativeInteger == Integer;
}

-- Author: Marc Moreno Maza
-- Date Created: 04/11/99
-- Date Last Update: 24/11/03

-- Historical documentation: CanonicalSimplification: Marc Moreno Maza; 1999; created.
+++: Domains with canonical simplification modulo $p$. When $p$ equals its
+++: canonical associate, $a\mathbin{\rm mod}p$ is a canonical representative of the
+++: residue class of $a$: two representatives are equal exactly when $p$ divides
+++: their difference. Each representative equals its canonical associate.
+++:
+++: For efficiency, modular operations other than the ordinary binary mod require every
+++: operand before the modulus to be already reduced modulo it. Euclidean domains also
+++: provide a symmetric canonical simplifier; for positive $p$, twice its result lies
+++: in $[1-p,p-1]$.
+++:
+++: See Kaltofen and Monagan, “On the Genericity of the Modular Polynomial GCD
+++: Algorithm”, ISSAC 1999.
define CanonicalSimplification: Category == CommutativeRing with {
        mod: (%, %) -> %;
          ++ `a mod p' returns a representative of the residue class of `a'
          ++ by `p'. This operation is required to be a canonical simplifier.
          ++ Thus  for any `a' and `b' in `%' and any `p' in `%' such that
          ++ `p = unitCanonical(p)' holds we have `a mod p = b mod p' iff
          ++ `p' divides `a -b'. Moreover `a mod p = unitCanonical(a mod p)'
          ++ is needed.
        mod_-: (%, %) -> %;
          ++ `mod_-(a,p)' returns `-a mod p'.
          ++ This assumes `a = a mod p'.
        mod_+: (%, %, %) -> %;
          ++ `mod_+(a,b,p)' returns `(a + b) mod p'.
          ++ This assumes `a = a mod p' and `b = b mod p'.
        mod_-: (%, %, %) -> %;
          ++ `mod_-(a,b,p)' returns `(a - b) mod p'.
          ++ This assumes `a = a mod p' and `b = b mod p'.
        mod_*: (%, %, %) -> %;
          ++ `mod_*(a,b,p)' returns `(a * b) mod p'.
          ++ This assumes `a = a mod p' and `b = b mod p'.
        -- mod_^: (%, NonNegativeInteger, %) -> %;
          -- ++ `mod_^(a,n,p)' returns `(a^n) mod p'.
          -- ++ This assumes `a = a mod p'.
        -- mod__prime_^: (%, NonNegativeInteger, %) -> %;
          -- ++ `mod__prime_^(a,n,p)' returns `(a^n) mod p'.
          -- ++ This assumes that `p' is a prime and that `a = a mod p'.
        recipMod: (%, %) -> Partial(%);
          ++ `recipMod(a,b)' returns the inverse of `a' modulo `b'.
          ++ (that is a number `c' such that `(c * a) mod b' is `1')
          ++ if such a number exists, otherwise `failed()' is returned.
          ++ This assumes `a = a mod p'.
        invMod: (%, %) -> %;
          ++ `invMod(a,b)' returns `c' if `recipMod(a,b)' returns
          ++ `[c]' otherwise produces an error.
          ++ This assumes `a = a mod p'.
	if % has EuclideanDomain then {
	    symmetricMod: (%, %) -> %;
	    ++ `symmetricMod(x,o)'  Kaltofen Monagan ISSAC 1999
	}
        default {
		mod_-(a: %, p: %): % == (-a) mod p;
		mod_-(a: %, b: %, p: %): % == (a - b) mod p;
        	mod_+(a: %, b: %, p: %): % == (a + b) mod p;
		mod_*(a: %, b: %, p: %): % == (a * b) mod p;
		-- mod__prime_^(a: %, n: NonNegativeInteger, p: %): % == mod_^(a, n, p);
		invMod(a: %, b: %): % == {
			r?: Partial(%) := recipMod(a,b);
			assert(not failed? r?);
			retract(r?);
		}
        }

}
