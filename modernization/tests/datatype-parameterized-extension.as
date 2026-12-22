-- Parameterized extensions retain their own implementation signatures.
#include "aldor"
define ExtBase: Category == with { a: () -> MachineInteger; }
define ExtStrong: Category == ExtBase with { b: () -> MachineInteger; }
define ExtStronger: Category == ExtStrong with { c: () -> MachineInteger; }
define ExtExtra: Category == with { extra: () -> MachineInteger; }
define ExtThird: Category == with { third: () -> MachineInteger; }
ExtSmall: ExtBase == add { a(): MachineInteger == 11; }
ExtRich: ExtStrong == add {
    a(): MachineInteger == 11;
    b(): MachineInteger == 37;
}
ExtRichest: ExtStronger == add {
    a(): MachineInteger == 11;
    b(): MachineInteger == 37;
    c(): MachineInteger == 73;
}
ExtProbe(R: ExtBase): with { base: () -> MachineInteger; } == add {
    base(): MachineInteger == a()$R;
}
extend ExtProbe(R: ExtStrong): ExtExtra == add {
    extra(): MachineInteger == b()$R;
}
extend ExtProbe(R: ExtStronger): ExtThird == add {
    third(): MachineInteger == c()$R;
}
ExtSame(R: ExtBase): with { base: () -> MachineInteger; } == add {
    base(): MachineInteger == a()$R;
}
extend ExtSame(S: ExtBase): ExtExtra == add {
    extra(): MachineInteger == a()$S;
}
ExtDependent(R: ExtBase, T: Type, x: T): with { fetch: () -> T; } == add {
    fetch(): T == x;
}
extend ExtDependent(S: ExtStrong, U: Type, y: U): ExtExtra == add {
    extra(): MachineInteger == b()$S;
}
import from MachineInteger;
assert(base()$ExtProbe(ExtSmall) = 11);
assert(base()$ExtProbe(ExtRich) = 11);
assert(extra()$ExtProbe(ExtRich) = 37);
assert(extra()$ExtProbe(ExtRichest) = 37);
assert(third()$ExtProbe(ExtRichest) = 73);
assert(ExtProbe(ExtRich) has ExtExtra);
assert(ExtProbe(ExtRichest) has ExtThird);
assert(extra()$ExtSame(ExtSmall) = 11);
assert(fetch()$ExtDependent(ExtRich, MachineInteger, 57) = 57);
assert(extra()$ExtDependent(ExtRich, MachineInteger, 57) = 37);
