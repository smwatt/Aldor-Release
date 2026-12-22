-- Semantic targets, not executable documentary expressions.
#library LangLib "lang.ao"
import from LangLib;
Boolean: with == add;
import from Boolean;
local Enclosing: Type == with;
ReferenceSource: with { imported: Type; } == add { imported: Type == with; }
import from ReferenceSource;

+++: A category parameter: \aldor{T}.
define References(T: Type): Category == with {
    f: (x: T) -> T;
    f: (T, T) -> T;
    gcd: (T, T) -> T;
    café: T;
    α: T;
    _if: T;
    a__b: T;
    target: (arg: T) -> (left: T, right: T);
    ++: Explicit binders: \aldor{arg}, \aldor{left}, \aldor{right}, \aldor{T}.
    ++: Ordinary scope: \aldor{Enclosing}, \aldor{imported}.
    ++: Qualification: $\aldor{imported$ReferenceSource}$.
    ++: Designations: \aldor{f @ (T -> T)} and \aldor{f @ ((T, T) -> T)}.
    ++: Unicode and escapes: \aldor{café}, \aldor{α}, \aldor{_if}, \aldor{a__b}.
    ++: Implicit: $T$, ${arg}$, ${left}$, ${right}$, ${gcd}$ and $α$.
    ++: Incidental $z$ and ${notInScope}$ and ungrouped $gcd$ remain silent.
    ++: Arbitrary math: $\DocCustom{\int_0^1 z\,dz}{\alpha}$ and $\f$ and
    ++: $$\begin{array}{c} T & \frac{\aldor{arg}}{z} \\ \end{array}$$
    ++: $T % \aldor{missingInMathComment} $
    ++: + z$
    ++: Literal examples are never queries:
    ++: ~~~aldor
    ++: -- \aldor{missingInExample} $T$ ${gcd}$
    ++: ~~~
    warning: T;
    ++: Unresolved \aldor{missingExplicit} and ambiguous \aldor{f}.
    ++: Invalid syntax \aldor{f @ (} is only a warning.
    after: (arg: T) -> T;
    ++: The next reference still resolves after failures: \aldor{arg}.
    if T has with { required: T; } then {
        conditional: (value: T) -> T;
        ++: Guarded reference: \aldor{conditional @ (T -> T)}, \aldor{required$T} and $T$.
    }
}

+++: A domain parameter: \aldor{U}, and enclosing \aldor{Enclosing}.
ReferenceDomain(U: Type): with == add;

+++: The parameter shadows the enclosing constant: \aldor{Enclosing}.
define Shadow(Enclosing: Type): Category == with;

define WhereEnvironment: Category == (with {
    probe: Type;
    ++: An enclosing lexical declaration: \aldor{Helper}.
} where { Helper: Type == with; });
