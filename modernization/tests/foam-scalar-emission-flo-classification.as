#pile
#include "foamlib.as"
macro F32 == Flo32$Machine
macro F64 == Flo64$Machine
macro B1 == Bits1$Machine
import {
 Flo32__IsFinite: F32 -> B1; Flo32__IsInf: F32 -> B1;
 Flo32__IsNaN: F32 -> B1; Flo32__SignBit: F32 -> B1;
 Flo32__Neg: F32 -> F32; Flo64__Neg: F64 -> F64;
 Flo64__IsFinite: F64 -> B1; Flo64__IsInf: F64 -> B1;
 Flo64__IsNaN: F64 -> B1; Flo64__SignBit: F64 -> B1;
 SFlo0: () -> SFlo$Machine; DFlo0: () -> DFlo$Machine;
} from Builtin;
consume(b:B1):() == ();
f32zero:F32 == SFlo0() pretend F32;
f64zero:F64 == DFlo0() pretend F64;
consume(Flo32__IsFinite(f32zero)); consume(Flo32__IsInf(f32zero));
consume(Flo32__IsNaN(f32zero)); consume(Flo32__SignBit(Flo32__Neg(f32zero)));
consume(Flo64__IsFinite(f64zero)); consume(Flo64__IsInf(f64zero));
consume(Flo64__IsNaN(f64zero)); consume(Flo64__SignBit(Flo64__Neg(f64zero)));
