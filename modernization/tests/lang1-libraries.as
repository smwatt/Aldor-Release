#include "aldorstd"
#include "lang1-verify.as"
import from Integer;

a: Integer := 12345678901234567890123456789012345678901234567890;
b: Integer := -987654321098765432109876543210;
c: Integer := 77;
saved: Integer := a;
lang1Verify(a + b + c = (a + b) + c);
lang1Verify(a*b*c = (a*b)*c);
lang1Verify((+)() = 0@Integer);
lang1Verify((*)() = 1@Integer);
lang1Verify((+)(a) = a);
lang1Verify((* )(a) = a);
lang1Verify(a = saved);

checkNaturals(): () == {
        import from Natural;
        x: Natural := 1000000000000000000000000000000000000000;
        y: Natural := 7;
        z: Natural := 19;
        lang1Verify(x + y + z = (x + y) + z);
        lang1Verify(x*y*z = (x*y)*z);
        lang1Verify((+)() = 0@Natural);
        lang1Verify((*)() = 1@Natural);
}
checkNaturals();

-- This is the existing production Object, with its new delegating hook.
define Readable: Category == with {
        sample: %;
        read: % -> SingleInteger;
}
Wrapped: Readable == add {
        Rep == SingleInteger;
        import from SingleInteger;
        sample: % == per(42@SingleInteger);
        read(x: %): SingleInteger == rep x;
}
O == Object(Readable);
import from O;
original: O := object(Wrapped, sample$Wrapped);
packaged: O := (: sample$Wrapped :);
checkObject(ob: O): () == {
        (T: Readable, value: T) == avail ob;
        import from SingleInteger, T;
        lang1Verify(read(value) = 42);
}
checkObject(original);
checkObject(packaged);

-- LIB1's persistent Pair has an ordinary, unrelated two-value hook. Its
-- expected result selects it alongside Object's dependent package hook.
checkOrdinaryPair(): () == {
        P == Pair(Type, SingleInteger);
        import from P, SingleInteger;
        value: P := (: 42@SingleInteger :);
        (T: Type, number: SingleInteger) := explode value;
        lang1Verify(number = 42);
}
checkOrdinaryPair();

lang1Report(14);
