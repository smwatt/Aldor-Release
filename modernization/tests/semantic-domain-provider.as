#include "axllib"
#library P41Leaf "leaf.ao"
import from P41Leaf;
inline from P41Leaf;
p4Add(T:Ring,x:T,y:T):T == {import from T;x+y;}
p4Mad(T:Ring,x:T,y:T,z:T):T == {import from T;x*y+z;}
p4Reduce(T:Ring,a:Array T,seed:T):T == {
  import from T,Array T,SingleInteger;
  s:T:=seed;for i:SingleInteger in 1..#a repeat s:=s+a.i;s;
}
P4Ops(T:Ring):with {
  plus:(T,T)->T; mad:(T,T,T)->T; reduce:(Array T,T)->T;
} == add {
  import from T,Array T,SingleInteger;
  inline from T;
  plus(x:T,y:T):T==x+y;
  mad(x:T,y:T,z:T):T==x*y+z;
  reduce(a:Array T,seed:T):T=={s:T:=seed;for i:SingleInteger in 1..#a repeat s:=s+a.i;s;}
}
P4Nested(T:Ring):with {step:(T,T,T)->T;}==add {
  inline from P4Ops(T);
  step(x:T,y:T,z:T):T==mad(x,y,z)$P4Ops(T);
}

-- Distinct instances share a representation, but not their operations or data.
define P41Tagged: Category == with { token: SingleInteger; }
P41Tag(n: SingleInteger): P41Tagged == add { token: SingleInteger == n; }
p41Two(T: P41Tagged, U: P41Tagged): SingleInteger == {
    import from SingleInteger;
    100 * token$T + token$U;
}
p41Swap(T: P41Tagged, U: P41Tagged): SingleInteger == {
    (T, U) := (U, T);
    p41Two(T, U);
}
p41Nested(T: Ring, x: T, y: T, z: T): T == p4Mad(T, x, y, z);
P41Wrap(T: Type): with { wrap: T -> %; take: % -> T; } == add {
    Rep == Record(item: T);
    import from Rep;
    wrap(x: T): % == per [x];
    take(x: %): T == rep(x).item;
}
p41Dependent(T: Type, U: with { take: % -> T; }, x: U): T == take(x)$U;
p41Recur(T: Ring, n: SingleInteger, x: T): T == {
    import from T, SingleInteger;
    if n = 0 then x else p41Recur(T, n - 1, x + x);
}
p41Even(T: Ring, n: SingleInteger, x: T): T == {
    import from T, SingleInteger;
    if n = 0 then x else p41Odd(T, n - 1, x + x);
}
p41Odd(T: Ring, n: SingleInteger, x: T): T == {
    import from T, SingleInteger;
    if n = 0 then x else p41Even(T, n - 1, x + x);
}
p41Conditional(T: BasicType, x: T): Boolean == {
    import from T;
    if T has Ring then { import from T; x + x = x + x; } else x = x;
}
p41Overload(T: Ring, x: T, y: T): T == { import from T; -x + (x - y); }
p41Selected(flag: Boolean): SingleInteger == {
    T: P41Tagged == if flag then P41Tag(11) else P41Tag(22);
    p41Two(T, T);
}
p41Captured(T: P41Tagged, U: P41Tagged): SingleInteger == {
    read(): SingleInteger == p41Two(T, U);
    T := U;
    read();
}
p41Cross(T: Ring, x: T, y: T): T == p41Leaf(T, x, y);
p41Across(T: P41Tagged, U: P41Tagged): SingleInteger == {
    import from SingleInteger;
    before: SingleInteger := p41LeafToken(T);
    (T, U) := (U, T);
    100 * before + p41LeafToken(T);
}
P41Method(S: Ring): with { step: (T: Ring, S, T, T) -> T; } == add {
    step(T: Ring, ignored: S, x: T, y: T): T == { import from T; x + y; }
}
P41StaticLeft: P41Tagged == add { token: SingleInteger == 11; }
P41StaticRight: P41Tagged == add { token: SingleInteger == 22; }
p41ConditionalCapture(T: P41Tagged, U: P41Tagged, flag: Boolean): SingleInteger == {
    read(): SingleInteger == p41Two(T, U);
    if flag then T := U;
    read();
}
p41Both(T: Ring, U: Ring, x: T, y: U): (T, U) == {
    import from T, U;
    (x + x, y + y);
}
p41Equal(T: BasicType, x: T, y: T): Boolean == { import from T; x = y; }
p41ImmutableCapture(T: Ring, x: T, y: T): T == {
    read(): T == { import from T; x + y; }
    read();
}
define P41Action: Category == with {
    make: SingleInteger -> %;
    observe: % -> SingleInteger;
}
P41ActionLeft: P41Action == add {
    Rep == SingleInteger;
    import from Rep;
    make(x: SingleInteger): % == per x;
    observe(x: %): SingleInteger == rep(x) + 11;
}
P41ActionRight: P41Action == add {
    Rep == SingleInteger;
    import from Rep;
    make(x: SingleInteger): % == per x;
    observe(x: %): SingleInteger == rep(x) + 22;
}
p41Observe(T: P41Action, x: T): SingleInteger == observe(x)$T;
p41RuntimeConstant(flag: Boolean): SingleInteger == {
    T: P41Action == if flag then P41ActionLeft else P41ActionRight;
    x: T := make(0)$T;
    p41Observe(T, x);
}
