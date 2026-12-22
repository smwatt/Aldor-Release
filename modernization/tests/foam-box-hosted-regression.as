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
        Bits32__Zero: () -> B32; Bits32__Ones: () -> B32;
        Int32__MinVal: () -> I32;
        Bits128__Ones: () -> B128; SFlo0: () -> SFlo$Machine;
        BoxBits32: (B32) -> BX; BoxInt32: (I32) -> BX;
        BoxFlo32: (F32) -> BX; BoxBits128: (B128) -> BX;
        BoxRec: (Rec) -> BX; UnboxBits32: (BX) -> B32;
        UnboxInt32: (BX) -> I32; UnboxFlo32: (BX) -> F32;
        UnboxBits128: (BX) -> B128; UnboxRec: (BX) -> Rec;
        IsBoxBits32: (BX) -> BO; IsBoxInt32: (BX) -> BO;
        IsBoxFlo32: (BX) -> BO; IsBoxBits128: (BX) -> BO;
        IsBoxRec: (BX) -> BO; StoForceGC: () -> ();
} from Builtin;

bits32Box: BX := BoxBits32(Bits32__Ones())
int32Box: BX := BoxInt32(Bits32__Ones() pretend I32)
flo32Box: BX := BoxFlo32(Bits32__Ones() pretend F32)
bits128Box: BX := BoxBits128(Bits128__Ones())
returnBox(box: BX): BX == box
mutate(object: RR): RR == { object.x := Bits32__Ones(); object }
globalBox: BX := returnBox(BoxRec([Bits32__Zero()] pretend Rec))
StoForceGC()
recordAlias: RR := UnboxRec(globalBox) pretend RR
recordReturned: RR := mutate(recordAlias)

getBits32(): B32 == UnboxBits32(bits32Box)
getInt32(): I32 == UnboxInt32(int32Box)
getFlo32Bits(): B32 == UnboxFlo32(flo32Box) pretend B32
getBits128(): B128 == UnboxBits128(bits128Box)
getBits32IsBox(): BO == IsBoxBits32(bits32Box)
getInt32IsBox(): BO == IsBoxInt32(int32Box)
getFlo32IsBox(): BO == IsBoxFlo32(flo32Box)
getBits128IsBox(): BO == IsBoxBits128(bits128Box)
getRecIsBox(): BO == IsBoxRec(globalBox)
getBits32IsIntBox(): BO == IsBoxBits32(int32Box)
getRecordBox(): BX == globalBox
getRecordAlias(): RR == recordAlias
getRecordReturned(): RR == recordReturned
getRecordValue(): B32 == recordAlias.x
getReturnedValue(): B32 == recordReturned.x
