#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro B64 == Bits64$Machine
macro B128 == Bits128$Machine
macro I64 == Int64$Machine
macro N64 == Nat64$Machine
macro B32 == Bits32$Machine
macro BX == Box$Machine
macro MB == Bool$Machine
import from Machine
import {
        Bits64__Zero: () -> B64; Bits64__Ones: () -> B64;
        Bits64__EQ: (B64,B64) -> Bits1$Machine;
        Bits32__Ones: () -> B32;
        Bits128__Zero: () -> B128; Bits128__EQ: (B128,B128) -> Bits1$Machine;
        Convert128__ZeroExtend32: (B32) -> B128;
        Convert128__ZeroExtend64: (B64) -> B128;
        Int64__MinVal: () -> I64;
        Int64__Neg: (I64) -> I64;
        Box32Bits64: (B64) -> BX; Box32Int64: (I64) -> BX;
        Box32Nat64: (N64) -> BX; Box32Flo64: (Flo64$Machine) -> BX;
        Box32Bits128: (B128) -> BX; Box64Bits128: (B128) -> BX;
        BoxBits128: (B128) -> BX;
        IsBoxInt64: (BX) -> MB;
        UnboxBits64: (BX) -> B64; UnboxInt64: (BX) -> I64;
        UnboxNat64: (BX) -> N64; UnboxBits128: (BX) -> B128;
        IsBoxBits128: (BX) -> MB;
        StoForceGC: () -> (); Halt: SInt$Machine -> Exit;
        SInt1: () -> SInt$Machine; SIntEQ: (SInt$Machine,SInt$Machine) -> MB;
        BoolNot: MB -> MB;
} from Builtin;
check(b: MB): () == if BoolNot(b) pretend Boolean then Halt(SInt1())

k32Bits: BX := Box32Bits64(Bits64__Zero())
k32BitsOne: BX := Box32Bits64(SInt1() pretend B64)
k32Int: BX := Box32Int64(Bits64__Zero() pretend I64)
k32IntOne: BX := Box32Int64(SInt1() pretend I64)
k32IntNegative: BX := Box32Int64(Int64__Neg(SInt1() pretend I64))
k32IntNegativeAgain: BX := Box32Int64(UnboxInt64(k32IntNegative))
k32Nat: BX := Box32Nat64(Bits64__Zero() pretend N64)
k32NatOne: BX := Box32Nat64(SInt1() pretend N64)
k32Bits128Value: B128 := Convert128__ZeroExtend32(Bits32__Ones())
k32Bits128: BX := Box32Bits128(k32Bits128Value)
k64Bits128Value: B128 := Convert128__ZeroExtend64(Bits64__Ones())
k64Bits128: BX := Box64Bits128(k64Bits128Value)
k128Legacy: BX := BoxBits128(Bits128__Zero())

check(IsBoxBits128(k32Bits128)); check(IsBoxBits128(k64Bits128))
check(SIntEQ(Bits128__EQ(UnboxBits128(k32Bits128), k32Bits128Value) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits128__EQ(UnboxBits128(k64Bits128), k64Bits128Value) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits128__EQ(UnboxBits128(k128Legacy), Bits128__Zero()) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits64__EQ(UnboxBits64(k32Bits), Bits64__Zero()) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits64__EQ(UnboxBits64(k32BitsOne), SInt1() pretend B64) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits64__EQ(UnboxInt64(k32Int) pretend B64, Bits64__Zero()) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits64__EQ(UnboxInt64(k32IntOne) pretend B64, SInt1() pretend B64) pretend SInt$Machine, SInt1()))
check(IsBoxInt64(k32IntNegative)); check(IsBoxInt64(k32IntNegativeAgain))
check(SIntEQ(Bits64__EQ(UnboxNat64(k32Nat) pretend B64, Bits64__Zero()) pretend SInt$Machine, SInt1()))
check(SIntEQ(Bits64__EQ(UnboxNat64(k32NatOne) pretend B64, SInt1() pretend B64) pretend SInt$Machine, SInt1()))
StoForceGC()
