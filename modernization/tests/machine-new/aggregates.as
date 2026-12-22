#include "axllib"
#library New "machine-new.ao"
import from New;
import from MachineNew;
import MachineNewScalarOperations from Builtin;
import MachineNewReferenceOperations from Builtin;
import MachineNewArrOperations from Builtin;
import MachineNewHetOperations from Builtin;
import MachineNewGarOperations from Builtin;
zero ==> NatW__Zero();
one ==> NatW__One();
two ==> NatW__Add(one,one);
eight ==> NatW__Add(NatW__Add(two,two),NatW__Add(two,two));
export {
    b416dArr: NatW -> NatW;
    b416dHet: NatW -> NatW;
    b416dGar: NatW -> NatW;
    b416dGarBox: NatW -> Box;
    b416dUnboxOnly: Box -> Gar;
    b416dGetGar: Gar -> NatW;
    b416dGarCross: (NatW,Bool,Bits4) -> NatW;
    b416dGarMixed: (Bool,Bits4) -> Bits4;
    b416dMixed: (Bool,NatW,Bits4) -> Bits4;
    b416dPair: Int64 -> Int64;
} to Foreign C;
b416dArr(x: NatW): NatW == {
    a := Arr__New(NatW, two);
    Arr__Set(NatW,a,one,x);
    value := Arr__Elt(NatW,a,one);
    Arr__Dispose(a);
    value;
}
b416dHet(x: NatW): NatW == {
    fmt := Het__Fmt(eight,eight);
    a := Het__New(fmt,two);
    Het__Set(NatW,a,fmt,one,x);
    Het__Elt(NatW,a,fmt,one);
}
b416dGar(x: NatW): NatW == {
    a := Gar__New(NatW,NatW,two,x);
    wrap: Gar -> Box := BoxGar;
    unwrap: Box -> Gar := UnboxGar;
    a := unwrap(wrap(a));
    Gar__Set(NatW,NatW,a,one,x);
    NatW__Add(Gar__Header(NatW,NatW,a),Gar__Elt(NatW,NatW,a,one));
}
b416dPair(x: Int64): Int64 == {
    p := Pair__New(BoxInt64(x),BoxInt64(x));
    Pair__SetCdr(p,Pair__Car(p));
    boxed := BoxPair(p);
    if IsBoxPair(boxed) then UnboxInt64(Pair__Cdr(UnboxPair(boxed)))
    else Int64__Zero();
}

b416dMixed(flag: Bool,n: NatW,b: Bits4): Bits4 == {
    fmt := Het__Fmt(eight,eight,one);
    h := Het__New(fmt,NatW__Add(two,one));
    Het__Set(Bool,h,fmt,zero,flag);
    Het__Set(NatW,h,fmt,one,n);
    Het__Set(Bits4,h,fmt,two,b);
    wrapped := BoxHet(h);
    h := UnboxHet(wrapped);
    if Het__Elt(Bool,h,fmt,zero) then Het__Elt(Bits4,h,fmt,two)
    else Bits4__Zero();
}

b416dGarMixed(flag: Bool,b: Bits4): Bits4 == {
    a := Gar__New(Bool,Bits4,two,flag);
    Gar__Set(Bool,Bits4,a,one,b);
    if Gar__Header(Bool,Bits4,a) then Gar__Elt(Bool,Bits4,a,one)
    else Bits4__Zero();
}

b416dGarCross(n: NatW,flag: Bool,b: Bits4): NatW == {
    H ==> Cross(NatW,Bool);
    T ==> Cross(Bits4,NatW);
    a := Gar__New(H,T,two,(n,flag));
    Gar__Set(H,T,a,one,(b,n));
    (hn,hb) := Gar__Header(H,T,a);
    (eb,en) := Gar__Elt(H,T,a,one);
    if hb then NatW__Add(hn,en) else NatW__Zero();
}

b416dGarBox(n: NatW): Box == BoxGar(Gar__New(NatW,NatW,one,n));
b416dUnboxOnly(b: Box): Gar == {
    f: Box -> Gar := UnboxGar;
    f(b);
}
b416dGetGar(a: Gar): NatW == Gar__Header(NatW,NatW,a);
