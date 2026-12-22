-- B41.7b: small arithmetic interface with an ordinary separately compiled
-- Aldor large implementation. This is an AO code boundary, not provider dispatch.
#include "axllib"
#library MiniCore "mini-core.ao"
import from MiniCore;
import from MachineNew;
import MachineNewScalarOperations from Builtin;
import MachineNewReferenceOperations from Builtin;

MiniBigInt: with {
    fromIntW: IntW -> %;
    fromDoubleWord: (NatW,NatW) -> %;
    +: (%,%) -> %;
    *: (%,%) -> %;
    fromDigits: (Bool,Arr,Index) -> %;
    negative?: % -> Bool;
    nDigits: % -> Index;
    getDigit: (%,Index) -> Digit;
} == add {
    Rep == Box$MachineNew;
    Core ==> MiniBigIntCore;
    z ==> NatW__Zero();
    small?(a: %): Bool == IsBoxIData(rep a);
    value(a: %): IntW == UnboxIData(rep a) pretend IntW;
    fromIntW(x: IntW): % == {
        (b,valid):=TryBoxIData(x pretend Word);
        if valid then per b else per (heapFromIntW(x)$Core pretend Box);
    }
    fromDoubleWord(hi: NatW,lo: NatW): % == {
        extension:=if IntW__IsNeg(lo pretend IntW) pretend Bool then NatW__MaxVal() else z;
        if NatW__EQ(hi,extension) pretend Bool then {
            (b,valid):=TryBoxIData(lo pretend Word);
            if valid then return per b;
        }
        per (heapFromDoubleWord(hi,lo)$Core pretend Box);
    }
    (a: %) + (b: %): % == {
        if small? a and small? b then {
            -- k-bit signed IData, k<=W-1, adds exactly within signed IntW.
            sum:=IntW__Add(value a,value b);
            (boxed,valid):=TryBoxIData(sum pretend Word);
            if valid then return per boxed;
            return per (heapFromIntW(sum)$Core pretend Box);
        }
        per (addNonImmediate(rep(a) pretend Core,rep(b) pretend Core)$Core pretend Box);
    }
    (a: %) * (b: %): % == {
        if small? a and small? b then {
            x:=value a;y:=value b;
            (lo,high):=Chain64__MulLoHI(x pretend Bits64,y pretend Bits64);
            hi:=high pretend NatW;
            if IntW__IsNeg(x) pretend Bool then hi:=NatW__Sub(hi,y pretend NatW);
            if IntW__IsNeg(y) pretend Bool then hi:=NatW__Sub(hi,x pretend NatW);
            return fromDoubleWord(hi,lo pretend NatW);
        }
        per (multiplyNonImmediate(rep(a) pretend Core,rep(b) pretend Core)$Core pretend Box);
    }
    fromDigits(neg: Bool,a: Arr,n: Index): % ==
        per (fromDigits(neg,a,n)$Core pretend Box);
    negative?(a: %): Bool == negative?(rep(a) pretend Core)$Core;
    nDigits(a: %): Index == nDigits(rep(a) pretend Core)$Core;
    getDigit(a: %,i: Index): Digit == getDigit(rep(a) pretend Core,i)$Core;
}
