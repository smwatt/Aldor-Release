#include "axllib"
define Marker(T:Type):Category == with { if (T has BasicType) then { probe: % -> %; } }
need(T:with {probe: % -> %;}):() == {};
#if TestErrorsToo
Empty:with {} == add {};
accept(T:Marker(Empty)):() == need(T);
#else
accept(T:Marker(Integer)):() == need(T);
#endif
