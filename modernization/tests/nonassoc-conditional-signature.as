#include "aldor"
F(R:Type,P:Type,Q:Type,r:R,q:Q): with { yun: P -> (R,Q) } == add {
 if R has with { foo: % -> % } then {
  yun(a:P):(R,Q) == { (c,a) := normalize a; (c,charpYun a); }
  local charpYun(a:P):Q == q;
 } else { yun(a:P):(R,Q) == (r,q); }
 normalize(a:P):(R,P) == (r,a);
}
