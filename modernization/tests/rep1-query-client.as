#include "axllib"
#library Parameters "parameters.ao"
import from Parameters, SingleInteger, TextWriter, String, Character;
print << fixBits() << " " << floBits() << " " << indirectFixBits() << newline;
