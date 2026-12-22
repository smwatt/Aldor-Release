-- Qualification prototype, not part of libaldorstd.al.
-- The new exact algebra categories share the installed operation categories.
-- Clients explicitly qualify these meanings to avoid legacy AxlLib categories.
#include "aldorstd"

+++ Total numerical or other mathematical order. Not IEEE unordered comparison.
+++ The relation is antisymmetric, transitive and total; equality is exact.
define TotalOrder: Category == Comparison$AldorStd with {};

+++ Exact additive commutative monoid with identity zero.
define AbelianMonoid: Category == Equality$AldorStd with {
    0: %;
    +: (%, %) -> %;
    zero?: % -> Bool;
}

+++ Exact additive commutative group.
define AbelianGroup: Category == AbelianMonoid with {
    -: % -> %;
    -: (%, %) -> %;
}

+++ Exact associative multiplication with identity one.
+++ Multiplication need not commute.
define Monoid: Category == Equality$AldorStd with {
    1: %;
    *: (%, %) -> %;
}

+++ Unital exact ring with both distributive laws.
+++ No commutativity, ordering, storage, text or representation requirement.
define Ring: Category == Join(AbelianGroup, Monoid,
    Arithmetic$AldorStd, ScalarConstants$AldorStd);

+++ Ring with commutative multiplication.
define CommutativeRing: Category == Ring with {};

+++ Nonzero commutative ring without zero divisors.
define IntegralDomain: Category == CommutativeRing with {};

+++ Every nonzero element is multiplicatively invertible.
+++ Inverse and division require a nonzero denominator.
define Field: Category == IntegralDomain with {
    inverse: % -> %;
    /: (%, %) -> %;
}

+++ Meet and join induce a lattice order independently of any TotalOrder.
+++ Inf and sup satisfy the associative, commutative, idempotent and
+++ absorption laws. In exponent-vector domains they are componentwise.
define Lattice: Category == Equality$AldorStd with {
    inf: (%, %) -> %;
    sup: (%, %) -> %;
}

+++ Left action of a unital ring on an additive abelian group.
define LeftModule(R: Ring): Category == AbelianGroup with {
    *: (R, %) -> %;
}

+++ Right action of a unital ring on an additive abelian group.
define RightModule(R: Ring): Category == AbelianGroup with {
    *: (%, R) -> %;
}

define Module(R: Ring): Category == LeftModule(R);

+++ Both actions distribute and associate with their ring operations.
+++ Compatibility requires (r*x)*s = r*(x*s).
define Bimodule(R: Ring, S: Ring): Category ==
    Join(LeftModule(R), RightModule(S));
