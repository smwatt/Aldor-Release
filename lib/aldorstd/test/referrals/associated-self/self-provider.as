#include "axllib"
define Ground(R:Type):Category == with { make:R->%; }
define Result(R:Type,T:Ground(R)):Category == with { sample:%; get:%->T; }
ResultValue(R:Type,T:Ground(R),initialize:()->T):Result(R,T) == add {
    Rep == SingleInteger;
    import from Rep;
    sample:% == per 0;
    get(x:%):T == initialize();
}
Value(R:Type,seed:R):Ground(R) with {
    Builder:Result(R,%);
} == add {
    Rep == R;
    make(x:R):% == per x;
    local initialize():% == per seed;
    Builder:Result(R,%) == ResultValue(R,%,initialize);
}
