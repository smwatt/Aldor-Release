#library LangLib "lang.ao"
import from LangLib;
Boolean: with == add;
import from Boolean;

+++: An actual ordinary domain used by the cross-file documentary witness.
Producer(T:Type): with {
    +++: PRODUCER_UNARY
    f: T -> T;
    +++: PRODUCER_BINARY
    f: (T, T) -> T;
} == add {
    f(x:T):T == x;
    f(x:T, y:T):T == y;
}

OuterAlpha: with {
    Inner: with {
        f: Boolean -> Boolean;
        ++: NESTED_ALPHA_F
    };
} == add {
    Inner: with { f: Boolean -> Boolean; } == add { f(x:Boolean):Boolean == x; };
}
local Hidden: with {
    Inner: with { f: Boolean -> Boolean; };
} == add {
    Inner: with { f: Boolean -> Boolean; } == add { f(x:Boolean):Boolean == x; };
}
local Shape: Category == with { Inner: with { f: Boolean -> Boolean; }; };
Other: Shape == add {
    Inner: with { f: Boolean -> Boolean; } == add { f(x:Boolean):Boolean == x; };
}
define OwnerAbsence: Category == with {
    probe: Boolean;
    ++: Unknown local owner \aldor{f$(Inner$Hidden)} and known unavailable owner \aldor{f$(Inner$Other)}.
}
