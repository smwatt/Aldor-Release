-- B41.7b: the compiler registers "value" with rtAddStrings before Tiny is
-- forced. The compiler/runtime array ABI must work without procedure inlining.
#include "axllib"

Tiny: with { value: () -> SingleInteger; } == add {
    value(): SingleInteger == 42;
}

export probe: () -> SingleInteger to Foreign C;
probe(): SingleInteger == { import from Tiny; value(); }
