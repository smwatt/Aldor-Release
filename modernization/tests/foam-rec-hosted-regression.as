#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro B32 == Bits32$Machine
macro I32 == Int32$Machine
macro BX == Box$Machine
macro PA == Pair$Machine
macro BO == Bool$Machine
RScalar == Record(value: B32)
RMixed == Record(code: I32, enabled: BO, amount: B32, child: RScalar)
import from Machine
import {
        Bits32__Zero: () -> B32; Bits32__Ones: () -> B32;
        Bits32__EQ: (B32, B32) -> BO;
        Int32__Zero: () -> I32;
        Int32__EQ: (I32, I32) -> BO;
        BoolTrue: () -> BO; BoolNot: BO -> BO;
        SInt1: () -> SInt$Machine; SIntEQ: (SInt$Machine, SInt$Machine) -> BO;
        BoxBits32: (B32) -> BX; BoxRec: (Rec) -> BX;
        UnboxRec: (BX) -> Rec; IsBoxRec: (BX) -> BO;
        BoxPair: (PA) -> BX; Pair__New: (BX, BX) -> PA;
        IsBoxPair: (BX) -> BO; StoForceGC: () -> ();
        Halt: SInt$Machine -> Exit;
} from Builtin;

check(b: BO): () == if BoolNot(b) pretend Boolean then Halt(SInt1())
eq32(a: B32, b: B32): BO ==
        SIntEQ(Bits32__EQ(a, b) pretend SInt$Machine, SInt1())
eqI32(a: I32, b: I32): BO ==
        SIntEQ(Int32__EQ(a, b) pretend SInt$Machine, SInt1())
returnMixed(r: RMixed): RMixed == r
makeMixed(): RMixed == {
        local child: RScalar;
        child := [Bits32__Zero()];
        [Int32__Zero(), BoolTrue(), Bits32__Ones(), child]
}

scalar: RScalar := [Bits32__Zero()]
boxedScalar: BX := BoxRec(scalar pretend Rec)
scalarAlias: RScalar := UnboxRec(boxedScalar) pretend RScalar
multi: RMixed := returnMixed(makeMixed())
multiAlias: RMixed := multi
pair: PA := Pair__New(boxedScalar, BoxBits32(Bits32__Ones()))
pairBox: BX := BoxPair(pair)

check(IsBoxRec(boxedScalar)); check(IsBoxRec(BoxRec(UnboxRec(boxedScalar))))
check(BoolNot(IsBoxRec(pairBox))); check(IsBoxPair(pairBox))
scalarAlias.value := Bits32__Ones()
check(eq32(scalar.value, Bits32__Ones()))
multiAlias.code := Bits32__Ones() pretend I32
multiAlias.enabled := BoolNot(BoolTrue())
multiAlias.amount := Bits32__Zero()
check(eqI32(multi.code, Bits32__Ones() pretend I32))
check(BoolNot(multi.enabled)); check(eq32(multi.amount, Bits32__Zero()))
check(IsBoxRec(BoxRec(multi.child pretend Rec))); check(BoolNot(IsBoxPair(BoxRec(multi.child pretend Rec))))
StoForceGC()
childAfterGC: RScalar := multiAlias.child pretend RScalar
check(eq32(childAfterGC.value, Bits32__Zero()))
childAfterGC.value := Bits32__Ones()
check(eq32((multi.child pretend RScalar).value, Bits32__Ones()))
