#pile
#include "axllib.as"
import from Boolean, SingleInteger
define A: Category == with
    a: () -> SingleInteger
define B: Category == with
    b: () -> SingleInteger
define C(flag: Boolean): Category == with
    if flag then A else B
D(flag: Boolean): C(flag) == add
    if flag then
        a(): SingleInteger == 17
    else
        b(): SingleInteger == 23
if D(true) has A then
    import from D(true)
    if a() ~= 17 then error "conditional parent A"
else
    error "missing parent A"
if D(false) has B then
    import from D(false)
    if b() ~= 23 then error "conditional parent B"
else
    error "missing parent B"
print << "B41.5 DOMAIN PASS" << newline
