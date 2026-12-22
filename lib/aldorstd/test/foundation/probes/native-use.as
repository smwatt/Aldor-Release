#include "axllib"
#library Fixed "fixed-integer.ao"
#library MathTypes "math-types.ao"
#library Layer "scalar-memberships.ao"
#library Aliases "native-alias.ao"
import from Fixed,MathTypes,Layer,Aliases,Int,SInt,Boolean;
x:Int:=17;y:SInt:=x;
if y~=17@SInt then error "native alias value mismatch";
if not(Int has IntegerType)then error "native alias category mismatch";
print<<"PASS native alias"<<newline;
