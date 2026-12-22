#assert AssertConfig
#assert LibraryLanguage
#assert AllMacros
#include "axllib"
#library AxlLib "axllib"
import { SingleInteger:Type; String:Type; } from AxlLib;
f(x:SingleInteger):SingleInteger == x;
g(x:String):String == x;
