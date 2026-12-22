-- Ordinary convention A remains a separately compiled Word-carrier function.
-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
ordinaryIdentity(T: Type, x: T): T == x;

-- The recursive self-signatures must not wait for their own exports merely
-- because the language also provides the generalized DataType constructor.
OrdinarySelf: with { zero: () -> %; identity: % -> %; } == add {
        Rep == SingleInteger;
        import from Rep;
        zero(): % == per 0;
        identity(x: %): % == x;
}
