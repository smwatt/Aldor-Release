#pile
#assert AssertConfig
#assert LibraryAxlLib
#include "axllib.as"
macro SI == SInt$Machine
macro MB == Bool$Machine
import {
    SInt0: () -> SI; SInt1: () -> SI;
    SIntPlus: (SI, SI) -> SI; SIntEQ: (SI, SI) -> MB;
    BoolNot: MB -> MB; Halt: SI -> Exit;
} from (Builtin);
check(b: MB): () == if (BoolNot(b) pretend Boolean) then Halt(SInt1());
+(x: SI,y: SI): SI == SIntPlus(x,y);
+(x: SI): SI == (x);
id(x: SI): SI == (x);
curried(x: SI)(y: SI): SI == (x+y);
unit(): SI == (SInt1());
over(x: SI): SI == ((x));
over(x: MB): MB == (x);
macro grouped(x,y) == (SIntPlus(x,y));
macro F == (SI) -> (SI);
fn: F == (x: SI): SI +-> (x);
pair(x: SI): (SI,SI) == (x,x);
local (a: SI,b: SI);
(a,b) := pair((SInt1()));
(a) := (SIntPlus(a,SInt1()));
check(SIntEQ(a,SIntPlus(SInt1(),SInt1())));
check(SIntEQ(b,SInt1()));
check(SIntEQ((a+b)+b,a+(b+b)));
check(SIntEQ(((a+b))+b,(a)+b+b));
check(SIntEQ((id)((a)),a));
check(SIntEQ((grouped)(a,b),a+b));
check(SIntEQ(curried(a)(b),a+b));
check(SIntEQ(fn((a)),a));
check(SIntEQ((unit()),SInt1()));
check(SIntEQ(over(a),a));
check(SIntEQ(+(a),a));
check(over(SIntEQ(a,a)));
check(SIntEQ((if (SIntEQ(a,a) pretend Boolean) then a else b),a));
-- Nested grouping must transport a multiple value to Cross exactly once.
Pair == Cross(SI,SI);
asPair(x: SI): Pair == (((x,x)));
import from Pair;
(u: SI,v: SI) == asPair(SInt1());
check(SIntEQ(u,SInt1()));
check(SIntEQ(v,SInt1()));

-- Conditional multiple results must project grouping onto both destinations.
choosePair(x: SI): (SI,SI) ==
    if (SIntEQ(x,x) pretend Boolean) then ((x,x)) else ((SInt1(),SInt1()));
(c: SI,d: SI) == choosePair(a);
check(SIntEQ(c,a));
check(SIntEQ(d,a));

-- Qualification applies to the enclosed operator, preserving result grouping.
qualified(x:SingleInteger):SingleInteger == (x+x)$SingleInteger;
check(SIntEQ(qualified(a pretend SingleInteger) pretend SI,SIntPlus(a,a)));

-- Anonymous unit and curried macro/infix parameter lists are grammar.
lambdaUnit: () -> SI == ():SI +-> SInt1();
check(SIntEQ(lambdaUnit(),SInt1()));
macro sum4(x,y)(z)(w) == SIntPlus(SIntPlus(x,y),SIntPlus(z,w));
check(SIntEQ(sum4(a,b)(a)(b),SIntPlus(SIntPlus(a,b),SIntPlus(a,b))));
((x:SI) * (y:SI))(z:SI):SI == SIntPlus(SIntPlus(x,y),z);
check(SIntEQ((a*b)(b),SIntPlus(a,SIntPlus(b,b))));
