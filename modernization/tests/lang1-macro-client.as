#include "axllib"
#include "lang1-verify.as"
#library Lang1Macros "macros.ao"
-- #library uses the established automatic exported-macro import.
import from SingleInteger;
+(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger ==
        ((100*a) + (10*b)) + c;
pair(T: Type, x: T): T == x;
a: SingleInteger := 1;
b: SingleInteger := 2;
c: SingleInteger := 3;
input: SingleInteger := 42;
lang1Verify(Lang1Three = 123);
lang1Verify(Lang1Grouped = 6);
lang1Verify(Lang1Prefix = 6);
T == Lang1Type;
x: T := Lang1Pack;
lang1Verify(x = 42);

lang1Report(4);
