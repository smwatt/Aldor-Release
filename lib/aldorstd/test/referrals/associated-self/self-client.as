#include "axllib"
#library SelfProvider "self-provider.ao"
import from SelfProvider,SingleInteger;
V == Value(SingleInteger,42@SingleInteger);
B == Builder$V;
x:V := get(sample$B)$B;
