#pile
-- Canonical scalar Builtin imports use the type-transition carrier aliases.
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro I32 == Int32$Machine
macro I16 == Int16$Machine
macro I64 == Int64$Machine
macro I128 == Int128$Machine
macro N64 == Nat64$Machine
macro N16 == Nat16$Machine
macro N32 == Nat32$Machine
macro N128 == Nat128$Machine
macro F32 == Flo32$Machine
macro F64 == Flo64$Machine
macro C32 == Char32$Machine
macro MB == Bool$Machine
macro B1 == Bits1$Machine
macro B2 == Bits2$Machine
macro B4 == Bits4$Machine
macro B8 == Bits8$Machine
macro B16 == Bits16$Machine
macro B32 == Bits32$Machine
macro B64 == Bits64$Machine
macro B128 == Bits128$Machine
import {
 Int32__MinVal: () -> I32; Int32__MaxVal: () -> I32;
 Int16__Zero: () -> I16; Int16__One: () -> I16;
 Int32__Zero: () -> I32; Int32__One: () -> I32;
 Int64__Zero: () -> I64; Int64__One: () -> I64;
 Int128__Zero: () -> I128; Int128__One: () -> I128;
 Int32__Cmp: (I32,I32) -> SInt$Machine;
 Nat64__MinVal: () -> N64; Nat64__MaxVal: () -> N64;
 Nat16__Zero: () -> N16; Nat16__One: () -> N16;
 Nat32__Zero: () -> N32; Nat32__One: () -> N32;
 Nat64__Zero: () -> N64; Nat64__One: () -> N64;
 Nat128__Zero: () -> N128; Nat128__One: () -> N128;
 Nat64__Cmp: (N64,N64) -> SInt$Machine;
 Flo32__Add: (F32,F32) -> F32; Flo32__Cmp: (F32,F32) -> SInt$Machine;
 Flo64__Add: (F64,F64) -> F64; Flo64__Cmp: (F64,F64) -> SInt$Machine;
 Char32__Valid: C32 -> B1;
 Char32__EQ: (C32,C32) -> B1; Char32__NE: (C32,C32) -> B1;
 Char32__LT: (C32,C32) -> B1; Char32__LE: (C32,C32) -> B1;
 Bits1__Zero: () -> B1; Bits1__Ones: () -> B1;
 Bits2__Zero: () -> B2; Bits2__Ones: () -> B2;
 Bits4__Zero: () -> B4; Bits4__Ones: () -> B4;
 Bits8__Zero: () -> B8; Bits8__Ones: () -> B8;
 Bits16__Zero: () -> B16; Bits16__Ones: () -> B16;
 Bits32__Zero: () -> B32; Bits32__Ones: () -> B32;
 Bits64__Zero: () -> B64; Bits64__Ones: () -> B64;
 Bits128__Zero: () -> B128; Bits128__Ones: () -> B128;
 Bits1__EQ: (B1,B1) -> B1; Bits2__EQ: (B2,B2) -> B1;
 Bits4__EQ: (B4,B4) -> B1; Bits8__EQ: (B8,B8) -> B1;
 Bits16__EQ: (B16,B16) -> B1; Bits32__EQ: (B32,B32) -> B1;
 Bits64__EQ: (B64,B64) -> B1; Bits128__EQ: (B128,B128) -> B1;
 Bits1__Not: B1 -> B1; Bits2__Not: B2 -> B2; Bits4__Not: B4 -> B4; Bits8__Not: B8 -> B8;
 Bits16__Not: B16 -> B16; Bits32__Not: B32 -> B32; Bits64__Not: B64 -> B64; Bits128__Not: B128 -> B128;
 SInt0: () -> SInt$Machine; SInt1: () -> SInt$Machine;
 SIntMinus: (SInt$Machine,SInt$Machine) -> SInt$Machine;
 SIntEQ: (SInt$Machine,SInt$Machine) -> MB;
 BoolNot: MB -> MB; Halt: SInt$Machine -> Exit;
} from Builtin;
check(b: MB): () == if BoolNot(b) pretend Boolean then Halt(SInt1());
intOrder(): SInt$Machine == Int32__Cmp(Int32__MinVal(),Int32__MaxVal());
natOrder(): SInt$Machine == Nat64__Cmp(Nat64__MinVal(),Nat64__MaxVal());
add32(a:F32,b:F32): F32 == Flo32__Add(a,b);
cmp32(a:F32,b:F32): SInt$Machine == Flo32__Cmp(a,b);
add64(a:F64,b:F64): F64 == Flo64__Add(a,b);
cmp64(a:F64,b:F64): SInt$Machine == Flo64__Cmp(a,b);
validChar32(c:C32): B1 == Char32__Valid(c);
eqChar32(a:C32,b:C32): B1 == Char32__EQ(a,b);
neChar32(a:C32,b:C32): B1 == Char32__NE(a,b);
ltChar32(a:C32,b:C32): B1 == Char32__LT(a,b);
leChar32(a:C32,b:C32): B1 == Char32__LE(a,b);
check(SIntEQ(intOrder(), SIntMinus(SInt0(),SInt1())));
check(SIntEQ(natOrder(), SIntMinus(SInt0(),SInt1())));
bits1Zero(): B1 == Bits1__Zero(); bits1Ones(): B1 == Bits1__Ones();
bits2Zero(): B2 == Bits2__Zero(); bits2Ones(): B2 == Bits2__Ones();
bits4Zero(): B4 == Bits4__Zero(); bits4Ones(): B4 == Bits4__Ones();
bits8Zero(): B8 == Bits8__Zero(); bits8Ones(): B8 == Bits8__Ones();
bits16Zero(): B16 == Bits16__Zero(); bits16Ones(): B16 == Bits16__Ones();
bits32Zero(): B32 == Bits32__Zero(); bits32Ones(): B32 == Bits32__Ones();
bits64Zero(): B64 == Bits64__Zero(); bits64Ones(): B64 == Bits64__Ones();
bits128Zero(): B128 == Bits128__Zero(); bits128Ones(): B128 == Bits128__Ones();
int16Zero(): I16 == Int16__Zero(); int16One(): I16 == Int16__One();
int32Zero(): I32 == Int32__Zero(); int32One(): I32 == Int32__One();
int64Zero(): I64 == Int64__Zero(); int64One(): I64 == Int64__One();
int128Zero(): I128 == Int128__Zero(); int128One(): I128 == Int128__One();
nat16Zero(): N16 == Nat16__Zero(); nat16One(): N16 == Nat16__One();
nat32Zero(): N32 == Nat32__Zero(); nat32One(): N32 == Nat32__One();
nat64Zero(): N64 == Nat64__Zero(); nat64One(): N64 == Nat64__One();
nat128Zero(): N128 == Nat128__Zero(); nat128One(): N128 == Nat128__One();
