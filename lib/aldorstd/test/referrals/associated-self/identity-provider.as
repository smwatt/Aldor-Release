#include "axllib"
define MemberContract(R:Type):Category == with { make:R->%; value:%->R; }
MemberValue(R:Type):MemberContract(R) == add {
    Rep == R;
    make(x:R):% == per x;
    value(x:%):R == rep x;
}
MemberFamily(R:Type):with { Member:MemberContract(R); } == add {
    Member:MemberContract(R) == MemberValue(R);
}
PlainFamily(R:Type):with { Member:Type; } == add { Member:Type == R; }
