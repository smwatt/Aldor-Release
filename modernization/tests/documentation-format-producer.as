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
OuterBeta: with {
    Inner: with {
        f: Boolean -> Boolean;
        ++: NESTED_BETA_F
    };
} == add {
    Inner: with { f: Boolean -> Boolean; } == add { f(x:Boolean):Boolean == x; };
}

OuterSilent: with {
    Inner: with { f: Boolean -> Boolean; };
} == add {
    Inner: with { f: Boolean -> Boolean; } == add { f(x:Boolean):Boolean == x; };
}

define LocalQueries: Category == with {
    probe: Boolean;
    ++: Local owners \aldor{f$(Inner$OuterAlpha)} and \aldor{f$(Inner$OuterBeta)}.
}
