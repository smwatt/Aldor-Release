-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library WP "wide.ao"
import from SingleInteger;
local constructions: SingleInteger := 0;
constructionCount(): SingleInteger == constructions;
Saved(T: DataType, x: T): with {
        value: T;
        generation: SingleInteger;
} == add {
        free constructions;
        constructions := constructions + 1;
        value: T == x;
        generation: SingleInteger == constructions;
}
SavedFixed(x: Int128$WP): with {
        value: Int128$WP;
        generation: SingleInteger;
} == add {
        free constructions;
        constructions := constructions + 1;
        value: Int128$WP == x;
        generation: SingleInteger == constructions;
}
