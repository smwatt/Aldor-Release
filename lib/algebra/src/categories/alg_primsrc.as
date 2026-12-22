#include "algebra"

macro {
	SingleInteger == MachineInteger;
}

-- Date Created: 04/06/99
-- Date Last Update: 05/11/99
-- Keywords: euclidean domain,  modular algorithms.
                                                                                
-- Historical documentation: SourceOfPrimes: Marc Moreno Maza; 1999; created.
+++: Domains with a partial primality test and a finite or infinite source of prime
+++: elements. If nextPrime applied to $x$ returns $[y]$, then $y$ is prime,
+++: sizeLess? holds for $(x,xy)$, and $x,y$ are not associates. The source must be
+++: large enough for the modular algorithm in Kaltofen and Monagan, “On the Genericity
+++: of the Modular Polynomial GCD Algorithm”, ISSAC 1999.
+++:
+++: Primality testing need not decide every case; operations that cannot conclude return
+++: a partial result.
define SourceOfPrimes: Category ==  CommutativeRing with {
        prime?: % -> Partial(Boolean);
          ++ `prime?(x)' returns `[true] if `u' can be checked to
          ++ irreducible, returns `[false]' if `u' can be checked to
          ++ reducible and returns `failed()' otherwise.
	prime?: % -> Boolean;
	++ `prime(x)' returns `b' if `prime?(x)' returns `[b]'
	++ otherwise produces an error
        getPrime: () -> Partial(%);
          ++ `getPrime()' returns a prime.
        nextPrime: % -> Partial(%);
          ++ `nextPrime(x)' returns  `[y]' such that `y' is a prime,
          ++ `sizeLess?(x,x*y)' holds and `associates?(x,y)' is `false',
          ++ if any from `our source of primes', otherwise returns `failed()'.
	if % has EuclideanDomain then {
            getPrimeOfSize: SingleInteger -> Partial(%);
            ++ `getPrimeOfSize(d)' returns either `[x]' such that `x' is
            ++ a prime of euclidean size not smaller that `+(d::Integer)'
            ++ or `failed()' if such an element could not be computed.
	}
	default {
		prime?(x: %): Boolean == {
			b?: Partial(Boolean) := prime?(x);
			assert(not failed? b?);
			retract(b?);
		}
	}

}
