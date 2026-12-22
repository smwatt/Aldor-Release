#pile
-- Canonical boolean expressions migrate; arbitrary Bool parameters stay legacy.
#assert AssertConfig
#assert LibraryAxlLib
#include "axllib.as"
macro SI == SInt$Machine
macro MB == Bool$Machine
import {
 SInt0: () -> SI; SInt1: () -> SI; SIntPlus: (SI,SI) -> SI; SIntEQ: (SI,SI) -> MB;
 BoolFalse: () -> MB; BoolTrue: () -> MB; BoolNot: MB -> MB;
 BoolAnd: (MB,MB) -> MB; BoolOr: (MB,MB) -> MB;
 BoolEQ: (MB,MB) -> MB; BoolNE: (MB,MB) -> MB;
 Halt: SI -> Exit;
} from Builtin;
check(b: MB): () == if BoolNot(b) pretend Boolean then Halt(SInt1());
globalTruth: MB == BoolNot(BoolFalse());
unknownNot(b: MB): MB == BoolNot(b);
unknownAnd(x: MB,y: MB): MB == BoolAnd(x,y);
unknownOr(x: MB,y: MB): MB == BoolOr(x,y);
unknownEQ(x: MB,y: MB): MB == BoolEQ(x,y);
unknownNE(x: MB,y: MB): MB == BoolNE(x,y);
canonAnd(): MB == BoolAnd(BoolTrue(),BoolNot(BoolFalse()));
canonOr(): MB == BoolOr(BoolFalse(),BoolTrue());
canonEQ(): MB == BoolEQ(BoolTrue(),BoolNot(BoolFalse()));
canonNE(): MB == BoolNE(BoolFalse(),BoolTrue());
counter: SI := SInt0();
leftSI(): SI == { free counter; counter := SIntPlus(counter,SInt1()); SInt1() }
rightSI(): SI == { free counter; check(SIntEQ(counter,SInt1())); counter := SIntPlus(counter,SInt1()); SInt1() }
check(globalTruth);
check(unknownNot(BoolFalse())); check(BoolNot(unknownNot(BoolTrue())));
check(canonAnd()); check(canonOr()); check(canonEQ()); check(canonNE());
check(BoolNot(unknownAnd(BoolFalse(),BoolTrue())));
check(unknownOr(BoolFalse(),BoolTrue()));
check(unknownEQ(BoolTrue(),BoolTrue())); check(unknownNE(BoolFalse(),BoolTrue()));
check(BoolNot(BoolAnd(SIntEQ(leftSI(),SInt0()),SIntEQ(rightSI(),SInt1()))));
check(SIntEQ(counter,SIntPlus(SInt1(),SInt1())));
counter := SInt0();
check(BoolOr(SIntEQ(leftSI(),SInt1()),SIntEQ(rightSI(),SInt0())));
check(SIntEQ(counter,SIntPlus(SInt1(),SInt1())));

-- Remaining canonical truth-table cells; functions above cover four cells.
check(BoolNot(BoolAnd(BoolFalse(),BoolFalse())));
check(BoolNot(BoolAnd(BoolFalse(),BoolTrue())));
check(BoolNot(BoolAnd(BoolTrue(),BoolFalse())));
check(BoolNot(BoolOr(BoolFalse(),BoolFalse())));
check(BoolOr(BoolTrue(),BoolFalse()));
check(BoolOr(BoolTrue(),BoolTrue()));
check(BoolEQ(BoolFalse(),BoolFalse()));
check(BoolNot(BoolEQ(BoolFalse(),BoolTrue())));
check(BoolNot(BoolEQ(BoolTrue(),BoolFalse())));
check(BoolNot(BoolNE(BoolFalse(),BoolFalse())));
check(BoolNE(BoolTrue(),BoolFalse()));
check(BoolNot(BoolNE(BoolTrue(),BoolTrue())));
