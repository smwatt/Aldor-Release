#include "aldor"
import from Machine;
import {opaque: Word -> Word} from Foreign;
f(x:Word):Word == { w:Word := opaque x; (w pretend SFlo) pretend Word };
