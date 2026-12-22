---- vretain.as: Nested immutable vectors retain newly allocated coefficients.
#include "aldormath"
#library VectorValues "vector-values.ao"
import from VectorValues, Int, Integer, ClosedRange, SingleInteger;
import { as1Collect: () -> (); } from Foreign C;

r: ClosedRange == (-1@Int)..(1@Int);
Q == QuotientField Integer;
V == Vector(r, Q);
W == Vector(r, V);
import from Q, V, W;

make(): W == {
    large: Integer := 1234567890123456789012345678901234567890;
    vector((i: Int): V +-> vector((j: Int): Q +-> {
        as1Collect();
        fraction(large + 3*coerce(i)$Integer + coerce(j)$Integer, 17@Integer)$Q;
    })$V)$W;
}
v: W := make();
checks: SingleInteger := 0;
verify(ok: Bool): () == {
    free checks;
    if not ok then error "Vector retained coefficient changed";
    checks := checks + 1;
}
for k: SingleInteger in (1@SingleInteger)..(5@SingleInteger) repeat {
    as1Collect();
    for i in r repeat for j in r repeat {
        expected: Q := fraction(1234567890123456789012345678901234567890@Integer
            + 3*coerce(i)$Integer + coerce(j)$Integer, 17@Integer)$Q;
        verify(elt(elt(v,i)$W,j)$V = expected);
    }
}

VB == Builder$V;
WB == Builder$W;
import from VB, WB;
ib: VB := fromValue(elt(v,-1)$W)$VB;
b: WB := fromValue(v)$WB;
alias: WB := b;
previous: W := v;
original: Q := elt(elt(v,-1)$W,0)$V;
previousEntry: Q := original;
for k: SingleInteger in (1@SingleInteger)..(5@SingleInteger) repeat {
    c: Q := fraction(1234567890123456789012345678901234567890@Integer
        + coerce(coerce(k)$Int)$Integer,19@Integer)$Q;
    if k > 1 then { set!(ib,0,c)$VB; clear! ib; }
    for j in r repeat {
        set!(ib,j,(if j = 0 then c else elt(elt(v,-1)$W,j)$V))$VB;
        as1Collect();
    }
    row: V := build! ib;
    if k > 1 then { set!(b,-1,row)$WB; clear! alias; }
    for i in r repeat {
        set!(b,i,(if i = -1 then row else elt(v,i)$W))$WB;
        as1Collect();
    }
    current: W := build! alias;
    as1Collect();
    verify(elt(elt(v,-1)$W,0)$V = original);
    verify(elt(elt(previous,-1)$W,0)$V = previousEntry);
    verify(elt(elt(current,-1)$W,0)$V = c);
    verify(elt(row,0)$V = c);
    previous := current;
    previousEntry := c;
}
print << "Vector managed PASS=" << checks << " FAIL=0 SKIP=0" << newline;
