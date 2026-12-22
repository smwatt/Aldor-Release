-- Runtime capability probe: compile this provider separately, then the client.
#include "axllib"
#library FoundationNames "foundation-names.ao"
#library MathTypes "math-types.ao"
import from FoundationNames,MathTypes;
-- Ordinary parameterized algorithm domain: resolve supplied operations at
-- initialization, keeping mathematical composition outside representation code.
Configured(T:DataType with Arithmetic): with {
    polynomial: (T,T) -> T;
} == add {
    local addOp:(T,T)->T := +$T;
    local mulOp:(T,T)->T := *$T;
    polynomial(x:T,y:T):T == addOp(mulOp(x,x),y);
}
