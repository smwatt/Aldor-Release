-- Static FOAM IDs use the existing machine scalar types; no runtime token.
#assert AssertConfig
#assert LibraryLanguage
#include "axllib"
#library BasicLib "basic.ao"
import from BasicLib;
#library New "machine-new.ao"
import from New;
import from MachineNew;
import {
    Bits64__AddCarry: (Bits1,Bits64,Bits64,Bits32,ChainHint) -> (Bits64,Bits1);
    Bits64__SubBorrow: (Bits1,Bits64,Bits64,Bits32,ChainHint) -> (Bits64,Bits1);
    Bits32__Zero: () -> Bits32;
    Bits32__Ones: () -> Bits32;
} from Builtin;
export {
    chainSingle: (Bits1,Bits64,Bits64) -> (Bits64,Bits1);
    chainRequest: (Bits1,Bits64,Bits64) -> (Bits64,Bits1);
} to Foreign C;
chainSingle(c:Bits1,a:Bits64,b:Bits64):(Bits64,Bits1) ==
    Bits64__AddCarry(c,a,b,Bits32__Zero(),Single);
chainRequest(c:Bits1,a:Bits64,b:Bits64):(Bits64,Bits1) ==
    Bits64__SubBorrow(c,a,b,Bits32__Ones(),First);
