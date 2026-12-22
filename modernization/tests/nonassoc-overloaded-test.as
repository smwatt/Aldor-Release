#include "aldor"
import from Boolean;
pick(b:Boolean):Boolean == b;
pick(b:Boolean):Cross(Boolean, Boolean) == (b,b);
f(b:Boolean):Boolean == { (pick b) or b => b; b };
