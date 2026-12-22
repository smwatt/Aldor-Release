#include "axllib"
define Result(T:Type):Category == with { sample:%; get:%->T; }
ResultValue(T:Type, initialize:()->T):Result(T) == add {
    Rep == SingleInteger;
    import from Rep;
    sample:% == per 0;
    get(x:%):T == initialize();
}
Value(seed:SingleInteger):with {
    make:SingleInteger->%;
    Builder:Result(%);
} == add {
    Rep == SingleInteger;
    import from Rep;
    make(n:SingleInteger):% == per n;
    local initialize():% == per seed;
    Builder:Result(%) == ResultValue(%, initialize);
}
