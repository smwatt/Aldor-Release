-- Identical public client contract for the separately selected implementations.
#include "axllib"
#library Provider "integer-provider.ao"
import from Provider,MachineNew;
-- A compile-time type binding, not a run-time domain-valued forwarding alias.
#include "integer-provider.inc"
import from HostInteger;
inline from HostInteger;
inline from Provider;
import MachineNewHostOperations from Builtin;
import MachineNewScalarOperations from Builtin;
-- Resolve the selected implementation once. No arithmetic operation polls it.
providerReady: Bool == {
    if providerNative?() then Host__HasNativeIntegers()
    else if providerGmp?() then Host__HasGmpProvider()
    else true$MachineNew;
}
export { b7IntegerMake: IntW -> HostInteger;
         b7IntegerProviderReady: () -> Bool;
         b7IntegerAdd: (HostInteger,HostInteger) -> HostInteger;
         b7IntegerMul: (HostInteger,HostInteger) -> HostInteger; } to Foreign C;
#if B41ProviderManaged
-- The focused GMP handles have explicit release, unlike these managed values.
export { b7IntegerRepeatAdd: (NatW,HostInteger,HostInteger) -> HostInteger;
         b7IntegerRepeatMul: (NatW,HostInteger,HostInteger) -> HostInteger; } to Foreign C;
#endif
b7IntegerMake(x:IntW):HostInteger==fromIntW x;
b7IntegerAdd(a:HostInteger,b:HostInteger):HostInteger==a+b;
b7IntegerMul(a:HostInteger,b:HostInteger):HostInteger==a*b;
#if B41ProviderManaged
b7IntegerRepeatAdd(n:NatW,a:HostInteger,b:HostInteger):HostInteger=={
    r:=a;i:=NatW__Zero();
    while NatW__LT(i,n) pretend Bool repeat {
        r:=r+b;i:=NatW__Add(i,NatW__One());
    }
    r;
}
b7IntegerRepeatMul(n:NatW,a:HostInteger,b:HostInteger):HostInteger=={
    r:=a;i:=NatW__Zero();
    while NatW__LT(i,n) pretend Bool repeat {
        r:=r*b;i:=NatW__Add(i,NatW__One());
    }
    r;
}
#endif

b7IntegerProviderReady(): Bool == providerReady;
