#include "axllib"
import from SingleInteger;
items(): Generator SingleInteger == generate { yield 1; yield 2; }
total: SingleInteger := 0;
for item in items() repeat total := total + item;
if total ~= 3 then error "generator completion/value contract";
print << total << newline;
