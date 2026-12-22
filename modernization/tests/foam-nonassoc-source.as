#pile
#assert AssertConfig
#assert LibraryAxlLib
#include "axllib.as"
macro SI == SInt$Machine
macro DF == DFlo$Machine
macro MB == Bool$Machine
import {
 SInt0: () -> SI; SInt1: () -> SI;
 SIntPlus: (SI,SI) -> SI; SIntEQ: (SI,SI) -> MB;
 SIntDivide: (SI,SI) -> (SI,SI);
 DFlo0: () -> DF; DFlo1: () -> DF;
 DFloPlus: (DF,DF) -> DF; DFloTimes: (DF,DF) -> DF;
 DFloNegate: DF -> DF; DFloEQ: (DF,DF) -> MB;
 BoolFalse: () -> MB; BoolTrue: () -> MB; BoolNot: MB -> MB;
 Halt: SI -> Exit;
} from Builtin;
check(b: MB): () == if BoolNot(b) pretend Boolean then Halt(SInt1());
-- An ordinary source function exposes arithmetic when inlined.
+(x: DF,y: DF): DF == DFloPlus(x,y);
implicit(a: DF,b: DF,c: DF): DF == a+b+c;
leftGrouped(a: DF,b: DF,c: DF): DF == (a+b)+c;
rightGrouped(a: DF,b: DF,c: DF): DF == a+(b+c);
nestedGrouped(a: DF,b: DF,c: DF): DF == (((a+b)))+c;
parenCall(a: DF,b: DF,c: DF): DF == (DFloPlus(a,b))+c;
parenReference(x: DF): DF == (x);
integerGrouped(x: SI): SI == (SIntPlus(x,SInt1()));
integerReference(x: SI): SI == (((x)));
foldInside(): SI == (SIntPlus(SInt1(),SInt1()));
booleanGrouped(x: MB): MB == (BoolNot(x));
divPair(x: SI): (SI,SI) == (SIntDivide(x,SInt1()));
makeAdder(seed: DF): DF -> DF == {
 value: DF := seed;
 (x: DF): DF +-> { free value; value := (value+x); (value) }
}
-- 2^54: right addition of one rounds back to -2^54, while left sum is zero.
two: DF == DFloPlus(DFlo1(),DFlo1());
eight: DF == DFloTimes(DFloTimes(two,two),two);
p6: DF == DFloTimes(eight,eight);
p12: DF == DFloTimes(p6,p6);
p24: DF == DFloTimes(p12,p12);
p48: DF == DFloTimes(p24,p24);
a: DF == DFloTimes(p48,p6);
b: DF == DFloNegate(a);
c: DF == DFlo1();
check(DFloEQ(implicit(a,b,c),c));
check(DFloEQ(leftGrouped(a,b,c),c));
check(DFloEQ(rightGrouped(a,b,c),DFlo0()));
check(DFloEQ(nestedGrouped(a,b,c),c));
check(DFloEQ(parenCall(a,b,c),c));
check(DFloEQ(parenReference(a),a));
check(SIntEQ(integerGrouped(SInt1()),SIntPlus(SInt1(),SInt1())));
check(SIntEQ(integerReference(SInt1()),SInt1()));
check(SIntEQ(foldInside(),SIntPlus(SInt1(),SInt1())));
check(booleanGrouped(BoolFalse()));
check(BoolNot(booleanGrouped(BoolTrue())));
plus: DF -> DF := makeAdder(a);
check(DFloEQ(plus(b),DFlo0()));
check(DFloEQ(plus(c),c));
(q: SI,r: SI) == divPair(SInt1());
check(SIntEQ(q,SInt1()));
check(SIntEQ(r,SInt0()));
