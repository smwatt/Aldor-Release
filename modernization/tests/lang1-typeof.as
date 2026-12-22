#include "axllib"
#include "lang1-verify.as"
import from SingleInteger;
counter: SingleInteger := 0;
next(): SingleInteger == { free counter; counter := counter + 1; counter; }
T == TypeOf(next());
x: T := 42;
lang1Verify(x = 42);
lang1Verify(counter = 0);
first: TypeOf(next()) := 1;
second: TypeOf(next()) := 2;
lang1Verify(counter = 0);

forward(U: Type, value: U): U == {
        V == TypeOf(value);
        copy: V := value;
        copy;
}
lang1Verify(forward(SingleInteger, x) = 42);
direct(U: Type, value: U): TypeOf(value) == value;
lang1Verify(direct(SingleInteger, x) = 42);
two(): (SingleInteger, SingleInteger) == (11, 31);
P == TypeOf(two());
p: P := (11, 31);
(left: SingleInteger, right: SingleInteger) := p;
lang1Verify(left + right = 42);

lang1Report(6);
