---- foundation-names.as: Inferred aliases preserve the compiler-recognized
---- bootstrap identities.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Inferred aliases preserve the compiler-recognized bootstrap identities.
-- Do not annotate these aliases merely as Type: doing so hides that identity.
-- Do not use token macros: they also rewrite Bool$MachineNew/Flo64$MachineNew.
#include "axllib"

+++ AldorStd logical vocabulary; the existing compiler-recognized Boolean.
Bool == Boolean;
+++ AldorStd character vocabulary; the existing bootstrap Character identity.
+++ UTF-8 String/StringBuilder contracts are adopted design, not implemented here.
Char == Character;
