#include "axllib"
#library SelfProvider "self-provider.ao"
import from SelfProvider;
readResult(R:Type,V:Ground(R),B:Result(R,V),b:B):V == get(b)$B;
