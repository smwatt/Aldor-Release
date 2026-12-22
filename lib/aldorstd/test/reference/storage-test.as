#include "axllib"
#include "storage.as"
#library AccessKernel "access-kernel.ao"
#library ScalarSupport "scalar-support.ao"
import from AccessKernel, ScalarSupport;
import from SingleInteger, Boolean, String, Character, Nat, Int, Index, Digit;
import from NewArray(Digit), DigitSpan, DigitSpanRW, StorageKernels;
import { StoForceGC: () -> (); } from Builtin;
checks: SingleInteger := 0;
check(ok: Boolean): () == {
    free checks;
    if not ok then error "storage correctness";
    checks := checks + 1;
}
idx(n: SingleInteger): Index == coerce(coerce(n)$Nat)$Index;
dig(n: SingleInteger): Digit == coerce(coerce(n)$Nat)$Digit;
word(n: SingleInteger): Nat == coerce(n)$Nat;
offset(n: SingleInteger): Int == coerce(n)$Int;

-- Index displacement and signed differences, including unsigned high indices.
i := idx 9; j := idx 4;
check(coerce(i)$Index = word 9);
check(next j = idx 5); check(prev j = idx 3);
check(i + offset(-5) = j); check(j - offset(-5) = i);
check(i - j = offset 5); check(j - i = offset(-5));
check(i = i); check(i ~= j); check(j < i); check(j <= i);
check(i > j); check(i >= i); check(not(i < j));
top: Nat := max;
high: Index := coerce(top)$Index;
check(coerce(high)$Index = top);
check(prev high < high); check(high - prev high = 1@Int);
check(prev high + 1@Int = high);
half: Nat := top quo word 2;
halfIndex: Index := coerce(half)$Index;
check(halfIndex - 0@Index = max@Int);
check(0@Index - next halfIndex = min@Int);

-- Ordinary map conversions preserve all native bits and nominal distinctions.
v: Digit := coerce(top)$Digit;
check(coerce(v)$Digit = top);
check(0@Digit = dig 0); check(1@Digit = dig 1);
check(dig 2 ~= dig 3); check(dig 2 < dig 3); check(dig 2 <= dig 2);
check(v > dig 3); check(v >= v); check(not(v < dig 3));
native: Nat := v::Nat;
again: Digit := native::Digit;
check(again = v);
explicitIndex: Index := native::Index;
check(explicitIndex = high);

emptyArray: NewArray(Digit) := new(0@Nat);
check(length emptyArray = 0@Nat);
emptyRO: DigitSpan := span(emptyArray);
emptyRW: DigitSpanRW := span(emptyArray);
check(start emptyRO = 0@Index); check(limit emptyRO = 0@Index);
check(length emptyRW = 0@Nat);
check(length subspan(emptyRO,0@Index,0@Index) = 0@Nat);
check(length subspan(emptyRW,0@Index,0@Index) = 0@Nat);

a: NewArray(Digit) := new(word 12);
b: NewArray(Digit) := new(word 12);
c: NewArray(Digit) := new(word 12);
d: NewArray(Digit) := new(word 12);
for k in 0..11 repeat {
    at := idx k;
    check(set!(a,at,dig k) = dig k);
    set!(b,at,dig(11-k)); set!(c,at,dig 99); set!(d,at,dig 99);
    check(elt(a,at) = dig k);
}
check(length a = word 12);
set!(a,idx 11,v); check(elt(a,idx 11) = v);
set!(a,idx 11,dig 11);
ar: DigitSpan := span(a); aw: DigitSpanRW := span(a);
check(start ar = 0@Index); check(limit ar = idx 12); check(length ar = word 12);
part: DigitSpanRW := span(a,idx 2,idx 10);
readPart: DigitSpan := coerce(part);
check(start readPart = idx 2); check(limit readPart = idx 10);
check(length readPart = word 8);
nested := subspan(subspan(part,idx 3,idx 9),idx 4,idx 7);
check(start nested = idx 4); check(limit nested = idx 7);
check(length nested = word 3);
check(elt(nested,idx 5) = dig 5);
check(length subspan(nested,idx 7,idx 7) = 0@Nat);
check(length (span(a,idx 12,idx 12)@DigitSpan) = 0@Nat);
check(length (span(a,idx 12,idx 12)@DigitSpanRW) = 0@Nat);
check(set!(nested,idx 5,dig 77) = dig 77);
check(elt(a,idx 5) = dig 77); check(elt(ar,idx 5) = dig 77);
check(elt(readPart,idx 5) = dig 77);
set!(a,idx 5,dig 5); check(elt(nested,idx 5) = dig 5);
overlap := span(a,idx 5,idx 9)@DigitSpanRW;
set!(overlap,idx 6,dig 88); check(elt(readPart,idx 6) = dig 88);
set!(part,idx 6,dig 6); check(elt(overlap,idx 6) = dig 6);

-- Aliases are the same parameterized domain, including at call boundaries.
genericRO: Span(Digit) := readPart;
genericRW: SpanRW(Digit) := nested;
check(start genericRO = idx 2); check(limit genericRW = idx 7);

direct!(a,b,c,idx 2,idx 10);
views!(a,b,d,idx 2,idx 10);
for k in 0..11 repeat {
    at := idx k;
    expected := if k < 2 or k >= 10 then dig 99 else dig(max(k,11-k));
    check(elt(c,at) = expected); check(elt(d,at) = expected);
}
asp: DigitSpan := span(a,idx 3,idx 8);
bsp: DigitSpan := span(b,idx 3,idx 8);
csp: DigitSpanRW := span(c,idx 3,idx 8);
spans!(asp,bsp,csp);
for k in 3..7 repeat check(elt(c,idx k) = dig(max(k,11-k)));
same: DigitSpanRW := span(a,idx 3,idx 8);
spans!(coerce(same),bsp,same);
for k in 3..7 repeat check(elt(a,idx k) = dig(max(k,11-k)));
views!(a,b,c,idx 12,idx 12);
check(elt(c,idx 11) = dig 99);

-- Ordinary generic objects (including managed pointers) are stored directly.
import from NewArray(String), Span(String), SpanRW(String);
strings: NewArray(String) := new(word 2);
set!(strings,idx 0,"first"); set!(strings,idx 1,"second");
sr: Span(String) := span(strings); sw: SpanRW(String) := span(strings);
check(elt(sr,idx 0) = "first");
set!(sw,idx 1,"changed"); check(elt(sr,idx 1) = "changed");

-- Library packed scalar operations still have ordinary Word-carried values.
-- This does not promise an array of arbitrary raw packed primitive layouts.
fixedScalarArray(): () == {
    import from Int64, NewArray(Int64), Span(Int64), SpanRW(Int64);
    values: NewArray(Int64) := new(word 2);
    lo: Int64 := min; hi: Int64 := max;
    set!(values,idx 0,lo); set!(values,idx 1,hi);
    view: Span(Int64) := span(values);
    writable: SpanRW(Int64) := span(values);
    x: Int64 := elt(view,idx 0); y: Int64 := elt(view,idx 1);
    check(x = lo); check(y = hi);
    set!(writable,idx 0,hi);
    z: Int64 := elt(view,idx 0); check(z = hi);
}
fixedScalarArray();

-- Only a returned span keeps the array and a freshly allocated String alive.
retained(): Span(String) == {
    localArray: NewArray(String) := new(word 3);
    local text: String := new(48,char "q");
    set!(localArray,idx 1,text);
    span(localArray,idx 1,idx 2);
}
kept := retained();
for cycle in 1..5 repeat {
    for pressure in 1..200 repeat {
        junk: NewArray(String) := new(word 32);
        set!(junk,idx 0,new(128,char "x")@String);
    }
    StoForceGC();
    check(start kept = idx 1); check(limit kept = idx 2);
    text := elt(kept,idx 1);
    check(#text = 48); check(text.1 = char "q"); check(text.48 = char "q");
}
print << "PASS storage: " << checks << "; FAIL 0; SKIP 0" << newline;
