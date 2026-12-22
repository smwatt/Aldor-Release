#include "axllib"
#library New "machine-new.ao"
import from New;
import from MachineNew;
import MachineNewScalarOperations from Builtin;
export {
    b416dBool: Bool -> Bool;
    b416dBits1: (Bits1,Bits1) -> Bits1;
    b416dBits2: (Bits2,Bits2) -> Bits2;
    b416dBits4: (Bits4,Bits4) -> Bits4;
    b416dChecked: (Int16,Int16) -> Nat32;
    b416dSaturated: (Int16,Int16) -> Int16;
    b416dWide: (Bits128,Bits128) -> Bits128;
    b416dFloatFn: Flo32 -> Flo32;
    b416dFunction: NatW -> NatW;
    b416dCompareFn: (NatW,NatW) -> IntW;
    b416dIntW: (IntW,IntW) -> IntW;
    b416dNatW: (NatW,NatW) -> NatW;
    b416dFlo16: () -> Flo16;
    b416dFlo32: () -> Flo32;
    b416dFlo64: () -> Flo64;
    b416dFlo128: () -> Flo128;
    b416dFloW: () -> FloW;
    b416dStrictQuot: Flo64 -> Flo64;
    b416dFloatZero: Flo64 -> Flo64;
    b416dFloatLT: (Flo64,Flo64) -> Bits1;
    b416dChar: (Char32,Char32) -> Bits1;
} to Foreign C;
b416dBits1(a: Bits1,b: Bits1): Bits1 == Bits1__Xor(a,b);
b416dBits2(a: Bits2,b: Bits2): Bits2 == Bits2__Xor(a,b);
b416dBits4(a: Bits4,b: Bits4): Bits4 == Bits4__Xor(a,b);
b416dChecked(a: Int16,b: Int16): Nat32 == {
    op: (Int16,Int16) -> (Int16,Bits1) := Int16__AddChk;
    (s,v) := op(a,b);
    lo := Convert32__ZeroExtend16(s pretend Bits16) pretend Nat32;
    valid := Convert32__ZeroExtend1(v) pretend Nat32;
    factor := Nat32__Mul2n(Nat32__One(),Nat64__Add(Nat64__Add(Nat64__One(),Nat64__One()),Nat64__Add(Nat64__One(),Nat64__One())));
    factor := Nat32__Mul(factor,factor); factor := Nat32__Mul(factor,factor);
    Nat32__Add(lo,Nat32__Mul(valid,factor));
}
b416dSaturated(a: Int16,b: Int16): Int16 == Int16__AddSat(a,b);
b416dIntW(a: IntW,b: IntW): IntW == IntW__Add(a,b);
b416dNatW(a: NatW,b: NatW): NatW == NatW__Add(a,b);
b416dFlo16(): Flo16 == Flo16__Add(Flo16__One(),Flo16__One());
b416dFlo32(): Flo32 == Flo32__Add(Int32ToFlo32(Int32__One()),Int32ToFlo32(Int32__One()));
b416dFlo64(): Flo64 == Flo64__Add(Int32ToFlo64(Int32__One()),Int32ToFlo64(Int32__One()));
b416dFlo128(): Flo128 == Flo128__Add(Flo128__One(),Flo128__One());
b416dFloW(): FloW == FloW__Add(Int32ToFlo64(Int32__One()) pretend FloW,Int32ToFlo64(Int32__One()) pretend FloW);
b416dChar(a: Char32,b: Char32): Bits1 == Char32__LT(a,b);

b416dStrictQuot(a: Flo64): Flo64 == Flo64__Div(a,a);
b416dFloatZero(a: Flo64): Flo64 == Flo64__Mul(a,Int32ToFlo64(Int32__Zero()));
b416dFloatLT(a: Flo64,b: Flo64): Bits1 == Flo64__LT(a,b);

b416dFunction(a: NatW): NatW == {
    f: (NatW,NatW) -> NatW := NatW__Add;
    f(a,a);
}
b416dCompareFn(a: NatW,b: NatW): IntW == {
    f: (NatW,NatW) -> IntW := NatW__Cmp;
    f(a,b);
}

b416dBool(a: Bool): Bool == BoolAnd(a,BoolTrue());

b416dWide(a: Bits128,b: Bits128): Bits128 == {
    f: (Bits128,Bits128) -> Bits128 := Bits128__Xor;
    f(a,b);
}
b416dFloatFn(a: Flo32): Flo32 == {
    f: Flo32 -> Flo32 := Flo32__Neg;
    f(a);
}
