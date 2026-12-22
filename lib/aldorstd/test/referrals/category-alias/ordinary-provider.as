#include "axllib"
define Family(T: Type): Category == with { value: % -> T; }
AliasFamily == Family;
Canonical(T: Type, D: Family T): with {} == add;
ThroughAlias(T: Type, D: AliasFamily T): with {} == add;
