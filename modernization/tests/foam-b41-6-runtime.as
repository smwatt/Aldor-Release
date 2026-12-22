-- B41.6 — Aldor Runtime and Bootstrap Transition.
#include "foamlib.as"
import from SingleInteger, Boolean, Tuple SingleInteger;
import from PrimitiveArray SingleInteger;

check(b: Boolean): () == { if not b then error "B41.6 runtime check"; }
throughCall(t: Tuple SingleInteger): Tuple SingleInteger == t;

-- Force real calls as well as inlined clients of the installed runtime.
for n in 0..32 repeat {
        a := new(n, 17)$PrimitiveArray(SingleInteger);
        for i in 1..n repeat check(a.i = 17);
        for i in 1..n repeat a.i := i * 3;
        for i in 1..n repeat check(a.i = i * 3);
        b := resize!(a, n, n + 3);
        for i in 1..n repeat check(b.i = i * 3);
        for i in (n + 1)..(n + 3) repeat b.i := i;
        for i in (n + 1)..(n + 3) repeat check(b.i = i);
        dispose! b;
}
t: Tuple SingleInteger := (11, 23, 37);
u := throughCall t;
check(length u = 3);
check(element(u, 1) = 11);
check(element(u, 2) = 23);
check(element(u, 3) = 37);
-- Negative old size has an empty copy interval, without unsigned wraparound.
a := new(1, 99)$PrimitiveArray(SingleInteger);
b := resize!(a, -1, 2);
b.1 := 4; b.2 := 9;
check(b.1 = 4 and b.2 = 9);
dispose! b;
-- Repeated dynamic domain construction exercises runtime cache growth and
-- lookup, rather than only statically specialized calls.
CountDomain(n: SingleInteger): with { value: SingleInteger } == add {
        value: SingleInteger == n;
}
readCount(T: with { value: SingleInteger }): SingleInteger == value$T;
for i in 0..256 repeat {
        check(readCount CountDomain i = i);
        check(readCount CountDomain i = i);
}
import from String, List SingleInteger;
check(#(""@String) = 0);
check(#("abcd"@String) = 4);
l: List SingleInteger := nil;
check(#l = 0);
for i in 1..64 repeat l := cons(i,l);
check(#l = 64);
check(first l = 64);
print << "B41.6 RUNTIME PASS" << newline;
