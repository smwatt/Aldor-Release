#include "axllib"
#include "lang1-verify.as"
import from SingleInteger;
+: Tuple SingleInteger -> SingleInteger;
+(xs: Tuple SingleInteger): SingleInteger == {
    import from Tuple SingleInteger;
    n := length xs;
    n = 0 => 0;
    value := element(xs, 1);
    for i in 2..n repeat value := value + element(xs, i);
    value;
}
pair(T: Type, value: T): T == value;
export {
    binary: (SingleInteger, SingleInteger, SingleInteger) -> SingleInteger;
    nary: (SingleInteger, SingleInteger, SingleInteger) -> SingleInteger;
    tupleControl: (SingleInteger, SingleInteger, SingleInteger) -> SingleInteger;
    query: SingleInteger -> SingleInteger;
    packed: SingleInteger -> SingleInteger;
}
binary(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger == (a+b)+c;
nary(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger == a+b+c;
tupleControl(a: SingleInteger, b: SingleInteger, c: SingleInteger): SingleInteger == (+)(a,b,c);
query(x: SingleInteger): SingleInteger == {
    T == TypeOf(x);
    y: T := x;
    y;
}
packed(x: SingleInteger): SingleInteger == (: x :);
lang1Verify(binary(1,2,3) = 6);
lang1Verify(nary(1,2,3) = 6);
lang1Verify(tupleControl(1,2,3) = 6);
lang1Verify(query(42) = 42);
lang1Verify(packed(42) = 42);

lang1Report(5);
