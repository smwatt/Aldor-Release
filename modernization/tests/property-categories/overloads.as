#include "axllib"
import from SingleInteger, Integer;
Apply(op:(SingleInteger,SingleInteger)->SingleInteger):with {value:SingleInteger;} == add {value:SingleInteger==op(20,22);}
check(ok:Boolean):() == if not ok then error "qualified overload";
check(value$Apply(+)=42);
check(value$Apply(+$SingleInteger)=42);
check(value$Apply(+@((SingleInteger,SingleInteger)->SingleInteger))=42);
check(value$Apply((+$SingleInteger)@((SingleInteger,SingleInteger)->SingleInteger))=42);
define aliasPlus:(SingleInteger,SingleInteger)->SingleInteger == +$SingleInteger;
check(value$Apply(aliasPlus)=42);
print << "PASS qualified overloads 5" << newline;
