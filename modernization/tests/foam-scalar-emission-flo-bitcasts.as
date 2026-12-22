#pile
-- Equal-width Float/Bits bitcasts preserve every carrier bit.
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro B16 == Bits16$Machine
macro B32 == Bits32$Machine
macro B64 == Bits64$Machine
macro B128 == Bits128$Machine
macro F16 == Flo16$Machine
macro F32 == Flo32$Machine
macro F64 == Flo64$Machine
macro F128 == Flo128$Machine
macro MB == Bool$Machine
import {
 Bits16__BitcastFlo16: B16 -> F16; Flo16__BitcastBits16: F16 -> B16;
 Bits32__BitcastFlo32: B32 -> F32; Flo32__BitcastBits32: F32 -> B32;
 Bits64__BitcastFlo64: B64 -> F64; Flo64__BitcastBits64: F64 -> B64;
 Bits128__BitcastFlo128: B128 -> F128; Flo128__BitcastBits128: F128 -> B128;
 Bits16__EQ: (B16,B16) -> MB; Bits32__EQ: (B32,B32) -> MB;
 Bits64__EQ: (B64,B64) -> MB; Bits128__EQ: (B128,B128) -> MB;
 Bits16__Zero: () -> B16; Bits32__Zero: () -> B32;
 Bits64__Zero: () -> B64; Bits128__Zero: () -> B128;
 Bits16__Ones: () -> B16; Bits32__Ones: () -> B32;
 Bits64__Ones: () -> B64; Bits128__Ones: () -> B128;
 SInt0: () -> SInt$Machine; SInt1: () -> SInt$Machine;
 SIntEQ: (SInt$Machine,SInt$Machine) -> MB;
 BoolNot: MB -> MB; Halt: SInt$Machine -> Exit;
} from Builtin;
check(b: MB): () == if BoolNot(b) pretend Boolean then Halt(SInt1());
check(SIntEQ(Bits16__EQ(Flo16__BitcastBits16(Bits16__BitcastFlo16(Bits16__Zero())), Bits16__Zero()) pretend SInt$Machine, SInt1()));
check(SIntEQ(Bits32__EQ(Flo32__BitcastBits32(Bits32__BitcastFlo32(Bits32__Zero())), Bits32__Zero()) pretend SInt$Machine, SInt1()));
check(SIntEQ(Bits64__EQ(Flo64__BitcastBits64(Bits64__BitcastFlo64(Bits64__Zero())), Bits64__Zero()) pretend SInt$Machine, SInt1()));
check(SIntEQ(Bits128__EQ(Flo128__BitcastBits128(Bits128__BitcastFlo128(Bits128__Zero())), Bits128__Zero()) pretend SInt$Machine, SInt1()));
check(SIntEQ(Bits16__EQ(Flo16__BitcastBits16(Bits16__BitcastFlo16(Bits16__Ones())), Bits16__Ones()) pretend SInt$Machine, SInt1()));
check(SIntEQ(Bits32__EQ(Flo32__BitcastBits32(Bits32__BitcastFlo32(Bits32__Ones())), Bits32__Ones()) pretend SInt$Machine, SInt1()));
check(SIntEQ(Bits64__EQ(Flo64__BitcastBits64(Bits64__BitcastFlo64(Bits64__Ones())), Bits64__Ones()) pretend SInt$Machine, SInt1()));
check(SIntEQ(Bits128__EQ(Flo128__BitcastBits128(Bits128__BitcastFlo128(Bits128__Ones())), Bits128__Ones()) pretend SInt$Machine, SInt1()));
