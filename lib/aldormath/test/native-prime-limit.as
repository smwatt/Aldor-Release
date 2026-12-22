---- Native modulus values with their highest bit set, without signed narrowing.
#include "aldormath"
import from Integer, Natural, Nat;
wordMax: Integer == coerce(max@Nat)$Integer;
-- The supported native profiles are32/64 bits; these are primes near their
-- respective unsigned maxima. This is a target-value test, not host sizeof.
offset: Nat == if wordMax > 4294967295@Integer then 58 else 4;
modulus: Nat == max@Nat - offset;
p: Integer == coerce(modulus)$Integer;
F == PrimeField(modulus);
import from F;
x: F := coerce((-1)@Integer);
if coerce(lift x)$Natural ~= p - 1 then error "high Nat modulus";
if lift(x + 1@F) ~= 0@Natural then error "high Nat reduction";
if coerce(lift inverse(2@F))$Natural ~= (p + 1) quo 2 then
    error "high Nat inverse";
check!()$F;
print << "Prime native limit PASS=4 FAIL=0 SKIP=0" << newline;
