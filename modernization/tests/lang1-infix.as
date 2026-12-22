#include "axllib"
#include "lang1-verify.as"
import from SingleInteger;

+(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger ==
        ((100*a) + (10*b)) + c;

lang1Verify(1 + 2 + 3 = 123);
lang1Verify((1 + 2) + 3 = 6);
lang1Verify(1 + (2 + 3) = 6);
lang1Verify(+(1, 2) + 3 = 6);
lang1Verify(1 + 2*3 + 4 = 164);

lang1Report(5);
