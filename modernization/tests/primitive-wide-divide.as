-- Build 36.2 acceptance: general three-result unsigned division (D010).
#include "axllib"
macro SI == SingleInteger;
macro W == Word$Machine;
import from SI;
import {
    SIntMax: () -> SI;
    SIntLength: SI -> SI;
    WordDivideDouble: (W,W,W) -> (W,W,W);
} from Builtin;

bits: SI := SIntLength(SIntMax()) + 1;
check(h: SI, l: SI, d: SI): () == {
    (qh,ql,r) := WordDivideDouble(h pretend W,l pretend W,d pretend W);
    -- Print signed views; the runner reconstructs all W unsigned bits.
    print << "W " << bits << " " << h << " " << l << " " << d
          << " " << (qh pretend SI) << " " << (ql pretend SI)
          << " " << (r pretend SI) << newline;
}
check(0,13,5); check(1,0,1); check(1,0,2); check(1,1,2);
check(3,7,2); check(1,0,3); check(-1,-1,2); check(-1,-1,-1);
-- NatDiv-compatible high=0 cases must use unsigned low-word interpretation.
check(0,-1,2); check(0,-1,-1);
