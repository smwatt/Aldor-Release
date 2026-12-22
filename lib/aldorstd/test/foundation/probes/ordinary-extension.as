#include "axllib"
import from Boolean;
verifyProbe(ok:Boolean):()=={if not ok then error "AS2.1 capability control mismatch";}
define AS21Plus:Category==with{+:(%,%)->%;}
O:with{coerce:SingleInteger->%;value:%->SingleInteger;+:(%,%)->%;}==add{Rep==SingleInteger;import from Rep;coerce(x:SingleInteger):%==per x;value(x:%):SingleInteger==rep x;(x:%)+(y:%):%==per(rep x+rep y);}
extend O:AS21Plus==O add{}
f(T:DataType with AS21Plus,x:T):T==x+x;
import from SingleInteger,O;verifyProbe(value(f(O,coerce(7)))=14);verifyProbe(O has AS21Plus);print<<"PASS ordinary"<<newline;
