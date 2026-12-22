#pile
-- Ordinary Aldor Builtin imports for the Bits16-carried binary16 type.
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro F16 == Flo16$Machine
macro B1 == Bits1$Machine
macro MB == Bool$Machine
import {
 Flo16__Add: (F16,F16) -> F16; Flo16__Sub: (F16,F16) -> F16;
 Flo16__Mul: (F16,F16) -> F16; Flo16__Div: (F16,F16) -> F16;
 Flo16__Neg: F16 -> F16; Flo16__Abs: F16 -> F16; Flo16__Sqrt: F16 -> F16;
 Flo16__Cmp: (F16,F16) -> SInt$Machine;
 Flo16__EQ: (F16,F16) -> B1; Flo16__NE: (F16,F16) -> B1;
 Flo16__LT: (F16,F16) -> B1; Flo16__LE: (F16,F16) -> B1;
 Flo16__GT: (F16,F16) -> B1; Flo16__GE: (F16,F16) -> B1;
 Flo16__Next: F16 -> F16; Flo16__Prev: F16 -> F16;
 Flo16__IsZero: F16 -> B1; Flo16__IsNeg: F16 -> B1; Flo16__IsPos: F16 -> B1;
 Flo16__IsFinite: F16 -> B1; Flo16__IsInf: F16 -> B1; Flo16__IsNaN: F16 -> B1;
 Flo16__SignBit: F16 -> B1;
 Flo16ToFlo32: F16 -> Flo32$Machine;
 Flo16__Zero: () -> F16; Flo16__One: () -> F16; Flo16__NegZero: () -> F16; Flo16__NegOne: () -> F16;
 Flo16__MinVal: () -> F16; Flo16__MaxVal: () -> F16; Flo16__Eps: () -> F16; Flo16__MinNorm: () -> F16;
 Flo32__Cmp: (Flo32$Machine,Flo32$Machine) -> SInt$Machine;
 SInt0: () -> SInt$Machine; SInt1: () -> SInt$Machine;
 SIntEQ: (SInt$Machine,SInt$Machine) -> MB;
 BoolNot: MB -> MB;
 Halt: SInt$Machine -> Exit;
} from Builtin;
addF16(a:F16,b:F16):F16 == Flo16__Add(a,b);
subF16(a:F16,b:F16):F16 == Flo16__Sub(a,b);
mulF16(a:F16,b:F16):F16 == Flo16__Mul(a,b);
divF16(a:F16,b:F16):F16 == Flo16__Div(a,b);
negF16(a:F16):F16 == Flo16__Neg(a);
absF16(a:F16):F16 == Flo16__Abs(a);
sqrtF16(a:F16):F16 == Flo16__Sqrt(a);
cmpF16(a:F16,b:F16):SInt$Machine == Flo16__Cmp(a,b);
eqF16(a:F16,b:F16):B1 == Flo16__EQ(a,b);
neF16(a:F16,b:F16):B1 == Flo16__NE(a,b);
ltF16(a:F16,b:F16):B1 == Flo16__LT(a,b);
leF16(a:F16,b:F16):B1 == Flo16__LE(a,b);
gtF16(a:F16,b:F16):B1 == Flo16__GT(a,b);
geF16(a:F16,b:F16):B1 == Flo16__GE(a,b);
nextF16(a:F16):F16 == Flo16__Next(a);
prevF16(a:F16):F16 == Flo16__Prev(a);
isZeroF16(a:F16):B1 == Flo16__IsZero(a);
isNegF16(a:F16):B1 == Flo16__IsNeg(a);
isPosF16(a:F16):B1 == Flo16__IsPos(a);
isFiniteF16(a:F16):B1 == Flo16__IsFinite(a);
isInfF16(a:F16):B1 == Flo16__IsInf(a);
isNaNF16(a:F16):B1 == Flo16__IsNaN(a);
signBitF16(a:F16):B1 == Flo16__SignBit(a);
toFlo32F16(a:F16):Flo32$Machine == Flo16ToFlo32(a);
zeroF16():F16 == Flo16__Zero();
oneF16():F16 == Flo16__One();
negZeroF16():F16 == Flo16__NegZero();
negOneF16():F16 == Flo16__NegOne();
minValF16():F16 == Flo16__MinVal();
maxValF16():F16 == Flo16__MaxVal();
epsF16():F16 == Flo16__Eps();
minNormF16():F16 == Flo16__MinNorm();
check(b:MB):() == if BoolNot(b) pretend Boolean then Halt(SInt1());
check(SIntEQ(cmpF16(negF16(oneF16()),negOneF16()),SInt0()));
check(SIntEQ(cmpF16(absF16(negOneF16()),oneF16()),SInt0()));
check(SIntEQ(cmpF16(addF16(oneF16(),negOneF16()),zeroF16()),SInt0()));
check(SIntEQ(cmpF16(subF16(oneF16(),oneF16()),zeroF16()),SInt0()));
check(SIntEQ(cmpF16(mulF16(negOneF16(),oneF16()),negOneF16()),SInt0()));
check(SIntEQ(cmpF16(divF16(negOneF16(),oneF16()),negOneF16()),SInt0()));
check(SIntEQ(cmpF16(sqrtF16(oneF16()),oneF16()),SInt0()));
check(SIntEQ(cmpF16(nextF16(zeroF16()),zeroF16()),SInt1()));
check(SIntEQ(cmpF16(zeroF16(),prevF16(zeroF16())),SInt1()));
check(SIntEQ(Flo32__Cmp(toFlo32F16(oneF16()),toFlo32F16(oneF16())),SInt0()));
check(SIntEQ(eqF16(oneF16(),oneF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(neF16(oneF16(),negOneF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(ltF16(negOneF16(),zeroF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(leF16(oneF16(),oneF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(gtF16(oneF16(),zeroF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(geF16(oneF16(),oneF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(isZeroF16(zeroF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(isZeroF16(negZeroF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(isNegF16(negOneF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(isPosF16(oneF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(isFiniteF16(minValF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(isFiniteF16(maxValF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(isInfF16(divF16(oneF16(),zeroF16())) pretend SInt$Machine,SInt1()));
check(SIntEQ(isNaNF16(divF16(zeroF16(),zeroF16())) pretend SInt$Machine,SInt1()));
check(SIntEQ(signBitF16(negZeroF16()) pretend SInt$Machine,SInt1()));
check(SIntEQ(isFiniteF16(divF16(oneF16(),zeroF16())) pretend SInt$Machine,SInt0()));
check(SIntEQ(cmpF16(negOneF16(),minValF16()),SInt1()));
check(SIntEQ(cmpF16(maxValF16(),oneF16()),SInt1()));
check(SIntEQ(cmpF16(epsF16(),zeroF16()),SInt1()));
check(SIntEQ(cmpF16(minNormF16(),zeroF16()),SInt1()));
check(SIntEQ(cmpF16(negZeroF16(),zeroF16()),SInt0()));
