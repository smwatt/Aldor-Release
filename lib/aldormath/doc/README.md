# AldorMath

AldorMath supplies conventional mathematical structures and constructors over
AldorStd. It is a peer library, distinct from the historical Algebra library.
The dependency points from Math to Std only. Integer and Natural remain the
existing Std domains; mathematical memberships extend them without another
arithmetic body or nominal wrapper.

The public include is `aldormath.as`, with `libaldormath.al` and the native
`libaldormath.a` archive. It selects existing bootstrap values without importing
the historical AxlLib algebra categories, so the public mathematical names have
one meaning. General I/O remains a Std concern; the include retains existing
bootstrap output facilities rather than defining a new formatting protocol.

```aldor
#include "aldormath"
import from Integer;
Q == QuotientField Integer;
import from Q;
x: Q := fraction(2, 3);
y: Q := fraction(1, 6);
-- x + y has numerator5 and denominator6.
```

Use the distribution build driver, after Std is built:

```sh
cd distro/lib
bash build.sh build aldormath
bash build.sh test aldormath
bash aldormath/docs.sh
```

The normal distribution build/test path also includes Math in dependency order.
The separate docs target uses compiler `-Fmd`/`-Ftex` emission, not a parallel
source parser. Select the verified private ALDORROOT and its toolchain first.

The registered initial constructors are QuotientField(R:IntegralDomain) and
PrimeField(p:Nat)/PrimeField(p:Natural). QuotientField uses gcd/normalization
conditionally and supplies canonical Integer fractions; it does not require
a hidden GcdDomain. Both PrimeField overloads currently reuse existing exact
Integer modular arithmetic. Primality is a caller obligation; check!() is explicit.
Native reducer selection and constructor/normalization cost measurements remain
future qualification.

Below2^64, check! uses the retained seven-witness deterministic set documented
by [Sinclair's record](https://miller-rabin.appspot.com/). Above that range it uses
32 independent uniform bases with rejection sampling from Unix /dev/urandom;
source failure is explicit. The conditional4^-32=2^-64 error bound follows
[HAC Fact4.25](https://cacr.uwaterloo.ca/hac/about/chap4.pdf). This is probable-prime
verification under independent uniform entropy, not a certificate. The test's
89-bit prime is independently established by Lucas-Lehmer.

Use the public include for the exact Module==LeftModule source alias. Raw archive
imports expose canonical LeftModule while a producer-bound category alias
limitation remains separate from this release. Generic mathematical builders use
that canonical identity; no second mathematical structure is introduced.

The normal archive also includes UnivariatePolynomialType(R,E), separate
UnivariatePolynomialBuilderType(R,P) and SparseUnivariatePolynomialBuilderType(R,E,P),
UnivariatePolynomial(R), SparseUnivariatePolynomial(R,E), and
SimpleAlgebraicExtension(F,P,p). Public clients need only the normal include and
Math/Std archives. Polynomials preserve coefficient order, both scalar actions,
leading/trailing semantics and immutable publication. Dense polynomials over
Field coefficients implement Euclidean division/GCD/gcdex using the same private
kernel as the algebraic extension. Generic exponent domains do not acquire a
Euclidean claim. Builders are distinct domains; build! returns an immutable value
and empties the builder, with safe immediate reuse.

SimpleAlgebraicExtension requires Field coefficients and a nonconstant defining
polynomial whose irreducibility is the caller's obligation. It accepts nonmonic
input, supplies a reduced lift and root, and has FiniteField membership when F
is finite. Explicit check! verifies finite irreducibility; other fields diagnose
unsupported verification. The public constraint on P does not hide EuclideanDomain.

The normal test target exercises independent Fraction/dictionary/polynomial/
proper-factor/enumeration oracles, separately compiled generic clients, invalid
inputs and immutable publication/GC. The current ordinary-Type implementation is
qualified in the native Clang/GCC LoBox/NaNBox configurations and the interpreter.
Full hosted Math bootstrap and natural DataType constructors are separate work;
no elapsed or allocation-performance claim is implied. Per-package manifests record the actual source/product qualification and
compatibility scope; RV64 has focused native acceptance.

Complex's conditional abs and Integer-specific mathematical builder extension
views remain **unregistered**; the optional complex test preserves its explicit
failing candidate control. General Pretend(C) is already an AldorStd facility.
The inherited anonymous/compound has limitation remains separate from its fixed
category-parent dependency. No fake Field membership, marker-changing macro or
placeholder constructor is included. Explicit Vector/Matrix range bounds and
storage/builders are next; full conditional module constraints have a separate
ordinary category-argument referral. Type/DataType migration stays coordinated
with REP; this tranche establishes ordinary-Type constructors only.

The Matrix candidate uses the owner-directed Ring coefficient constraint and
explicit ClosedRange bounds. It is deliberately outside the public archives
while dependent curried product/transpose and SquareMatrix alias
qualification remain incomplete. Local candidate validation uses the same Math
runner and propagates failures:

    python3 distro/lib/aldormath/test/check.py --root "$ALDORROOT" --case matrix-source

This opt-in source case is separate from the accepted public normal16278 gate.
The experiment README describes this optional source scope. It is not an
additional public Matrix qualification or API promise.

The source-only general Vector continuation now provides immutable ordinary-Type
values and both ordered matrix/vector actions. Its associated builder initialization
and conventional module proof remain unqualified, so it also stays outside the
public archives. `--case vector-source` checks this value boundary explicitly;
neither opt-in source case changes the public/default Math admission scope.
Private development records retain the affected source-provider dependencies.
