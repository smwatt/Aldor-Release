#include "axllib"
#include "lang1-verify.as"
import from SingleInteger, String;

-- A user hook unrelated to Object, coercions or representation knowledge.
pair(T: Type, value: T): T == value;
counter: SingleInteger := 0;
next(): SingleInteger == { free counter; counter := counter + 1; counter; }

x: SingleInteger := (: next() :);
lang1Verify(x = 1);
lang1Verify(counter = 1);
nested: SingleInteger := (: (: next() :) :);
lang1Verify(nested = 2);
lang1Verify(counter = 2);
(a: SingleInteger, b: String) := (: 42@SingleInteger, "hello"@String :);
lang1Verify(a = 42);
lang1Verify(b = "hello");
f(): SingleInteger == 7;
lang1Verify(f(: :) = 7);

-- The contextual result selects the same operand meaning used by TypeOf.
import from Integer;
i: SingleInteger := (: 3 :);
d: Integer := (: 3 :);
lang1Verify(i = 3@SingleInteger);
lang1Verify(d = 3@Integer);
two(): (SingleInteger, SingleInteger) == (11, 31);
P == TypeOf(two());
p: P := (: two() :);
(left: SingleInteger, right: SingleInteger) := p;
lang1Verify(left + right = 42@SingleInteger);
nestedProduct: P := (: (: 11@SingleInteger, 31@SingleInteger :) :);
(nestedLeft: SingleInteger, nestedRight: SingleInteger) := nestedProduct;
lang1Verify(nestedLeft + nestedRight = 42@SingleInteger);

-- The hosted closure also exercises n-ary selection and operand evaluation.
(+)(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger ==
        ((100*a) + (10*b)) + c;
lang1Verify(next() + next() + next() = 345);
lang1Verify(counter = 5);

lang1Report(13);
