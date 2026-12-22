#pile
#include "foamlib.as"
macro F32 == Flo32$Machine
macro F64 == Flo64$Machine
macro MB == Bool$Machine
import {
 Flo32__MinVal: () -> F32; Flo32__Neg: F32 -> F32;
 Flo32__Cmp: (F32,F32) -> SInt$Machine; SFloMax: () -> SFlo$Machine;
 Flo64__MinVal: () -> F64; Flo64__Neg: F64 -> F64;
 Flo64__Cmp: (F64,F64) -> SInt$Machine; DFloMax: () -> DFlo$Machine;
 SInt0: () -> SInt$Machine; SInt1: () -> SInt$Machine;
 SIntEQ: (SInt$Machine,SInt$Machine) -> MB; BoolNot: MB -> MB;
 Halt: SInt$Machine -> Exit;
} from Builtin;
check(b:MB):() == if BoolNot(b) pretend Boolean then Halt(SInt1());
check(SIntEQ(Flo32__Cmp(Flo32__MinVal(),Flo32__Neg(SFloMax() pretend F32)),SInt0()));
check(SIntEQ(Flo64__Cmp(Flo64__MinVal(),Flo64__Neg(DFloMax() pretend F64)),SInt0()));
