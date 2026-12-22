#include "axllib"
#library MiniCore "mini-core.ao"
import from MiniCore;
#library Mini "mini-bigint.ao"
import from Mini;
import from MachineNew, MiniBigInt, Digit, Index;
import MachineNewScalarOperations from Builtin;
import MachineNewArrOperations from Builtin;
import { StoForceGC: () -> (); } from Builtin;
import {
    inputDigit: (NatW,NatW) -> NatW;
    outputDigit: (NatW,NatW) -> ();
    outputSize: (Bool,NatW) -> ();
} from Foreign C;
export {
    b416dMini: (Bool,NatW,Bool,NatW) -> ();
    b416dImmediate: (IntW,IntW) -> ();
    b416dDigits: NatW -> NatW;
    b416dRaw: NatW -> NatW;
} to Foreign C;
z ==> NatW__Zero();
u ==> NatW__One();
lt(a: NatW,b: NatW): Bool == NatW__LT(a,b) pretend Bool;
makeInput(which: NatW,neg: Bool,n: NatW): MiniBigInt == {
    a := Arr__New(NatW,n); i := z;
    while lt(i,n) repeat {
        Arr__Set(NatW,a,i,inputDigit(which,i)); i := NatW__Add(i,u);
    }
    fromDigits(neg,a,fromRaw(n)$Index);
}
report(x: MiniBigInt): () == {
    n := raw(nDigits x)$Index; outputSize(negative? x,n); i := z;
    while lt(i,n) repeat {
        outputDigit(i,raw(getDigit(x,fromRaw(i)$Index))$Digit);
        i := NatW__Add(i,u);
    }
}
b416dMini(sa: Bool,na: NatW,sb: Bool,nb: NatW): () == {
    a := makeInput(z,sa,na); b := makeInput(u,sb,nb);
    StoForceGC();
    report(a+b);
    -- Verify the published operands were not mutated by arithmetic.
    report(a); report(b);
}
b416dImmediate(a: IntW,b: IntW): () == report(fromIntW(a)+fromIntW(b));
-- Wrapper overhead control: no aggregate or MiniBigInt involved.
b416dDigits(n: NatW): NatW == {
    d := fromRaw(z)$Digit; i := fromRaw(z)$Index;
    while lt(raw(i)$Index,n) repeat {
        d := fromRaw(NatW__Add(NatW__Mul(raw(d)$Digit,n),raw(i)$Index))$Digit;
        i := fromRaw(NatW__Add(raw(i)$Index,u))$Index;
    }
    raw(d)$Digit;
}

b416dRaw(n: NatW): NatW == {
    d := z; i := z;
    while lt(i,n) repeat {
        d := NatW__Add(NatW__Mul(d,n),i); i := NatW__Add(i,u);
    }
    d;
}
