#pile
#include "axllib.as"
#library Provider "provider.ao"
import from Provider;
macro SI == SingleInteger
import from SI, String
-- Imported declaration: introduce no mandatory base binding.
rebound(): SI == { fluid channel := 42; readChannel() }
print << rebound() << newline;
