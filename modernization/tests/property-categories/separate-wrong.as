#include "axllib"
#library Provider "provider.ao"
import from Provider,SingleInteger;
needsRight(T:P(plus$Right)):SingleInteger==42;
print << needsRight(L) << newline;
