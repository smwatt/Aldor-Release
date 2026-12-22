#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro B64 == Bits64$Machine
macro I64 == Int64$Machine
macro N64 == Nat64$Machine
macro F64 == Flo64$Machine
macro BX == Box$Machine
macro BO == Bool$Machine
import from Machine
import {
        Bits64__Zero: () -> B64; Bits64__Ones: () -> B64;
        Bits64__EQ: (B64,B64) -> Bits1$Machine; Int64__MinVal: () -> I64;
        Int64__EQ: (I64,I64) -> Bits1$Machine; Flo64__BitcastBits64: (F64) -> B64;
        Bits64__BitcastFlo64: (B64) -> F64;
        BoxBits64: (B64) -> BX; BoxInt64: (I64) -> BX;
        BoxNat64: (N64) -> BX; BoxFlo64: (F64) -> BX;
        UnboxBits64: (BX) -> B64; UnboxInt64: (BX) -> I64;
        UnboxNat64: (BX) -> N64; UnboxFlo64: (BX) -> F64;
        IsBoxBits64: (BX) -> BO; IsBoxInt64: (BX) -> BO;
        IsBoxNat64: (BX) -> BO; IsBoxFlo64: (BX) -> BO;
        StoForceGC: () -> (); Halt: SInt$Machine -> Exit;
        SInt1: () -> SInt$Machine; SInt0: () -> SInt$Machine;
        SIntEQ: (SInt$Machine,SInt$Machine) -> BO;
        SIntEQ: (SInt$Machine,SInt$Machine) -> BO; BoolNot: BO -> BO;
} from Builtin;
check(b: BO): () == if BoolNot(b) pretend Boolean then Halt(SInt1())

bits64Small: BX := BoxBits64(Bits64__Zero())
bits64Large: BX := BoxBits64(Bits64__Ones())
int64MinValue: I64 := Int64__MinVal()
int64Small: BX := BoxInt64(Bits64__Zero() pretend I64)
int64Large: BX := BoxInt64(int64MinValue)
nat64Small: BX := BoxNat64(Bits64__Zero() pretend N64)
nat64Large: BX := BoxNat64(Bits64__Ones() pretend N64)
flo64Ordinary: F64 := Bits64__BitcastFlo64(Bits64__Zero())
flo64Nan: F64 := Bits64__BitcastFlo64(Bits64__Ones())
flo64Box: BX := BoxFlo64(flo64Ordinary)
flo64NanBox: BX := BoxFlo64(flo64Nan)

check(IsBoxBits64(bits64Small)); check(IsBoxBits64(bits64Large))
check(IsBoxInt64(int64Small)); check(IsBoxInt64(int64Large))
check(IsBoxNat64(nat64Small)); check(IsBoxNat64(nat64Large))
check(IsBoxFlo64(flo64Box)); check(IsBoxFlo64(flo64NanBox))
check(BoolNot(IsBoxInt64(bits64Small))); check(BoolNot(IsBoxNat64(bits64Small)))
check(BoolNot(IsBoxFlo64(bits64Small)))
check(SIntEQ(Bits64__EQ(UnboxBits64(bits64Small), Bits64__Zero()) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits64__EQ(UnboxBits64(bits64Large), Bits64__Ones()) pretend SInt$Machine, SInt1()))
check(SIntEQ(Int64__EQ(UnboxInt64(int64Large), int64MinValue) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits64__EQ(UnboxNat64(nat64Large) pretend B64, Bits64__Ones()) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits64__EQ(Flo64__BitcastBits64(UnboxFlo64(flo64Box)), Bits64__Zero()) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits64__EQ(Flo64__BitcastBits64(UnboxFlo64(flo64NanBox)), Bits64__Ones()) pretend SInt$Machine, SInt1()))

returnBox(b: BX): BX == b
transported: BX := returnBox(nat64Large)
StoForceGC()
check(SIntEQ(Bits64__EQ(UnboxNat64(transported) pretend B64, Bits64__Ones()) pretend SInt$Machine, SInt1()))
