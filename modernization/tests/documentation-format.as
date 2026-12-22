++++: FILE_OVERVIEW ordinary $z$ is incidental. This file exercises presentation.
#library LangLib "lang.ao"
import from LangLib;
Boolean: with == add;
import from Boolean;
local Enclosing: Type == with;

+++: A category parameter \aldor{T}; signatures supply the interface.
define DocumentationFormat(T:Type): Category == with {
    +++: UNARY_OVERLOAD
    g: T -> T;
    +++: BINARY_OVERLOAD
    g: (T, T) -> T;
    α: T;
    _∀: T;
    _if: T;
    a__b: T;
    _*_+: (T, T, T) -> T;
    _`tick_`: T;

    named: (argument:T) -> (left:T, right:T);
    ++: Explicit \aldor{argument}, \aldor{left}, \aldor{right}, \aldor{T}.
    ++ Overloads \aldor{g @ (T -> T)} and \aldor{g @ ((T,T) -> T)}.
    ++ Escapes \aldor{_∀}, \aldor{_if}, \aldor{a__b}.
    ++ Fused operator \aldor{_*_+ @ ((T,T,T) -> T)} and backticks \aldor{_`tick_`}.
    ++ Opaque macro $\DocOpaque{argument}{left}$ and incidental $z$.
    ++ Mathematics: $∀ α∈T,\ α≤α$ and $\aldor{_∀}=α$.
    ++ Greek and ordinary symbols: $∃β∈ℝ:\ β≠Γ⇒β≥0$.
    ++
    ++ ~~~aldor
    ++ -- LITERAL_EXAMPLE \aldor{missing} $ unmatched
    ++ -- Escaped source identifiers: _∀ α _if a__b
    ++ -- \aldor{unclosedInLiteral
    ++ ~~~
    ++ Inline source `\aldor{missingInline} $` and ``\aldor{missingMulti} ` $``.
    ++ ```\aldor{missingTriple} $``` followed by ordinary \aldor{argument}.
    ++ A multiline source span `\aldor{missingAcross}
    ++ $ unmatched` ends here.

    longHeader: (firstArgument:T, secondArgument:T, thirdArgument:T, fourthArgument:T) -> (firstResult:T, secondResult:T);
    ++: This deliberately long declaration must wrap without changing its signature.

    anonymous: (T, T) -> T;

    conditionalDomain: (U:Type) -> Join(DocumentationFormat U,
        if U has with { required: U; } then DocumentationFormat U) with;
    ++: A compiler conditional Join may wrap inside an inline signature heading.


    sameFirst: (sharedArgument:T) -> (sharedResult:T);
    ++: FIRST_SHARED \aldor{sharedArgument}, \aldor{sharedResult}, enclosing \aldor{T}.
    sameSecond: (sharedArgument:T) -> (sharedResult:T);
    ++: SECOND_SHARED \aldor{sharedArgument}, \aldor{sharedResult}, enclosing \aldor{T}.

    defaults: (U:Type == Enclosing) -> U;
    ++: The binder \aldor{U} has the ordinary lexical default \aldor{Enclosing}.

    (groupOne, groupTwo): T;
    ++: GROUPED_DESCRIPTION belongs to the first declaration only.

    nested: (U:Type) -> with {
        longOperation: (firstArgument:T, secondArgument:T, thirdArgument:T, fourthArgument:T) -> (firstResult:T, secondResult:T);
        operation: (%, U) -> T;
        ++: Enclosing \aldor{U} and \aldor{T}.
    };

    if T has with { required: T; } then {
        conditional: (value:T) -> T;
        ++: The guarded value \aldor{value} uses the ordinary conditional scope.
    }
}
