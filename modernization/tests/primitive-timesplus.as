-- Build 36.2 acceptance: exact multiply-add, one final rounding (D011).
#include "axllib"
macro SI == SingleInteger;
macro SF == SingleFloat;
macro DF == DoubleFloat;
macro FS == SFlo$Machine;
macro FD == DFlo$Machine;
import from SI, SF, DF;
import {
    SFloTimesPlus: (FS,FS,FS) -> FS;
    DFloTimesPlus: (FD,FD,FD) -> FD;
    DFloEQ: (FD,FD) -> Bool$Machine;
} from Builtin;

single(a: SF,b: SF,c: SF,expected: SF): () == {
    print << "F single " << ((SFloTimesPlus(a pretend FS,b pretend FS,c pretend FS) pretend SF) = expected) << newline;
    -- Separate rounding of product is a control, not an acceptable TimesPlus.
    product: SF := a*b;
    print << "U single " << (product+c = 0) << newline;
}
double(a: DF,b: DF,c: DF,expected: DF): () == {
    print << "F double " << (DFloEQ(DFloTimesPlus(retract(a)@FD,retract(b)@FD,retract(c)@FD),retract(expected)@FD) pretend Boolean) << newline;
    product: DF := a*b;
    print << "U double " << (product+c = 0) << newline;
}
-- (1+2^-13)(1-2^-13)-1 = -2^-26 exactly; unfused binary32 yields 0.
single(8193.0/8192.0,8191.0/8192.0,-1.0,-1.0/67108864.0);
-- (1+2^-27)(1-2^-27)-1 = -2^-54 exactly; unfused binary64 yields 0.
double(134217729.0/134217728.0,134217727.0/134217728.0,
       -1.0,-1.0/18014398509481984.0);
