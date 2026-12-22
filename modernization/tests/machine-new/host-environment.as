-- B41.7a: real public enum/capability API, separately compiled MachineNew.
#include "axllib"
import from MachineNew;
export { b7HostCode: () -> Bits8; b7Native: () -> Bool;
         b7Gmp: () -> Bool; b7Bdw: () -> Bool;
         b7HostEnum: () -> Bool; } to Foreign C;
b7HostCode(): Bits8 == hostEnvironmentCode(hostEnvironment());
b7Native(): Bool == hasNativeIntegers?();
b7Gmp(): Bool == hasGmpProvider?();
b7Bdw(): Bool == usesBdwGc?();
b7HostEnum(): Bool == {
    a:=hostAny; b:=hostFoamInterpreter;c:=hostC99;d:=hostCommonLisp;e:=hostScheme;
    (~(a=b)) /\ (~(b=c)) /\ (~(c=d)) /\ (~(d=e)) /\ (~(a=e));
}
