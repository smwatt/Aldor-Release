-- Concrete domain-valued DataType in a second domain's map signature.
#include "axllib"
import from Boolean;
verifyProbe(ok:Boolean):()=={if not ok then error "AS2.1 capability control mismatch";}
Count:DataType with {unit:()->%;} == add {
    Rep==Nat64$MachineNew;
    import {Nat64__One:()->Rep;} from Builtin;
    unit():%==per Nat64__One();
}
Value:DataType with {shift:(%,Count)->%; full:()->%; expected:()->%; equal?:(%,%)->Boolean;}==add {
    Rep==Bits128$MachineNew;
    import {Bits128__ShL:(Rep,Nat64$MachineNew)->Rep;
      Bits128__Ones:()->Rep; Bits128__Not:Rep->Rep;
      Bits1__Ones:()->Bits1$MachineNew;
      Convert128__ZeroExtend1:Bits1$MachineNew->Rep;
      Bits128__EQ:(Rep,Rep)->Bits1$MachineNew;
    } from Builtin;
    full():%==per Bits128__Ones();
    expected():%==per Bits128__Not(Convert128__ZeroExtend1(Bits1__Ones()));
    equal?(x:%,y:%):Boolean==Bits128__EQ(rep x,rep y)pretend Boolean;
    shift(x:%,n:Count):%==per Bits128__ShL(rep x,n pretend Nat64$MachineNew);
}
-- Instantiate a concrete cross-domain call without erasing either DataType.
import from Value,Count;
verifyProbe(equal?(shift(full(),unit()),expected()));
print<<"PASS cross scalar"<<newline;
