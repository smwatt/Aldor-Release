#include "axllib"
import from Boolean;
verifyProbe(ok:Boolean):()=={if not ok then error "AS2.1 capability control mismatch";}
import from SingleInteger;sum:SingleInteger:=0;
g:Generator SingleInteger:=generate{yield 1;yield 2;};for x in g repeat sum:=sum+x;
verifyProbe(sum=3);print<<"PASS ordinary generator"<<newline;
