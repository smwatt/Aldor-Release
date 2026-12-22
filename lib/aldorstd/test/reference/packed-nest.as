#include "axllib"
#include "scalars.as"
import from Int16;
a:Int16 := 2; b:Int16 := 3;
s:String := format(a+b);
if s~="5" then error "packed expression lost";
print << "PASS nested packed expression" << newline;
