-- Build 36.2 acceptance: D010, direct builtins rather than library mod wrappers.
#include "axllib"
macro SI == SingleInteger;
macro S == SInt$Machine;
macro B == BInt$Machine;
import from SI;
import {
    SIntQuo: (S, S) -> S;
    SIntRem: (S, S) -> S;
    SIntDivide: (S, S) -> (S, S);
    SIntMod: (S, S) -> S;
    SIntToBInt: S -> B;
    BIntToSInt: B -> S;
    BIntQuo: (B, B) -> B;
    BIntRem: (B, B) -> B;
    BIntDivide: (B, B) -> (B, B);
    BIntMod: (B, B) -> B;
} from Builtin;

show(x: S): SI == x pretend SI;
small(x: B): SI == show(BIntToSInt(x));
check(a: SI, b: SI): () == {
    x: S := a pretend S; y: S := b pretend S;
    q := SIntQuo(x,y); r := SIntRem(x,y);
    (dq,dr) := SIntDivide(x,y);
    print << "S " << a << " " << b << " " << show(q) << " " << show(r)
          << " " << show(dq) << " " << show(dr) << " " << show(SIntMod(x,y)) << newline;
    bx: B := SIntToBInt(x); by: B := SIntToBInt(y);
    bq := BIntQuo(bx,by); br := BIntRem(bx,by);
    (bdq,bdr) := BIntDivide(bx,by);
    print << "B " << a << " " << b << " " << small(bq) << " " << small(br)
          << " " << small(bdq) << " " << small(bdr) << " " << small(BIntMod(bx,by)) << newline;
}

-- Four sign combinations, exact division, zero dividend and |a| < |b|.
-- Zero divisors and MIN/-1 deliberately excluded: contracts unresolved.
check(13,5); check(-13,5); check(13,-5); check(-13,-5);
check(10,5); check(-10,5); check(10,-5); check(-10,-5);
check(0,5); check(0,-5);
check(3,5); check(-3,5); check(3,-5); check(-3,-5);
