#include "axllib"
#library Provider "alias-provider.ao"
import from Provider;
extend Container(T: Type): with { other: % -> SingleInteger; }
== Container(T) add {
    other(x: %): SingleInteger == value x;
}
