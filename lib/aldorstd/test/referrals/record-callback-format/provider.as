#include "axllib"
local relay(T:Type,W:Type,copy:T->W,value:W->T,put:(W,T)->()):
    (T,T)->(T,T) == (x:T,y:T):(T,T) +-> {
        a := copy x; b := copy y;
        put(a,value b); put(b,x);
        (value a,value b);
    }
factory(T:Type):(T,T)->(T,T) == {
    W == Record(value:T);
    import from W;
    copy(x:T):W == [x];
    value(w:W):T == w.value;
    put(w:W,x:T):()=={w.value:=x;}
    relay(T,W,copy,value,put);
}
