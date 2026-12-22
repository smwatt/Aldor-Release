#include "axllib"
import from Boolean;
verifyProbe(ok:Boolean):()=={if not ok then error "AS2.1 capability control mismatch";}
define AS21Default:Category==with{f:%->%;default f(x:%):%==x;}
D:AS21Default with{coerce:SingleInteger->%;value:%->SingleInteger;}==add{Rep==SingleInteger;coerce(x:SingleInteger):%==per x;value(x:%):SingleInteger==rep x;}
import from D,SingleInteger;verifyProbe(value(f(coerce(3)))=3);print<<"PASS ordinary default"<<newline;
