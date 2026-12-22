---- exact.as: Exact laws, default exports and independently checked fractions.
#include "aldormath"
#library GenericMath "generic.ao"
import from GenericMath;
import from SingleInteger, Integer, Natural;

checks: SingleInteger := 0;
check(ok: Bool): () == {
    free checks;
    if not ok then {
        print << "Failed exact assertion " << (checks + 1) << newline;
        error "AldorMath exact assertion";
    }
    checks := checks + 1;
}

check(Integer has EuclideanDomain);
check(Natural has Semiring);
check(not (Natural has Ring));
check(bezout?((-240)@Integer, 46@Integer)$EuclideanClient(Integer));
(u, n) := normalize((-12)@Integer);
check(u = -1 and n = 12);
(u, n) := normalize(0@Integer);
check(u = 1 and n = 0);
check(exactDivide((-12)@Integer, 3@Integer) = -4);
check(lcm((-6)@Integer, 15@Integer) = 30);

sumZ: Tuple Integer -> Integer := (+);
check(sumZ() = 0);
check(sumZ(7) = 7);
check(sumZ(1, 2, 3, 4) = 10);
check(product()$MonoidClient(Integer) = 1);
check(product(7@Integer)$MonoidClient(Integer) = 7);
check(product(2@Integer, 3@Integer, 4@Integer)$MonoidClient(Integer) = 24);
check((1@Integer + 2@Integer + 3@Integer) = 6);

import from Partial Natural, Partial Integer;
check(not defined?((3@Natural - 4@Natural)@Partial(Natural)));
check(retract((4@Natural - 3@Natural)@Partial(Natural)) = 1@Natural);
check(retract((3@Integer - 4@Integer)@Partial(Integer)) = -1@Integer);

IB == Builder$Integer;
import from IB;
check(IB has BuilderType(Integer));
builder := new(3@Integer);
published := build! builder;
check(published = 3);
check(build! builder = 0);
add!(builder, 123456789012345678901234567890@Integer);
sub!(builder, 2@Integer);
check(build! builder = 123456789012345678901234567888);
check(published = 3);
clear! builder;
check(build! builder = 0);

-- This fixture deliberately exposes no gcd/exact-division capability.
BareInteger: IntegralDomain with {
    integer: Literal -> %;
} == add {
    Rep == Integer;
    import from Rep;
    integer(x: Literal): % == per integer x;
    0: % == per 0;
    1: % == per 1;
    (x: %) = (y: %): Bool == rep x = rep y;
    (x: %) + (y: %): % == per (rep x + rep y);
    -(x: %): % == per (-rep x);
    (x: %) - (y: %): % == per (rep x - rep y);
    (x: %) * (y: %): % == per (rep x * rep y);
}

BareFraction == QuotientField BareInteger;
import from BareInteger, BareFraction;
check(not (BareInteger has GcdDomain));
check(fraction(2@BareInteger, 4@BareInteger) =
      fraction(1@BareInteger, 2@BareInteger));
check(fraction(1@BareInteger, 2@BareInteger) +
      fraction(1@BareInteger, 3@BareInteger) =
      fraction(5@BareInteger, 6@BareInteger));

#library MatrixFixture "matrix-fixture.ao"
import from MatrixFixture;
import from TestMatrix;
a := matrix(1, 1, 0, 1);
b := matrix(1, 0, 1, 1);
c := matrix(2, 0, 0, 3);
check(a * b ~= b * a);
check(product(a, b, c)$MonoidClient(TestMatrix) = matrix(4, 3, 2, 3));
check(product()$MonoidClient(TestMatrix) = 1@TestMatrix);
check(product(a)$MonoidClient(TestMatrix) = a);
-- TestMatrix implements only binary +/*; both Tuple bodies come from the
-- production categories. GenericMath is compiled as a separate AO/native unit.
check(sum()$AbelianMonoidClient(TestMatrix) = 0@TestMatrix);
check(sum(a)$AbelianMonoidClient(TestMatrix) = a);
check(sum(a, b, c)$AbelianMonoidClient(TestMatrix) = matrix(4, 1, 1, 5));
check((a + b + c) = matrix(4, 1, 1, 5));

-- A noncommutative left action and an independent central right action.
MatrixModule: Bimodule(TestMatrix, Integer) with {
    coerce: TestMatrix -> %;
    lift: % -> TestMatrix;
} == add {
    Rep == TestMatrix;
    import from Rep, Integer;
    coerce(x: TestMatrix): % == per x;
    lift(x: %): TestMatrix == rep x;
    0: % == per 0;
    (x: %) = (y: %): Bool == rep x = rep y;
    (x: %) + (y: %): % == per (rep x + rep y);
    -(x: %): % == per (-rep x);
    (x: %) - (y: %): % == per (rep x - rep y);
    (r: TestMatrix) * (x: %): % == per (r * rep x);
    (x: %) * (s: Integer): % == per (rep x * matrix(s, 0, 0, s));
}
MatrixModuleBuilder: ModuleBuilder(TestMatrix, MatrixModule) with {
    new: MatrixModule -> %;
} == add {
    Rep == Record(value: MatrixModule);
    import from Rep, MatrixModule;
    new(x: MatrixModule): % == per [x];
    clear!(b: %): () == { rep(b).value := 0; }
    build!(b: %): MatrixModule == {
        x := rep(b).value;
        clear! b;
        x;
    }
    add!(b: %, x: MatrixModule): () == { rep(b).value := rep(b).value + x; }
    sub!(b: %, x: MatrixModule): () == { rep(b).value := rep(b).value - x; }
    addMultiple!(b: %, r: TestMatrix, x: MatrixModule): () == {
        rep(b).value := rep(b).value + r * x;
    }
}
import from MatrixModule, MatrixModuleBuilder;
moduleValue := coerce(c)$MatrixModule;
check(MatrixModule has Module(TestMatrix));
check(MatrixModule has RightModule(Integer));
check(not (MatrixModule has RightModule(TestMatrix)));
check(lift(a * (b * moduleValue)) = (a * b) * c);
check(lift((a * moduleValue) * 3@Integer) = lift(a * (moduleValue * 3@Integer)));
mb := new(moduleValue)$MatrixModuleBuilder;
mp := combine!(mb, a, moduleValue)$ModuleClient(TestMatrix, MatrixModule, MatrixModuleBuilder);
check(lift mp = c + a * c);
check(build! mb = 0@MatrixModule);
add!(mb, moduleValue);
sub!(mb, moduleValue);
check(build! mb = 0@MatrixModule);
addMultiple!(mb, b, moduleValue);
check(lift build! mb = b * c);
check(lift mp = c + a * c);
clear! mb;
check(build! mb = 0@MatrixModule);

Q == QuotientField Integer;
import from Q;
held: Q := fraction(published, 1@Integer);
add!(builder, 42@Integer);
check(numerator held = 3);
check(Q has Field);
check(fraction(0@Integer, (-12)@Integer) = 0@Q);
check(numerator fraction(0@Integer, (-12)@Integer) = 0);
check(denominator fraction(0@Integer, (-12)@Integer) = 1);
check(numerator fraction(6@Integer, (-8)@Integer) = -3);
check(denominator fraction(6@Integer, (-8)@Integer) = 4);
check(gcd(0@Q, 0@Q) = 0@Q);
check(gcd(fraction(2@Integer, 3@Integer), 0@Q) = 1@Q);
check(bezout?(fraction(2@Integer, 3@Integer), fraction(4@Integer, 5@Integer))$EuclideanClient(Q));

emit(x: Q): () == {
    print << "F " << numerator x << " " << denominator x << newline;
}
#include "fraction-oracles.as"
print << "AldorMath exact PASS=" << checks << " FAIL=0 SKIP=0" << newline;
