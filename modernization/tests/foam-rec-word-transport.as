#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro B32 == Bits32$Machine
macro BO == Bool$Machine
macro W == Word$Machine
OneRec == Record(value: B32)
import from Machine
import {
        Bits32__Zero: () -> B32; Bits32__Ones: () -> B32;
        Bits32__EQ: (B32, B32) -> BO;
        BoolNot: BO -> BO;
        SInt1: () -> SInt$Machine; SIntEQ: (SInt$Machine, SInt$Machine) -> BO;
        Halt: SInt$Machine -> Exit;
        StoForceGC: () -> ();
} from Builtin;
check(b: BO): () == if BoolNot(b) pretend Boolean then Halt(SInt1())
makeWord(): W == {
        local rec: OneRec;
        rec := [Bits32__Zero()];
        rec.value := Bits32__Ones();
        rec pretend W
}
fromWord(w: W): OneRec == w pretend OneRec
word: W := makeWord()
StoForceGC()
alias: OneRec := fromWord(word)
check(Bits32__EQ(alias.value, Bits32__Ones()))
alias.value := Bits32__Zero()
check(Bits32__EQ((fromWord(word)).value, Bits32__Zero()))
