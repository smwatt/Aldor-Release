#include "axllib"
#library Parent "parent.ao"
import from Parent, SingleInteger;
define Readable:Category == with { read:%->SingleInteger; }
Candidate:Readable with { make:()->%; marker:SingleInteger; } == add {
    import from SingleInteger;
    make():% == 42@SingleInteger pretend %;
    read(x:%):SingleInteger == x pretend SingleInteger;
    marker:SingleInteger == 7;
}
x := make()$Candidate;
n:SingleInteger := read(x)$Candidate;
