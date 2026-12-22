#pile
-- Existing native/Guile narrowing succeeds; SBCL's HInt coercion rejects32768.
-- Keep that conversion and its failure before the migrated arithmetic.
#assert AssertConfig
#assert LibraryAxlLib
#include "axllib.as"
macro SI == SInt$Machine
macro HI == HInt$Machine
macro MB == Bool$Machine
import {
 SInt1: () -> SI; HIntMin: () -> HI;
 HIntToSInt: HI -> SI; SIntToHInt: SI -> HI;
 SIntNegate: SI -> SI; SIntPlus: (SI,SI) -> SI; SIntEQ: (SI,SI) -> MB;
 BoolNot: MB -> MB; Halt: SI -> Exit;
} from Builtin;
check(b: MB): () == if BoolNot(b) pretend Boolean then Halt(SInt1());
boundPlusOne(x: SI): SI == SIntPlus(HIntToSInt(SIntToHInt(x)),SInt1());
large: SI := SIntNegate(HIntToSInt(HIntMin()));
check(SIntEQ(boundPlusOne(large),SIntPlus(HIntToSInt(HIntMin()),SInt1())));
