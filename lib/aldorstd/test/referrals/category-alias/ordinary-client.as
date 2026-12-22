#include "axllib"
#library BP "ordinary-provider.ao"
import from BP;

D: Family SingleInteger == add {
    import from SingleInteger;
    value(x: %): SingleInteger == 42;
}
positive == Canonical(SingleInteger, D);
negative == ThroughAlias(SingleInteger, D);

import from Canonical(SingleInteger,D),ThroughAlias(SingleInteger,D);
