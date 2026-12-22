++++: FILE_INTERPRETED $z$ and \aldor{Enclosing}.
++ FILE_CONTINUATION remains interpreted despite its marker.

++++ FILE_PLAIN <&> $z$ \aldor{plainFileMissing} **literal**.
+++: FILE_PLAIN_CONTINUATION \aldor{plainFileContinuationMissing}.
#library LangLib "lang.ao"
import from LangLib;
Boolean: with == add;
import from Boolean;
#include "documentation-language-header.as"
local Enclosing: Type == with;
ReferenceSource: with { imported: Type; } == add { imported: Type == with; }
import from ReferenceSource;
macro renamed == macroExpanded;

+++: CATEGORY_DESCRIPTION \aldor{T}.
define DocumentationLanguage(T: Type): Category == with {
    g: (x: T) -> T;
    g: (T, T) -> T;

    plain: T;
    ++ PLAIN_BODY <&> $z$ \aldor{plainMissing} **literal** _ % # & ~ ^.
    ++: PLAIN_CONTINUATION \aldor{plainContinuationMissing}.
    ++
    ++ **PLAIN_STRONG** _PLAIN_EM_.
    ++ # PLAIN_HEADING
    plainAfter: T;

    interpreted: (arg: T) -> (left: T, right: T);
    ++: INTERPRETED_BODY \aldor{arg}, \aldor{left}, \aldor{right}, \aldor{T}.
    ++++ INTERPRETED_CONTINUATION \aldor{Enclosing}, \aldor{imported}.
    +++: QUALIFIED \aldor{imported$ReferenceSource}.
    ++ DESIGNATED \aldor{g @ (T -> T)} and \aldor{g @ ((T, T) -> T)}.
    ++ Arbitrary mathematics: $\DocOpaque{\int_0^1 z\,dz}{\alpha}$.
    ++ Incidental mathematical variables $z$ and ${notInScope}$ stay silent.
    ++ ~~~aldor
    ++ -- \aldor{missingInExample} $ unmatched
    ++ -- \aldor{unclosedInExample
    ++ ~~~
    interpretedAfter: T;

    +++ PLAIN_FORWARD \aldor{plainForwardMissing} $z$.
    ++: PLAIN_FORWARD_CONTINUATION still belongs to the following declaration.
    plainForward: T;

    +++: INTERPRETED_FORWARD \aldor{T}.
    ++ INTERPRETED_FORWARD_CONTINUATION stays forward and interpreted.
    interpretedForward: T;

    plainPost: T;
    ++ PLAIN_POST \aldor{plainPostMissing}.
    +++: PLAIN_POST_CONTINUATION stays backward and plain.
    plainPostAfter: T;

    +++: SPLIT_INTERPRETED \aldor{T}.
    splitParts: T;
    ++ SPLIT_PLAIN \aldor{splitPlainMissing} $r$.

    blankPrevious: T;
    ++ BLANK_PREVIOUS \aldor{blankPlainMissing}.

    +++: BLANK_NEXT \aldor{T}.
    blankNext: T;

    ordinaryPrevious: T;
    ++ ORDINARY_PREVIOUS \aldor{ordinaryPlainMissing}.
    -- An ordinary comment breaks a documentary block.
    +++: ORDINARY_NEXT \aldor{T}.
    ordinaryNext: T;

    codePrevious: T; ++: CODE_PREVIOUS \aldor{T}.
    codeNext: T; ++ CODE_NEXT \aldor{codePlainMissing}.

    +++: MACRO_INTERPRETED \aldor{T}.
    renamed: T;
    ++ MACRO_PLAIN \aldor{macroPlainMissing} $q$.

    warning: T;
    ++: Only interpreted failures warn: \aldor{missingInterpreted} and \aldor{g}.
}
