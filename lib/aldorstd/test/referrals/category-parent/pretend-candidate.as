#include "aldorstd"
#library Candidate "pretend.ao"
import from Candidate, SingleInteger;
check(ok:Bool):()=={if not ok then error "Pretend contract assertion";}
-- Pretend records the actual failure of an exact law; it does not repair it.
CyclicValue: Pretend(TotallyOrderedType) with {
    cyclic: SingleInteger -> %;
} == add {
    Rep == SingleInteger;
    import from Rep;
    cyclic(n: SingleInteger): % == {
        n < 0 or n > 2 => error "CyclicValue: outside test range";
        per n;
    }
    lie: String == "Order is cyclic and not transitive.";
    (x: %) = (y: %): Bool == rep x = rep y;
    (x: %) <= (y: %): Bool ==
        rep x = rep y or (rep x + 1) rem 3 = rep y;
}
import from CyclicValue, String;
check(lie$CyclicValue = "Order is cyclic and not transitive.");
check(cyclic 0 <= cyclic 1);
check(cyclic 1 <= cyclic 2);
check(not (cyclic 0 <= cyclic 2));
