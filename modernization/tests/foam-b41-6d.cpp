// B41.6d — Symbolic representation and independently configured W types.
#include "foamscalar.h"
#include <cstdio>
#include <cstdlib>
int main() {
    unsigned n=0;
    auto check=[&](bool b) {if(!b) std::abort();++n;};
    check(foamMachineCarrier("Bool")==FOAM_Bool);
    check(foamScalarUsesWord(foamScalarBoolType));
    check(foamMachineCarrier("Word")==FOAM_Word);
    check(foamMachineCarrier("Box")==FOAM_Box);
    for(unsigned w:{16,32,64,128}) {
        check(foamMachineCarrier("IntW",w)==foamMachineCarrier("Int"+std::to_string(w)));
        check(foamMachineCarrier("NatW",w)==foamMachineCarrier("Nat"+std::to_string(w)));
    }
    check(foamMachineCarrier("IntW")==FOAM_LIMIT);
    check(foamMachineCarrier("NatW")==FOAM_LIMIT);
    check(foamMachineCarrier("FloW",64)==FOAM_LIMIT);
    check(foamMachineCarrier("FloW",16,32)==FOAM_SFlo);
    check(foamMachineCarrier("FloW",32,64)==FOAM_DFlo);
    check(foamMachineCarrier("FloW",64,128)==FOAM_Bits128);
    check(foamMachineCarrier("Word64",64)==FOAM_LIMIT);
    for(unsigned w:{1,2,4,8,16,32,64,128}) {
        auto name="Bits"+std::to_string(w);
        check(foamMachineCarrier(name,16)==foamMachineCarrier(name,64));
        check(foamFixedBitWidth(foamMachineCarrier(name))==int(w));
        check(foamMachineCarrier(name)!=FOAM_Word);
    }
    check(foamMachineCarrier("Pair")==FOAM_Box);
    check(foamMachineCarrier("Het")==FOAM_RRec);
    check(foamMachineCarrier("Gar")==FOAM_TR);
    check(foamMachineCarrier("Arr")==FOAM_Arr);
    std::printf("%u\n",n);
}
