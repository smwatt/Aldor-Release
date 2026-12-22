#include "axllib"
define WithMarker(C:Category):Category == C with { marker:SingleInteger; }
import from SingleInteger;
define Readable:Category == with { read:%->SingleInteger; }
Candidate:WithMarker(Readable) with { make:()->%; } == add {
    import from SingleInteger;
    make():% == 42@SingleInteger pretend %;
    read(x:%):SingleInteger == x pretend SingleInteger;
    marker:SingleInteger == 7;
}
x := make()$Candidate;
n:SingleInteger := read(x)$Candidate;
