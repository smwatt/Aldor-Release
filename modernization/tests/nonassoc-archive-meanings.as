#include "aldor"
HasNumber:Category == with { n: MachineInteger };
F(T:Type): with { flag: Boolean } == {
 import from MachineInteger;
 add { flag:Boolean == T has HasNumber and n$(T pretend HasNumber) > 0 and n$(T pretend HasNumber) > 0; }
}
