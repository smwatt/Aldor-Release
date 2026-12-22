#include "axllib"
#library SelfProvider "simple-provider.ao"
import from SelfProvider, SingleInteger;
V == Value(42);
B == Builder$V;
x:V := get(sample$B)$B;
