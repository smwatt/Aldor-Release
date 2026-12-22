-- An imported curried operation must not turn cached category parents into
-- imports when its dependent result type is hashed during FOAM generation.
#include "algebra"

ParentCacheProbe(R: CommutativeRing, M: MatrixCategory R): with {} == add {
        if R has LinearAlgebraRing then {
                probe(a: M): (M, Vector R) == {
                        import from R;
                        inverse(M)(a);
                }
        }
}
