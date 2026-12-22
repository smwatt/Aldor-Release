++++: UNIT_OVERVIEW with $∀ x∈ℤ:\ x≤x$ and \aldor{DocumentedCategory}.
#library LangLib "lang.ao"
import from LangLib;
Boolean: with == add;
import from Boolean;

+++: CATEGORY_FORWARD describes \aldor{T}.
define DocumentedCategory(T: Type): Category == with {
    +++ LEGACY_LITERAL <&> $notMath$ \aldor{notAReference}.
    legacy: T;
    +++: FORWARD_BLOCK \aldor{T}.
    forward: T;
    backward: (argument: T) -> (left: T, right: T);
    ++: BACKWARD_BLOCK \aldor{argument}, \aldor{left}, \aldor{right}.
    ++ Links \aldor{overloaded @ (T -> T)} and \aldor{overloaded @ ((T,T) -> T)}.
    ++ Unicode $∀ α∈ℤ:\ α≤α$ and nested $\text{ratio $\frac{x}{y}$}$.
    ++ ~~~aldor
    ++ -- LITERAL_PROTECTED \aldor{missingLiteral} $ unclosed
    ++ ~~~
    ++ Inline `\aldor{missingInline} $` stays literal.
    overloaded: T -> T;
    overloaded: (T, T) -> T;
    anonymous: (T, T) -> T;
    (groupFirst, groupSecond): T;
    ++: GROUP_FIRST_ONLY
    empty: T;
    ++:
    absent: T;
    if T has with { required: T; } then {
        available: (value: T) -> T;
        ++: CONDITION_BODY \aldor{value}.
    }
    nested: (U: Type) -> with {
        own: (%, U) -> T;
        ++: NESTED_BODY \aldor{U}, \aldor{T}.
    };
}

+++: DOMAIN_FORWARD
DocumentedDomain: with {
    identity: (T: Type, x: T) -> T;
    ++: DOMAIN_OPERATION \aldor{x}.
} == add {
    identity(T: Type, x: T): T == x;
}
