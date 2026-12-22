-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "aldorstd"
#library AccessProvider "access.ao"
#library WideProvider "wide.ao"
import from AccessProvider, WideProvider;
AW == DataAccess(Int128);
AI == DataAccess(Integer);
accessWide(x: Int128): Int128 == pass(x)$AW;
accessInt(x: Integer): Integer == pass(x)$AI;
resultWide(x: Int128): Int128 == obtain(((): Int128 +-> x))$AW;
