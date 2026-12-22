#include "axllib"
GroupedCategory:Category == with (f: % -> %; g: % -> %);
import from SingleInteger;
default callback: (r:SingleInteger, i:SingleInteger) -> ();
apply(callback):() == callback(1,2);
