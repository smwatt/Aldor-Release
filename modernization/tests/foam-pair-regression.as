#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro B32 == Bits32$Machine
macro I32 == Int32$Machine
macro B128 == Bits128$Machine
macro BX == Box$Machine
macro PA == Pair$Machine
macro BO == Bool$Machine
RR == Record(value: B32)
import from Machine
import {
        Bits32__Zero: () -> B32; Bits32__Ones: () -> B32;
        Bits32__EQ: (B32,B32) -> BO;
        Int32__Zero: () -> I32; Int32__EQ: (I32,I32) -> BO;
        Bits128__Ones: () -> B128; Bits128__EQ: (B128,B128) -> BO;
        BoxBits32: (B32) -> BX; BoxInt32: (I32) -> BX;
        BoxBits128: (B128) -> BX; BoxRec: (Rec) -> BX;
        UnboxBits32: (BX) -> B32; UnboxInt32: (BX) -> I32;
        UnboxBits128: (BX) -> B128; UnboxRec: (BX) -> Rec;
        IsBoxBits32: (BX) -> BO; IsBoxInt32: (BX) -> BO;
        IsBoxBits128: (BX) -> BO; IsBoxRec: (BX) -> BO;
        Pair__New: (BX,BX) -> PA; Pair__Car: (PA) -> BX; Pair__Cdr: (PA) -> BX;
        Pair__SetCar: (PA,BX) -> (); Pair__SetCdr: (PA,BX) -> ();
        BoxPair: (PA) -> BX; UnboxPair: (BX) -> PA; IsBoxPair: (BX) -> BO;
        StoForceGC: () -> (); Halt: SInt$Machine -> Exit;
        SInt1: () -> SInt$Machine; SIntEQ: (SInt$Machine,SInt$Machine) -> BO;
        BoolNot: BO -> BO;
} from Builtin;

check(b: BO): () == if BoolNot(b) pretend Boolean then Halt(SInt1())
eq32(a: B32, b: B32): BO == SIntEQ(Bits32__EQ(a, b) pretend SInt$Machine, SInt1())
eq128(a: B128, b: B128): BO == SIntEQ(Bits128__EQ(a, b) pretend SInt$Machine, SInt1())
bitsZero: BX := BoxBits32(Bits32__Zero())
intZero: BX := BoxInt32(Int32__Zero())
pair: PA := Pair__New(bitsZero, intZero)
throughCall(p: PA): PA == p
returned: PA := throughCall(pair)
alias: PA := UnboxPair(BoxPair(returned))
check(IsBoxPair(BoxPair(alias))); check(BoolNot(IsBoxPair(bitsZero)))
check(IsBoxBits32(Pair__Car(pair))); check(IsBoxInt32(Pair__Cdr(alias)))
check(eq32(UnboxBits32(Pair__Car(alias)), Bits32__Zero()))
check(SIntEQ(Int32__EQ(UnboxInt32(Pair__Cdr(pair)), Int32__Zero()) pretend SInt$Machine, SInt1()))
Pair__SetCar(alias, BoxInt32(Int32__Zero()))
check(IsBoxInt32(Pair__Car(pair)))
Pair__SetCdr(pair, BoxBits32(Bits32__Ones()))
check(IsBoxBits32(Pair__Cdr(alias)))
check(eq32(UnboxBits32(Pair__Cdr(returned)), Bits32__Ones()))
Pair__SetCar(pair, BoxBits128(Bits128__Ones()))
check(IsBoxBits128(Pair__Car(alias)))
check(eq128(UnboxBits128(Pair__Car(pair)), Bits128__Ones()))

makeManagedPair(): PA == {
	local left: RR;
	local right: RR;
	left := [Bits32__Zero()];
	right := [Bits32__Ones()];
        Pair__New(BoxRec(left pretend Rec), BoxRec(right pretend Rec))
}
globalManagedPair: PA := throughCall(makeManagedPair())
managedAlias: PA := globalManagedPair
check(IsBoxPair(BoxPair(globalManagedPair)))
check(IsBoxRec(Pair__Car(managedAlias))); check(IsBoxRec(Pair__Cdr(globalManagedPair)))
StoForceGC()
leftAfterGC: RR := UnboxRec(Pair__Car(globalManagedPair)) pretend RR
rightAfterGC: RR := UnboxRec(Pair__Cdr(managedAlias)) pretend RR
check(eq32(leftAfterGC.value, Bits32__Zero()))
check(eq32(rightAfterGC.value, Bits32__Ones()))
leftAfterGC.value := Bits32__Ones()
check(eq32((UnboxRec(Pair__Car(managedAlias)) pretend RR).value, Bits32__Ones()))
