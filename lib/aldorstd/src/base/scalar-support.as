---- scalar-support.as: Identity raw/box operations required by the current
---- packed-map elaborator.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Identity raw/box operations required by the current packed-map elaborator
-- for ordinary library values used alongside intrinsic scalar values.
#include "axllib"
raw(x: Boolean): Boolean == x;
box(x: Boolean): Boolean == x;
raw(x: SingleInteger): SingleInteger == x;
box(x: SingleInteger): SingleInteger == x;
raw(x: String): String == x;
box(x: String): String == x;
raw(x: Literal): Literal == x;
box(x: Literal): Literal == x;
raw(x: TextWriter): TextWriter == x;
box(x: TextWriter): TextWriter == x;
