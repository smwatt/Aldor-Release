#include "axllib"
#library Provider "provider.ao"
import from Provider,SingleInteger;
needsF(T:P(f)):SingleInteger==42;
needsLeft(T:P(plus$Left)):SingleInteger==42;
check(ok:Boolean):()==if not ok then error "property separate compilation";
check(needsF(D)=42);
check(needsLeft(L)=42);
check(forward(f,D)=42);
print << "PASS property separate 3" << newline;
