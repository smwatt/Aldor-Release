-- B41.6: arithmetic control; use the unmodified type6 corpus input for cold lookup.
#include "axllib.as"
#library DemoLib "axldem"
import from DemoLib, SingleInteger, Integer;
verify(R: Ring): Ring == {
        import from R;
        four: R := 1+1+1+1;
        sixteen: R := four^2;
        if four ~= (4@Integer)::R or sixteen ~= (16@Integer)::R then
                error "B41.6 category arithmetic";
        print << "four = " << four << newline;
        print << "sixteen = " << sixteen << newline;
        R;
}
Z(n: SingleInteger): Ring == SmallPrimeField n;
import from List Ring;
rings: List Ring := cons(Integer, cons(DoubleFloat,
        [Z n for n: SingleInteger in 2..11]));
map(verify, rings);
print << "B41.6 CATEGORY PASS" << newline;
