// B41.7a: symbolic host queries survive FOAM/AO; target width is orthogonal.
#include "axltop.h"
#include "foamscalarsem.h"
#include "buffer.h"
#include <cassert>
#include <cstdio>
int main(){
    using namespace aldor::scalar;
    osInit();dbInit();sxiInit();foamInit();
    unsigned checks=0;
    auto check=[&](bool b){assert(b);++checks;};
    check(unsigned(FoamHostEnv::Any)==0);check(unsigned(FoamHostEnv::FoamInterpreter)==1);
    check(unsigned(FoamHostEnv::C99)==2);check(unsigned(FoamHostEnv::CommonLisp)==3);check(unsigned(FoamHostEnv::Scheme)==4);
    check(foamMachineCarrier("HostEnvironment")==FOAM_Bits8);
    for(unsigned op=FOAM_BVal_HostEnvironment;op<=FOAM_BVal_HostUsesBdwGc;++op){
        FoamOpInfo info{};check(foamHostQuery(op));check(foamOpInfo(op,info));check(info.argumentCount()==0&&info.resultCount()==1);
        check(info.result(0).type==(op==FOAM_BVal_HostEnvironment?FOAM_Bits8:FOAM_Bool));
        for(auto target:{Target{},Target{64,64,true,64}}){auto e=evaluate(op,{},target);check(e.refusal!=Refusal::None&&e.count==0);}
        Foam f=foamNewEmpty(FOAM_BCall,1);f->foamBCall.op=op;
        Buffer b=Buffer::create();foamToBuffer(b,f);b.start();Foam copy=foamFrBuffer(b);
        check(foamEqual(f,copy));check(copy->foamBCall.op==op);foamFree(copy);b.free();foamFree(f);
    }
    std::printf("%u symbolic host checks passed\n",checks);
}
