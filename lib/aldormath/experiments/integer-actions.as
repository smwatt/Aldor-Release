---- integer-actions.as: The existing Integer ring acts on itself on both sides.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath"

-- Both actions are the existing multiplication; associativity gives compatibility.
extend NewInteger: Bimodule(Integer, Integer)
== NewInteger add {};
