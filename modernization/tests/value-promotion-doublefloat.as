#include "axllib"
import from SingleInteger, DoubleFloat;
inline from DoubleFloat;
export { boxedSum: (SingleInteger, DoubleFloat) -> DoubleFloat; rawSum: (SingleInteger, DoubleFloat) -> DFlo$Machine; straight: (DoubleFloat, DoubleFloat) -> DFlo$Machine; };
boxedSum(n: SingleInteger, x: DoubleFloat): DoubleFloat == {
    s: DoubleFloat := 0.0;
    for i in 1..n repeat s := s + x;
    s;
}
rawSum(n: SingleInteger, x: DoubleFloat): DFlo$Machine == {
    s: DoubleFloat := 0.0;
    for i in 1..n repeat s := s + x;
    s::DFlo$Machine;
}
straight(x: DoubleFloat, y: DoubleFloat): DFlo$Machine == (x*y + x)::DFlo$Machine;
