#include "axllib"
#include "scalars.as"
import from Int16,SingleInteger;
n:SingleInteger:=42;
x:Int16:=n::Int16;
s:String:=format(x);
if s~="42" then error "packed coercion result lost";
print << "PASS packed coercion syntax" << newline;
