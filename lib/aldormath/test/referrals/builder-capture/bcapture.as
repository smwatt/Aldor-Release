#include "aldorstd"
local MakeBuilder(T: Type, V: Type, extent: Nat): with {
    count: () -> Nat;
} == add {
    count(): Nat == extent;
}
Container(T: Type): with {
    Builder: with { count: () -> Nat; };
} == add {
    V == %;
    local n: Nat == 3;
    Builder: with { count: () -> Nat; } == MakeBuilder(T,V,n);
}
import from Nat;
D == Container(Integer);
B == Builder$D;
import from B;
x: Nat := count()$B;
print << "captured " << x << newline;
if x ~= 3 then error "captured extent mismatch";
