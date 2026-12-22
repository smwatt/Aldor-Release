#include "axllib"
#library Model "scalar-model.ao"
import from Model;

identity(T: DataType, x: T): T == x;
twice(T: ScalarProbe, x: T): T == x + x;
traitTwice(T: DataType with PlusTrait, x: T): T == x + x;
split(T: ScalarProbe, x: T, y: T): (T,T) == divide(x,y)$T;
pair(T: DataType, U: DataType, x: T, y: U): (T,U) == (x,y);
capture(T: ScalarProbe, x: T): (T -> T) == (y: T): T +-> x + y;
alphaIdentity: (U: DataType, y: U) -> U == identity;
