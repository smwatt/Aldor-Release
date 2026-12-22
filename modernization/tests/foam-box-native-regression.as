#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro B32 == Bits32$Machine
macro B128 == Bits128$Machine
macro I32 == Int32$Machine
macro F32 == Flo32$Machine
macro BX == Box$Machine
macro BO == Bool$Machine
RR == Record(x: B32)
import from Machine
import {
        Bits32__EQ: (B32,B32) -> BO; Bits32__Zero: () -> B32;
        Bits32__Ones: () -> B32;
        Bits128__EQ: (B128,B128) -> BO; Bits128__Ones: () -> B128;
        Int32__Zero: () -> I32; Int32__MinVal: () -> I32;
        Int32__EQ: (I32,I32) -> BO;
        Flo32__Cmp: (F32,F32) -> SInt$Machine; SFlo0: () -> SFlo$Machine;
        BoxBits32: (B32) -> BX; BoxInt32: (I32) -> BX;
        BoxFlo32: (F32) -> BX; BoxBits128: (B128) -> BX;
        BoxRec: (Rec) -> BX; UnboxBits32: (BX) -> B32;
        UnboxInt32: (BX) -> I32; UnboxFlo32: (BX) -> F32;
        UnboxBits128: (BX) -> B128; UnboxRec: (BX) -> Rec;
        IsBoxBits32: (BX) -> BO; IsBoxInt32: (BX) -> BO;
        IsBoxFlo32: (BX) -> BO; IsBoxBits128: (BX) -> BO;
        IsBoxRec: (BX) -> BO; StoForceGC: () -> ();
        Halt: SInt$Machine -> Exit; SInt1: () -> SInt$Machine;
        SInt0: () -> SInt$Machine;
        SIntEQ: (SInt$Machine,SInt$Machine) -> BO; BoolNot: BO -> BO;
} from Builtin;

check(b: BO): () == if BoolNot(b) pretend Boolean then Halt(SInt1())

bits32Box: BX := BoxBits32(Bits32__Zero())
check(IsBoxBits32(bits32Box))
check(Bits32__EQ(UnboxBits32(bits32Box), Bits32__Zero()))
bits32OnesBox: BX := BoxBits32(Bits32__Ones())
check(Bits32__EQ(UnboxBits32(bits32OnesBox), Bits32__Ones()))

int32Box: BX := BoxInt32(Int32__Zero())
check(IsBoxInt32(int32Box))
check(BoolNot(IsBoxBits32(int32Box)))
check(Int32__EQ(UnboxInt32(int32Box), Int32__Zero()))
int32Min: I32 := Int32__MinVal()
int32MinBox: BX := BoxInt32(int32Min)
check(IsBoxInt32(int32MinBox))
check(Int32__EQ(UnboxInt32(int32MinBox), int32Min))

flo32: F32 := SFlo0() pretend F32
flo32Box: BX := BoxFlo32(flo32)
check(IsBoxFlo32(flo32Box))
check(Bits32__EQ(UnboxFlo32(flo32Box) pretend B32, flo32 pretend B32))
nan32: F32 := Bits32__Ones() pretend F32
nan32Box: BX := BoxFlo32(nan32)
check(IsBoxFlo32(nan32Box))
check(Bits32__EQ(UnboxFlo32(nan32Box) pretend B32, Bits32__Ones()))

bits128Box: BX := BoxBits128(Bits128__Ones())
check(IsBoxBits128(bits128Box))
check(Bits128__EQ(UnboxBits128(bits128Box), Bits128__Ones()))

makeRecordBox(object: RR): BX == BoxRec(object pretend Rec)
returnBox(b: BX): BX == b
mutate(object: RR): RR == { object.x := Bits32__Ones(); object }
globalBox: BX := returnBox(makeRecordBox([Bits32__Zero()]))
check(IsBoxRec(globalBox))
StoForceGC()
recordAlias: RR := UnboxRec(globalBox) pretend RR
recordReturned: RR := mutate(recordAlias)
check(Bits32__EQ(recordAlias.x, Bits32__Ones()))
check(Bits32__EQ(recordReturned.x, Bits32__Ones()))
