#pile
#include "axllib.as"
macro FD == DFlo$Machine
import from Boolean, String
import { DFlo0: () -> FD; DFlo1: () -> FD; DFloPlus: (FD,FD) -> FD; DFloEQ: (FD,FD) -> Bool$Machine; } from Builtin
fluid number: FD;
readDynamic(): FD == number;
makeNumber(): () -> FD == {
    fluid number: FD := DFlo1();
    readCell(): FD == number;
    number := DFloPlus(number, DFlo1());
    readCell
}
getter := makeNumber();
probe(): () == {
    fluid number: FD := DFlo0();
    print << (DFloEQ(getter(), DFloPlus(DFlo1(),DFlo1())) pretend Boolean) << newline;
    print << (DFloEQ(readDynamic(), DFlo0()) pretend Boolean) << newline;
}
probe();
