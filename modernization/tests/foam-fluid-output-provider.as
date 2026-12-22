#pile
#include "axllib.as"
import from TextWriter, String
fluid output: TextWriter;
emitDynamic(): () == { output << "D"; }
