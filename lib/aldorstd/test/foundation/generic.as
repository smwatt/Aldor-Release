#include "axllib"
#library FoundationNames "foundation-names.ao"
#library MathTypes "math-types.ao"
import from FoundationNames,MathTypes;
-- The same categories constrain ordinary Type and unboxed DataType members.
twice(T:DataType with Arithmetic,x:T):T == x+x;
polynomial(T:DataType with Arithmetic,x:T,y:T):T == x*x+y;
quotients(T:DataType with IntegralType,x:T,y:T):(T,T) == divide(x,y);
checked(T:DataType with CheckedArithmetic,x:T,y:T):(T,Bool) == checkedMul(x,y);
captured(T:DataType with Arithmetic,x:T):(T->T) == (y:T):T +-> x+y;
identityMap(T:DataType):(T->T) == (x:T):T +-> x;
mixed(T:DataType with Arithmetic,x:T,b:Bool):(T,Bool,T) == (x+x,b,x*x);
unordered(T:DataType with FloatingPointType,x:T):Bool == nan?(x);
combineBits(T:DataType with BitStringType,x:T,y:T):T == xor(x,y);
arithmeticMember(T:DataType):Bool == T has Arithmetic;
bitStringMember(T:DataType):Bool == T has BitStringType;
