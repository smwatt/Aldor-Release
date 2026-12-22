#include "axllib"
#include "lang1-verify.as"
#library Lang1Macros "macros.ao"
import from SingleInteger;
input: SingleInteger := 42;
T == Lang1OnlyType;
x: T := input;
lang1Verify(x = 42);

lang1Report(1);
