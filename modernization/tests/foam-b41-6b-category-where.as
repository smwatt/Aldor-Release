-- B41.6b: parent builders capture where-bound values in their environment.
#include "axllib"
import from SingleInteger;
define Parent(n: SingleInteger): Category == with {
        value: () -> SingleInteger;
}
define Other: Category == with { other: () -> SingleInteger; }
define Child(n: SingleInteger): Category == (
        Join(Parent(dim), Other) with { } where {
                dim: SingleInteger == n + 1;
        });
Example: Child(3) == add {
        value(): SingleInteger == 4;
        other(): SingleInteger == 9;
}
import from Example;
print << value() << " " << other() << newline;
