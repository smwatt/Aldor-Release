-- B41.6a — Runtime Initialization and Category Lookup Timing
#include "axllib.as"
define Token: Category == with { 0: %; 1: %; }
define Defaulted: Category == with {
        seed: %;
        value: % -> SingleInteger;
        make: () -> %;
        fixed: () -> SingleInteger;
        default { make(): % == seed; fixed(): SingleInteger == 123; }
}
define Parent: Category == Token with { next: % -> %; }
Parametric(T: Type): Category == Token with { convert: T -> %; }
