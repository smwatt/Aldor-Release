#pile
-- Existing conversions remain in place; arithmetic sees their bounded results.
#assert AssertConfig
#assert LibraryAxlLib
#include "axllib.as"
macro SI == SInt$Machine
macro BY == XByte$Machine
macro HI == HInt$Machine
macro DF == DFlo$Machine
macro MB == Bool$Machine
import {
 SInt0: () -> SI; SInt1: () -> SI;
 Byte0: () -> BY; Byte1: () -> BY; ByteMax: () -> BY;
 HInt0: () -> HI; HInt1: () -> HI; HIntMin: () -> HI; HIntMax: () -> HI;
 ByteToSInt: BY -> SI; HIntToSInt: HI -> SI; SIntToHInt: SI -> HI; SIntToByte: SI -> BY;
 SIntPlus: (SI,SI) -> SI; SIntMinus: (SI,SI) -> SI; SIntTimes: (SI,SI) -> SI; SIntNegate: SI -> SI;
 SIntEQ: (SI,SI) -> MB; SIntNE: (SI,SI) -> MB; SIntLT: (SI,SI) -> MB; SIntLE: (SI,SI) -> MB;
 SIntQuo: (SI,SI) -> SI; SIntRem: (SI,SI) -> SI; SIntMod: (SI,SI) -> SI;
 SIntDivide: (SI,SI) -> (SI,SI);
 SIntNot: SI -> SI; SIntAnd: (SI,SI) -> SI; SIntOr: (SI,SI) -> SI; SIntXOr: (SI,SI) -> SI;
 BoolNot: MB -> MB; Halt: SI -> Exit;
 DFlo0: () -> DF; DFlo1: () -> DF; DFloPlus: (DF,DF) -> DF; DFloEQ: (DF,DF) -> MB;
} from Builtin;
check(b: MB): () == if BoolNot(b) pretend Boolean then Halt(SInt1());
boundAdd(x: SI,y: SI): SI == SIntPlus(HIntToSInt(SIntToHInt(x)),HIntToSInt(SIntToHInt(y)));
boundSub(x: SI,y: SI): SI == SIntMinus(HIntToSInt(SIntToHInt(x)),HIntToSInt(SIntToHInt(y)));
boundMul(x: SI,y: SI): SI == SIntTimes(HIntToSInt(SIntToHInt(x)),HIntToSInt(SIntToHInt(y)));
boundEQ(x: SI,y: SI): MB == SIntEQ(HIntToSInt(SIntToHInt(x)),HIntToSInt(SIntToHInt(y)));
boundNE(x: SI,y: SI): MB == SIntNE(HIntToSInt(SIntToHInt(x)),HIntToSInt(SIntToHInt(y)));
boundLT(x: SI,y: SI): MB == SIntLT(HIntToSInt(SIntToHInt(x)),HIntToSInt(SIntToHInt(y)));
boundLE(x: SI,y: SI): MB == SIntLE(HIntToSInt(SIntToHInt(x)),HIntToSInt(SIntToHInt(y)));
natAdd(x: SI,y: SI): SI == SIntPlus(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(y)))));
natSub(x: SI): SI == SIntMinus(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),SInt0());
natMul(x: SI,y: SI): SI == SIntTimes(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(y)))));
natEQ(x: SI,y: SI): MB == SIntEQ(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(y)))));
natNE(x: SI,y: SI): MB == SIntNE(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(y)))));
natLT(x: SI,y: SI): MB == SIntLT(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(y)))));
natLE(x: SI,y: SI): MB == SIntLE(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(y)))));
quoOne(x: SI): SI == SIntQuo(HIntToSInt(SIntToHInt(x)),SInt1());
remOne(x: SI): SI == SIntRem(HIntToSInt(SIntToHInt(x)),SInt1());
modOne(x: SI): SI == SIntMod(HIntToSInt(SIntToHInt(x)),SInt1());
quoMinusOne(x: SI): SI == SIntQuo(HIntToSInt(SIntToHInt(x)),SIntNegate(SInt1()));
remMinusOne(x: SI): SI == SIntRem(HIntToSInt(SIntToHInt(x)),SIntNegate(SInt1()));
modMinusOne(x: SI): SI == SIntMod(HIntToSInt(SIntToHInt(x)),SIntNegate(SInt1()));
quoMinusMax(x: SI): SI == SIntQuo(HIntToSInt(SIntToHInt(x)),SIntNegate(ByteToSInt(ByteMax())));
remMinusMax(x: SI): SI == SIntRem(HIntToSInt(SIntToHInt(x)),SIntNegate(ByteToSInt(ByteMax())));
modMinusMax(x: SI): SI == SIntMod(HIntToSInt(SIntToHInt(x)),SIntNegate(ByteToSInt(ByteMax())));
natQuoOne(x: SI): SI == SIntQuo(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),SInt1());
natRemOne(x: SI): SI == SIntRem(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),SInt1());
natModOne(x: SI): SI == SIntMod(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),SInt1());
natQuoMax(x: SI): SI == SIntQuo(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),ByteToSInt(ByteMax()));
natRemMax(x: SI): SI == SIntRem(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),ByteToSInt(ByteMax()));
natModMax(x: SI): SI == SIntMod(ByteToSInt(SIntToByte(HIntToSInt(SIntToHInt(x)))),ByteToSInt(ByteMax()));
bitsNot(x: SI): SI == SIntNot(HIntToSInt(SIntToHInt(x)));
bitsAnd(x: SI,y: SI): SI == SIntAnd(HIntToSInt(SIntToHInt(x)),HIntToSInt(SIntToHInt(y)));
bitsOr(x: SI,y: SI): SI == SIntOr(HIntToSInt(SIntToHInt(x)),HIntToSInt(SIntToHInt(y)));
bitsXor(x: SI,y: SI): SI == SIntXOr(HIntToSInt(SIntToHInt(x)),HIntToSInt(SIntToHInt(y)));
unknownAdd(x: SI,y: SI): SI == SIntPlus(x,y);
unknownByteLT(x: BY,y: BY): MB == SIntLT(ByteToSInt(x),ByteToSInt(y));
legacyTuple(x: SI): (SI,SI) == SIntDivide(x,SInt1());
makeAdder(seed: SI): SI -> SI == {
 value: SI := seed;
 (x: SI): SI +-> { free value; value := SIntPlus(HIntToSInt(SIntToHInt(value)),HIntToSInt(SIntToHInt(x))); value }
}
doubleGlobal: DF == DFloPlus(DFlo0(),DFlo1());
integerGlobal: SI == boundAdd(SInt0(),SInt1());
z: SI := SInt0(); u: SI := SInt1();
lo: SI := HIntToSInt(HIntMin()); hi: SI := HIntToSInt(HIntMax());
bmax: SI := ByteToSInt(ByteMax()); neg: SI := SIntNegate(u);
check(SIntEQ(boundAdd(lo,hi),neg));
check(SIntEQ(boundSub(lo,u),SIntMinus(lo,u)));
check(SIntEQ(boundMul(lo,neg),SIntNegate(lo)));
check(boundEQ(hi,hi)); check(boundNE(lo,hi)); check(boundLT(lo,hi)); check(boundLE(lo,lo));
check(SIntEQ(natAdd(bmax,u),SIntPlus(bmax,u)));
check(SIntEQ(natSub(bmax),bmax));
check(SIntEQ(natMul(bmax,bmax),SIntTimes(bmax,bmax)));
check(natEQ(bmax,bmax)); check(natNE(bmax,z)); check(natLT(z,bmax)); check(natLE(bmax,bmax));
check(SIntEQ(quoOne(lo),lo)); check(SIntEQ(remOne(lo),z)); check(SIntEQ(modOne(lo),z));
check(SIntEQ(natQuoOne(bmax),bmax)); check(SIntEQ(natRemOne(bmax),z)); check(SIntEQ(natModOne(bmax),z));
check(SIntEQ(bitsNot(lo),hi)); check(SIntEQ(bitsAnd(lo,hi),z));
check(SIntEQ(bitsOr(lo,hi),neg)); check(SIntEQ(bitsXor(lo,hi),neg));
check(SIntEQ(unknownAdd(bmax,u),SIntPlus(bmax,u)));
check(unknownByteLT(Byte0(),ByteMax()));
(q,r) := legacyTuple(lo);
check(SIntEQ(q,lo)); check(SIntEQ(r,z));
plus: SI -> SI := makeAdder(u);
check(SIntEQ(plus(u),SIntPlus(u,u)));
check(SIntEQ(plus(u),SIntPlus(SIntPlus(u,u),u)));
check(DFloEQ(doubleGlobal,DFlo1()));
check(SIntEQ(integerGlobal,u));
check(BoolNot(boundEQ(lo,hi))); check(BoolNot(boundNE(hi,hi)));
check(BoolNot(boundLT(hi,lo))); check(BoolNot(boundLE(hi,lo)));
check(BoolNot(natEQ(bmax,z))); check(BoolNot(natNE(bmax,bmax)));
check(BoolNot(natLT(bmax,z))); check(BoolNot(natLE(bmax,z)));
check(SIntEQ(quoMinusOne(lo),SIntNegate(lo)));
check(SIntEQ(quoMinusOne(hi),SIntNegate(hi)));
check(SIntEQ(remMinusOne(lo),z)); check(SIntEQ(modMinusOne(lo),z));
check(SIntEQ(natQuoMax(bmax),u));
check(SIntEQ(natRemMax(SIntMinus(bmax,u)),SIntMinus(bmax,u)));
check(SIntEQ(natModMax(SIntMinus(bmax,u)),SIntMinus(bmax,u)));
-- -32768 / -255 truncates to 128; remainder -128, Euclidean modulus 127.
halfMax: SI := SIntQuo(SIntPlus(bmax,u),SIntPlus(u,u));
check(SIntEQ(quoMinusMax(lo),halfMax));
check(SIntEQ(remMinusMax(lo),SIntNegate(halfMax)));
check(SIntEQ(modMinusMax(lo),SIntMinus(halfMax,u)));
