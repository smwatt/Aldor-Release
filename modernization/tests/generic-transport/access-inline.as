-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "aldorstd"
#library AP "access.ao"
#library WP "wide.ao"
import from AP, WP, Integer;
inline from AP, WP;
AI == DataAccess(Integer);
AW == DataAccess(Int128);
import from AI, AW;
inline from AI, AW;
inlineInt(x: Integer): Integer == pass(x)$AI;
inlineWide(x: Int128): Int128 == pass(x)$AW;
-- The native and internal entries both have three Word arguments here.
-- Equal physical arity/types still do not establish equal entry protocols.
inlineMiddle(x: Integer): Integer == middle(0, x, 0)$AI;
