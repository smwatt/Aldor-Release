#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro F16 == Flo16$Machine
macro F32 == Flo32$Machine
macro F64 == Flo64$Machine
macro F128 == Flo128$Machine
macro MB == Bool$Machine
import {
 Flo16__Zero: () -> F16; Flo16__One: () -> F16; Flo16__Cmp: (F16,F16) -> SInt$Machine;
 Flo16__Min: (F16,F16) -> F16; Flo16__Max: (F16,F16) -> F16; Flo16__Classify: F16 -> SInt$Machine;
 Flo32__Cmp: (F32,F32) -> SInt$Machine;
 Flo32__Min: (F32,F32) -> F32; Flo32__Max: (F32,F32) -> F32; Flo32__Classify: F32 -> SInt$Machine;
 Flo64__Cmp: (F64,F64) -> SInt$Machine;
 Flo64__Min: (F64,F64) -> F64; Flo64__Max: (F64,F64) -> F64; Flo64__Classify: F64 -> SInt$Machine;
 Flo128__Zero: () -> F128; Flo128__One: () -> F128; Flo128__Cmp: (F128,F128) -> SInt$Machine;
 Flo128__Min: (F128,F128) -> F128; Flo128__Max: (F128,F128) -> F128; Flo128__Classify: F128 -> SInt$Machine;
 SInt0: () -> SInt$Machine; SInt1: () -> SInt$Machine;
 SIntEQ: (SInt$Machine,SInt$Machine) -> MB; BoolNot: MB -> MB;
 SFlo0: () -> SFlo$Machine; SFlo1: () -> SFlo$Machine;
 DFlo0: () -> DFlo$Machine; DFlo1: () -> DFlo$Machine;
 Halt: SInt$Machine -> Exit;
} from Builtin;
check(b:MB):() == if BoolNot(b) pretend Boolean then Halt(SInt1());
check(SIntEQ(Flo16__Cmp(Flo16__Min(Flo16__Zero(),Flo16__One()),Flo16__Zero()),SInt0()));
check(SIntEQ(Flo16__Cmp(Flo16__Max(Flo16__Zero(),Flo16__One()),Flo16__One()),SInt0()));
check(SIntEQ(Flo16__Classify(Flo16__Zero()),SInt0()));
f32zero:F32 == SFlo0() pretend F32;
f32one:F32 == SFlo1() pretend F32;
f64zero:F64 == DFlo0() pretend F64;
f64one:F64 == DFlo1() pretend F64;
check(SIntEQ(Flo32__Cmp(Flo32__Min(f32zero,f32one),f32zero),SInt0()));
check(SIntEQ(Flo32__Cmp(Flo32__Max(f32zero,f32one),f32one),SInt0()));
check(SIntEQ(Flo32__Classify(f32zero),SInt0()));
check(SIntEQ(Flo64__Cmp(Flo64__Min(f64zero,f64one),f64zero),SInt0()));
check(SIntEQ(Flo64__Cmp(Flo64__Max(f64zero,f64one),f64one),SInt0()));
check(SIntEQ(Flo64__Classify(f64zero),SInt0()));
check(SIntEQ(Flo128__Cmp(Flo128__Min(Flo128__Zero(),Flo128__One()),Flo128__Zero()),SInt0()));
check(SIntEQ(Flo128__Cmp(Flo128__Max(Flo128__Zero(),Flo128__One()),Flo128__One()),SInt0()));
check(SIntEQ(Flo128__Classify(Flo128__Zero()),SInt0()));
