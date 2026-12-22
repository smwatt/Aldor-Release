#include "axllib"
#include "lang1-verify.as"
import from SingleInteger;

-- Local mechanism witness, not a second public mathematical hierarchy.
define Lang1OrderedProduct: Category == with {
    1: %;
    *: (%, %) -> %;
    *: Tuple % -> %;
    default {
        (*)(xs: Tuple %): % == {
            import from Tuple %, SingleInteger;
            n := length xs;
            n = 0 => 1;
            value := element(xs, 1);
            for i in 2..n repeat value := value * element(xs, i);
            value;
        }
    }
}
Words: Lang1OrderedProduct with {
    word: String -> %;
    text: % -> String;
} == add {
    Rep == String;
    import from Rep;
    1: % == per "";
    word(s: String): % == per s;
    text(w: %): String == rep w;
    (a: %) * (b: %): % == per concat(rep a, rep b);
}
import from Words, String;
a := word "a"; b := word "b"; c := word "c";
lang1Verify(text(a * b * c) = "abc");
lang1Verify(text((* )()) = "");
lang1Verify(text((* )(a)) = "a");
lang1Verify(text(c * b * a) = "cba");

lang1Report(4);
