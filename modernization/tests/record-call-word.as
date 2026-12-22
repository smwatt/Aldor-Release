#include "axllib"

-- A concrete local record result enters the abstract Word array used by List.
import from SingleInteger;
Term == Record(value: SingleInteger);
import from Term, List Term;
copies: SingleInteger := 0;
copyterm(t: Term): Term == { free copies; copies := copies + 1; [t.value] }
makeList(t: Term): List Term == [copyterm t];
original: Term := [42];
copied: List Term := makeList original;
original.value := 17;
assert(first(copied).value = 42);
first(copied).value := 43;
assert(original.value = 17);
assert(first(copied).value = 43);
assert(copies = 1);
