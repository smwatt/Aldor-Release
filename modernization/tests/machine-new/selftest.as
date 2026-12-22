#include "axllib"
#library MiniCore "mini-core.ao"
import from MiniCore;
#library Mini "mini-bigint.ao"
import from Mini;
import from MachineNew, MiniBigInt, Digit, Index;
import MachineNewScalarOperations from Builtin;
import MachineNewArrOperations from Builtin;
import MachineNewHetOperations from Builtin;
import MachineNewGarOperations from Builtin;
import MachineNewReferenceOperations from Builtin;
z ==> NatW__Zero();
u ==> NatW__One();
bool1(x: Bits1): Boolean == (x pretend Bool) pretend Boolean;
require(x: Bool): () == { assert(x); }
-- A six-digit all-ones magnitude exercises a full carry and borrow chain.
two ==> NatW__Add(u,u);
n := NatW__Add(NatW__Mul(two,two),two);
a := Arr__New(NatW,n); i: NatW := z;
while bool1(NatW__LT(i,n)) repeat {
    Arr__Set(NatW,a,i,NatW__MaxVal()); i := NatW__Add(i,u);
}
x := fromDigits(false$MachineNew,a,fromRaw(n)$Index);
oneBig := fromIntW(IntW__One());
y := x+oneBig;
assert(bool1(NatW__EQ(raw(nDigits y)$Index,NatW__Add(n,u))));
i := z;
while bool1(NatW__LT(i,n)) repeat {
    assert(bool1(NatW__EQ(raw(getDigit(y,fromRaw(i)$Index))$Digit,z)));
    i := NatW__Add(i,u);
}
assert(bool1(NatW__EQ(raw(getDigit(y,fromRaw(n)$Index))$Digit,u)));
minusOne := fromIntW(IntW__Neg(IntW__One()));
back := y+minusOne;
i := z;
while bool1(NatW__LT(i,n)) repeat {
    assert(bool1(NatW__EQ(raw(getDigit(back,fromRaw(i)$Index))$Digit,NatW__MaxVal())));
    i := NatW__Add(i,u);
}
min := fromIntW(IntW__MinVal());
zeroBig := min+fromIntW(IntW__MaxVal())+oneBig;
assert(bool1(NatW__EQ(raw(nDigits zeroBig)$Index,z)));
-- Pair is a managed value, separate from a two-result arithmetic operation.
p := Pair__New(BoxInt32(Int32__Zero()),BoxInt32(Int32__One()));
assert(bool1(Int32__EQ(UnboxInt32(Pair__Cdr(p)),Int32__One())));

fmt := Het__Fmt(NatW__Mul(two,two),NatW__Mul(two,two));
h := Het__New(fmt,two);
Het__Set(Bits32,h,fmt,z,Convert32__ZeroExtend1(Bits1__Ones()));
Het__Set(Bits32,h,fmt,u,Bits32__Zero());
assert(bool1(Bits32__EQ(Het__Elt(Bits32,h,fmt,z),Convert32__ZeroExtend1(Bits1__Ones()))));
assert(bool1(Bits32__EQ(Het__Elt(Bits32,h,fmt,u),Bits32__Zero())));
Pair__SetCar(p,BoxInt32(Int32__One()));
assert(bool1(Int32__EQ(UnboxInt32(Pair__Car(p)),Int32__One())));
Pair__SetCdr(p,BoxInt32(Int32__Zero()));
assert(bool1(Int32__EQ(UnboxInt32(Pair__Cdr(UnboxPair(BoxPair(p)))),Int32__Zero())));
assert(IsBoxPair(BoxPair(p)));
-- First-class fixed-width primitive, consumed without a tail transfer.
wideXor: (Bits128,Bits128) -> Bits128 := Bits128__Xor;
assert(bool1(Bits128__EQ(wideXor(Bits128__Zero(),Bits128__Ones()),Bits128__Ones())));

-- Arrays retain the established opaque aggregate carriers.
ha := Arr__New(Het,two);
Arr__Set(Het,ha,z,h);
assert(bool1(Bits32__EQ(Het__Elt(Bits32,Arr__Elt(Het,ha,z),fmt,z),Convert32__ZeroExtend1(Bits1__Ones()))));
g := Gar__New(NatW,NatW,two,u);
ga := Arr__New(Gar,two);
Arr__Set(Gar,ga,z,g);
assert(bool1(NatW__EQ(Gar__Header(NatW,NatW,Arr__Elt(Gar,ga,z)),u)));
