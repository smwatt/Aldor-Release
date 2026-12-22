#include "aldorstd"
#library WideProvider "wide.ao"
import from WideProvider;
-- The one Partial constructor accepts natural values, but preserves nominal T.
bad(x: Partial(Integer)): Partial(Int128) == x;
