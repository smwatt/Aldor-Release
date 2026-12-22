#pile
#assert AssertConfig
#assert LibraryAxlLib
#include "axllib.as"
macro SI == SInt$Machine
macro SF == SFlo$Machine
import { SInt1: () -> SI; SFlo1: () -> SF; SFloPlus: (SF,SF) -> SF } from Builtin
bad: SF := SFloPlus(SInt1(),SFlo1());
