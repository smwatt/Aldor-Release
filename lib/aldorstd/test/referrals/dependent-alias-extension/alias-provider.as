#include "axllib"
Container(T: Type): with {
    new: () -> %;
    value: % -> SingleInteger;
} == add {
    Rep == SingleInteger;
    import from Rep;
    new(): % == per 42;
    value(x: %): SingleInteger == rep x;
}
IntContainer == Container SingleInteger;
