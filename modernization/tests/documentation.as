-- DOC2 focused source fixture. No documentary expression is executable.
#library LangLib "lang.ao"
import from LangLib;
Boolean: with == add;
import from Boolean;
macro operationAlias == macroOperation;

+++: Named and anonymous slots are taken from the compiler's declarations.
define Documentation(T: Type): Category == with {
    named: (x: T) -> T;
    ++: Returns $x$; an unknown mathematical variable $z$ is harmless.
    anonymous: (T, T) -> T;
    ++: No parameter names are invented.
    split: T -> (hi: T, lo: T);
    ++: Keeps both declared result names.
    -- Actual named-result interface from aldorstd/src/arithmetic/new-integer.as.
    divide:(x:%,y:%)->(quotient:%,remainder:%);
    f: (x: T) -> T;
    ++: Unary overload. See \aldor{f @ (T -> T)}.
    f: (T, T) -> T;
    ++: Binary overload; ${gcd}$ is only mathematical text in DOC2.
    (left, right): T;
    ++: Group attachment belongs only to the first identifier.
    _*_+: (T, T, T) -> T;
    ++: Ordinary escaped notation: \aldor{_*_+ @ ((%, %, %) -> %)}.
    ++: In mathematics: $\aldor{f$T} = a$.
    ++: Literal punctuation: \aldor{f({x}, "_#%$", _if)}.
    ++: Nested mathematics: $\frac{\aldor{x_y}}{\aldor{z}}$.
    ++: Literal ligatures: \aldor{-- << >> '' ``}.
    ++: $a % dollar in this TeX comment: $
    ++: + b$
    ++: Custom mathematics is unchanged:
    ++: $$
    ++: \begin{array}{cc}\DocPair{a}{b} & \mathop{\mathrm{rank}}(A)\\
    ++: a & b\end{array}
    ++: $$
    ++: $$
    ++: - a + b
    ++: $$
    ++:
    ++: Examples remain literal, including documentation-looking text.
    ++: ~~~aldor
    ++: -- \aldor{NOT A REFERENCE; $ deliberately unmatched
    ++: -- \end{verbatim} # % _ { }
    ++: f(x);
    ++: ~~~
    ++: - Prose item with $a$.
    ++: - Another item.
    _if: T -> T;
    ++: Escaped keyword.
    #: T;
    ++: An operator name must not become Markdown heading punctuation.

    +++: PRE-braced
    order: T -> T;
    ++: POST-braced
    operationAlias: T -> T;
    ++: Macro documentation survives normal expansion.
    if T has with then {
        conditional: T -> T;
        ++: An explicit conditional export.
    }
    default named(x: T): T == x;
}

+++: A domain with one explicit exported operation.
DocumentationDomain(T: Type): with {
    identity: (x: T) -> T;
    ++: Identity preserves $x$.
} == add {
    identity(x: T): T == x;
    local privateIdentity(x: T): T == x;
}

+++: Inherited operation documentation is not propagated.
define DocumentationChild(T: Type): Category == Documentation T with {
    own: T -> T;
    ++: Only the new operation is declared here.
}
