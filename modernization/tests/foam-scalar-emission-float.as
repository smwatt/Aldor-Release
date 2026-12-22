#pile
#assert AssertConfig
#assert LibraryAxlLib
#include "axllib.as"
macro SI == SInt$Machine
macro SF == SFlo$Machine
macro MB == Bool$Machine
import {
 SInt0: () -> SI; SInt1: () -> SI;
 SIntPlus: (SI,SI) -> SI; SIntEQ: (SI,SI) -> MB;
 SFlo0: () -> SF; SFlo1: () -> SF; SFloMin: () -> SF; SFloMax: () -> SF;
 SFloPlus: (SF,SF) -> SF; SFloTimes: (SF,SF) -> SF; SFloNegate: SF -> SF;
 SFloEQ: (SF,SF) -> MB; SIntToSFlo: SI -> SF;
 BoolNot: MB -> MB; Halt: SI -> Exit;
} from Builtin;
check(b: MB): () == if BoolNot(b) pretend Boolean then Halt(SInt1());
one: SF == SFloPlus(SFlo0(), SFlo1());
sumFlo(a: SF,b: SF): SF == SFloPlus(a,b);
counter: SI := SInt0();
left(): SF == { free counter; counter := SIntPlus(counter,SInt1()); one }
right(): SF == { free counter; check(SIntEQ(counter,SInt1())); counter := SIntPlus(counter,SInt1()); one }
makeAdder(seed: SF): SF -> SF == {
 value: SF := seed;
 (x: SF): SF +-> { free value; value := SFloPlus(value,x); value }
}
two: SF := SIntToSFlo(SIntPlus(SInt1(),SInt1()));
check(SFloEQ(sumFlo(one,one),two));
check(SFloEQ(SFloPlus(left(),right()),two));
check(SIntEQ(counter,SIntPlus(SInt1(),SInt1())));
check(SFloEQ(SFloPlus(SFloMax(),SFlo0()),SFloMax()));
check(SFloEQ(SFloPlus(SFloMax(),SFloNegate(SFloMax())),SFlo0()));
check(SFloEQ(SFloPlus(SFloMin(),SFloMin()),SFloTimes(SFloMin(),two)));
check(SFloEQ(SFloPlus(SFloNegate(SFlo0()),SFloNegate(SFlo0())),SFlo0()));
plus: SF -> SF := makeAdder(one);
check(SFloEQ(plus(one),two));
check(SFloEQ(plus(one),SFloPlus(two,one)));
