---- native-width-bad-extent.as: Rejected legacy/native storage conversion.
---- Copyright (C) 2026 Stephen M. Watt.
---- Licensed under the Apache License, version 2.0; see legal/LICENSE.

-- Native allocation extents use Nat; legacy SNat requires explicit migration.
#include "aldorstd"
import from SNat, Digit, Array(Digit);
wrong(x: SNat): Array(Digit) == new(x);
