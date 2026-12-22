#pile
-- Ordinary Aldor Builtin imports for the portable Flo128 carrier and ops.
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro F128 == Flo128$Machine
macro MB == Bool$Machine
import {
 Flo128__Zero: () -> F128; Flo128__One: () -> F128; Flo128__MinSub: () -> F128;
 Flo128__NegZero: () -> F128; Flo128__NegOne: () -> F128;
 Flo128__Neg: F128 -> F128; Flo128__Abs: F128 -> F128;
 Flo128__Add: (F128,F128) -> F128; Flo128__Sub: (F128,F128) -> F128;
 Flo128__Mul: (F128,F128) -> F128; Flo128__Div: (F128,F128) -> F128;
 Flo128__Sqrt: F128 -> F128;
 Flo128__Next: F128 -> F128; Flo128__Prev: F128 -> F128;
 Flo128__Cmp: (F128,F128) -> SInt$Machine;
 SInt0: () -> SInt$Machine; SInt1: () -> SInt$Machine;
 SIntEQ: (SInt$Machine,SInt$Machine) -> MB;
 BoolNot: MB -> MB; Halt: SInt$Machine -> Exit;
} from Builtin;
check(b: MB): () == if BoolNot(b) pretend Boolean then Halt(SInt1());
negF128(x: F128): F128 == Flo128__Neg(x);
absF128(x: F128): F128 == Flo128__Abs(x);
nextF128(x: F128): F128 == Flo128__Next(x);
prevF128(x: F128): F128 == Flo128__Prev(x);
addF128(x: F128,y: F128): F128 == Flo128__Add(x,y);
subF128(x: F128,y: F128): F128 == Flo128__Sub(x,y);
mulF128(x: F128,y: F128): F128 == Flo128__Mul(x,y);
divF128(x: F128,y: F128): F128 == Flo128__Div(x,y);
sqrtF128(x: F128): F128 == Flo128__Sqrt(x);
cmpF128(x: F128,y: F128): SInt$Machine == Flo128__Cmp(x,y);
check(SIntEQ(cmpF128(negF128(Flo128__One()), Flo128__NegOne()), SInt0()));
check(SIntEQ(cmpF128(absF128(Flo128__NegOne()), Flo128__One()), SInt0()));
check(SIntEQ(cmpF128(negF128(Flo128__NegOne()), Flo128__One()), SInt0()));
check(SIntEQ(cmpF128(negF128(Flo128__Zero()), Flo128__NegZero()), SInt0()));
check(SIntEQ(cmpF128(nextF128(Flo128__NegZero()), Flo128__MinSub()), SInt0()));
check(SIntEQ(cmpF128(prevF128(Flo128__Zero()), negF128(Flo128__MinSub())), SInt0()));
check(SIntEQ(cmpF128(addF128(Flo128__One(),Flo128__One()), Flo128__NegOne()), SInt1()));
check(SIntEQ(cmpF128(subF128(Flo128__One(),Flo128__One()), Flo128__NegOne()), SInt1()));
check(SIntEQ(cmpF128(mulF128(Flo128__One(),Flo128__One()), Flo128__One()), SInt0()));
check(SIntEQ(cmpF128(divF128(Flo128__One(),Flo128__One()), Flo128__One()), SInt0()));
check(SIntEQ(cmpF128(sqrtF128(Flo128__One()), Flo128__One()), SInt0()));
