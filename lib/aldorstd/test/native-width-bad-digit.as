---- native-width-bad-digit.as: Rejected legacy/native storage conversion.
---- Copyright (C) 2026 Stephen M. Watt.
---- Licensed under the Apache License, version 2.0; see legal/LICENSE.

-- Equal Word carriers do not introduce an implicit legacy/native conversion.
#include "aldorstd"
import from SNat, Digit;
wrong(x: SNat): Digit == coerce(x)$Digit;
