#include "axllib"
define Family(T: Type): Category == with { value: % -> T; }
define AliasFamily == Family;
Canonical(T: Type, D: Family T): with {} == add;
ThroughAlias(T: Type, D: AliasFamily T): with {} == add;
