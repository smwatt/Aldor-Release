#include "axllib"
#library First "lib1-initializer-first.ao"
#library Second "lib1-initializer-second.ao"
import from First, Second, SingleInteger;
print << firstValue() + secondValue() << newline;
