---- lib1-foundations.as: Defaults, nested Partial and persistent Pair controls.
#include "aldorstd"
#library OrderClient "lib1-foundation-generic.ao"
import from OrderClient;
import from SingleInteger, Natural, Generator Bool;

checks: SingleInteger := 0;
check(ok: Bool): () == {
    free checks;
    if not ok then error "LIB1 foundation assertion";
    checks := checks + 1;
}

Tiny: ClosedTotalOrderType with {
    tiny: SingleInteger -> %;
} == add {
    Rep == SingleInteger;
    import from Rep;
    tiny(x: SingleInteger): % == {
        x < 0 or x > 2 => error "Tiny: outside closed order";
        per x;
    }
    min: % == per 0;
    max: % == per 2;
    (x: %) = (y: %): Bool == rep x = rep y;
    (x: %) <= (y: %): Bool == rep x <= rep y;
}

import from Tiny, FoundationOrder Tiny;
check(min@Tiny < max@Tiny);
check(max@Tiny > min@Tiny);
check(min@Tiny >= min@Tiny);
check(min <= tiny 1);
check(min@Tiny ~= max@Tiny);
check(not (tiny 1 < tiny 1));
check(between?(min@Tiny));
check(between?(max@Tiny));

Bounds == ClosedTotalOrder Tiny;
import from Bounds, Partial Tiny;
lo: Bounds := min;
hi: Bounds := max;
inside: Bounds := coerce(min@Tiny);
check(lo < inside);
check(inside < hi);
check(lo ~= inside);
check(not defined? retract lo);
check(not defined? retract hi);
check(defined? retract inside);
check(retract(retract inside) = min@Tiny);
check(inside = coerce(min@Tiny)@Bounds);


P == Partial Integer;
PP == Partial P;
import from Integer, P, PP;
u: PP := undefined;
v: PP := coerce(undefined@P);
w: PP := coerce(coerce(42@Integer)@P);
check(not defined? u);
check(defined? v);
check(not defined?(retract v));
check(defined? w);
check(defined?(retract w));
check(retract(retract w) = 42);

Q == Pair(Integer, PP);
import from Q;
q := pair(123456789012345678901234567890@Integer, v);
check(first q = 123456789012345678901234567890);
check(defined? second q);
check(not defined?(retract second q));
(a, b) := explode q;
check(a = first q);
check(defined? b);

IB == Builder$Integer;
import from IB;
builder := new(123456789012345678901234567890@Integer);
published := publish!(builder)$BuilderClient(Integer, IB);
check(published = 123456789012345678901234567890);
add!(builder, 9@Integer);
sub!(builder, 2@Integer);
check(build! builder = 7);
check(build! builder = 0);
check(published = 123456789012345678901234567890);
clear! builder;
check(build! builder = 0);

L == List Integer;
import from L;
base := cons(123456789012345678901234567890@Integer, empty);
xs := cons(2@Integer, base);
ys := cons(3@Integer, base);
plus: (Integer, Integer) -> Integer := (+);
check(empty?(empty@L));
check(head xs = 2);
check(head ys = 3);
check(head tail xs = 123456789012345678901234567890);
check(head tail ys = 123456789012345678901234567890);
check(empty? tail tail xs);
check(fold(plus, 0@Integer, xs)$CollectionClient(Integer, L) =
      123456789012345678901234567892);
check(fold(plus, 0@Integer, empty@L)$CollectionClient(Integer, L) = 0);

import from Nat, Index, Array Integer, Span Integer, SpanRW Integer;
storage := new(3@Nat)$Array(Integer);
set!(storage, 0@Index, 7@Integer);
set!(storage, 1@Index, 11@Integer);
set!(storage, coerce(2@Nat)$Index, 13@Integer);
rw := span(storage, 1@Index, coerce(3@Nat)$Index)$SpanRW(Integer);
ro: Span Integer := coerce rw;
check(fold(plus, 0@Integer, storage)$CollectionClient(Integer, Array Integer) = 31);
check(fold(plus, 0@Integer, rw)$CollectionClient(Integer, SpanRW Integer) = 24);
check(fold(plus, 0@Integer, ro)$CollectionClient(Integer, Span Integer) = 24);
set!(storage, 1@Index, 17@Integer);
check(fold(plus, 0@Integer, ro)$CollectionClient(Integer, Span Integer) = 30);
set!(rw, 1@Index, 19@Integer);
check(elt(storage, 1@Index) = 19);
check(length ro = 2@Nat);

print << "LIB1 foundations PASS=" << checks << " FAIL=0 SKIP=0" << newline;
