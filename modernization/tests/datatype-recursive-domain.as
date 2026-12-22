#include "axllib"
A: with { read: () -> SingleInteger; } == add {
    read(): SingleInteger == value$B;
}
B: with { value: SingleInteger; read: () -> SingleInteger; } == add {
    value: SingleInteger == 37;
    read(): SingleInteger == read()$A;
}
import from SingleInteger;
assert(read()$A = 37);
assert(read()$B = 37);
