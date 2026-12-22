#include "axllib"
p41Leaf(T: Ring, x: T, y: T): T == { import from T; x + y; }
p41LeafToken(T: with { token: SingleInteger; }): SingleInteger == token$T;
