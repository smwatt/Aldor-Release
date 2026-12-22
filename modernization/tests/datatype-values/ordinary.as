-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
Ordinary: with {
        value: SingleInteger;
        operation: SingleInteger -> SingleInteger;
        Element: Type;
} == add {
        import from SingleInteger;
        value: SingleInteger == 17;
        operation(x: SingleInteger): SingleInteger == x + value;
        Element: Type == SingleInteger;
}
