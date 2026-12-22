-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "aldorstd"
#library GenericProvider "generic.ao"
#library WideProvider "wide.ao"
import from WideProvider;
macro Adapt == Generic$GenericProvider;
import from Adapt(Int128), SingleInteger;

local visits: SingleInteger := 0;
visitCount(): SingleInteger == visits;
visit(x: Int128): Int128 == { free visits; visits := visits + 1; x; }
wideOnce(x: Int128): Int128 == retract(coerce(visit x)@Adapt(Int128));
integerSample(): Integer == 123456789012345678901234567890;
