#include "axllib.as"

import from SingleInteger, SingleFloat, DoubleFloat;
macro W == Word$Machine;
import from W;

sfIdentity(x: SingleFloat): SingleFloat == x;
dfIdentity(x: DoubleFloat): DoubleFloat == x;
sfAdd(x: SingleFloat, y: SingleFloat): SingleFloat == x + y;
dfMul(x: DoubleFloat, y: DoubleFloat): DoubleFloat == x * y;

sfTail(x: SingleFloat, n: SingleInteger): SingleFloat ==
        if n = 0 then x else sfTail(x, n - 1);

applySF(f: SingleFloat -> SingleFloat, x: SingleFloat): SingleFloat == f(x);
applyDF(f: DoubleFloat -> DoubleFloat, x: DoubleFloat): DoubleFloat == f(x);
applySF2(f: (SingleFloat, SingleFloat) -> SingleFloat,
         x: SingleFloat, y: SingleFloat): SingleFloat == f(x, y);
applyDF2(f: (DoubleFloat, DoubleFloat) -> DoubleFloat,
         x: DoubleFloat, y: DoubleFloat): DoubleFloat == f(x, y);
wordIdentity(x: W): W == x;
applyWord(f: W -> W, x: W): W == f(x);

sfPair(x: SingleFloat, y: DoubleFloat, z: SingleFloat, w: DoubleFloat):
        (SingleFloat, DoubleFloat) == (x, w);
applyPair(f: (SingleFloat, DoubleFloat, SingleFloat, DoubleFloat) ->
          (SingleFloat, DoubleFloat), x: SingleFloat, y: DoubleFloat,
          z: SingleFloat, w: DoubleFloat): (SingleFloat, DoubleFloat) ==
        f(x, y, z, w);

main(): () == {
        sf: SingleFloat := applySF(sfIdentity, 1.25);
        df: DoubleFloat := applyDF(dfIdentity, 2.5);
        sfSum: SingleFloat := applySF2(sfAdd, 1.25, 2.5);
        dfProduct: DoubleFloat := applyDF2(dfMul, 2.0, 3.0);
        word: W := applyWord(wordIdentity, 42 pretend W);
        local sf2: SingleFloat;
        local df2: DoubleFloat;
        (sf2, df2) := applyPair(sfPair, sf, df, sf, df);
        sf3: SingleFloat := sfTail(sf2, 2000000);
        if sf3 ~= 1.25 or df2 ~= 2.5 or sfSum ~= 3.75 or dfProduct ~= 6.0 or
           (word pretend SingleInteger) ~= 42 then never;
}
