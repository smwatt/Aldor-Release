#include "axllib"
define FoundationPlus:Category==with {
    plus:(%,%)->%; twice:%->%; value:%->SingleInteger;
    default twice(x:%):%==plus(x,x);
}
FoundationCounter:with {
    construct:SingleInteger->%;value:%->SingleInteger;plus:(%,%)->%;
}==add {
    Rep==SingleInteger;import from Rep;
    construct(x:SingleInteger):%==per x;
    value(x:%):SingleInteger==rep x;
    plus(x:%,y:%):%==per(rep x+rep y);
}
