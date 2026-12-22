// B41.7b — Immediate Arithmetic, Whole-FOAM Completion and Final Switch-Readiness Acceptance.
// Type validity and operation validity are independent contracts.
#include "axltop.h"
#include "foamop.h"
#include "foamc_fint.hpp"
#include <cstdio>
#include <cstdlib>
#include <string>
static unsigned checks, removed;
static void check(bool ok,const std::string &what) {
    if(!ok) { std::fprintf(stderr,"narrow vocabulary: %s\n",what.c_str());std::exit(1); }
    ++checks;
}
static void invalid(unsigned family,unsigned width,unsigned mode,unsigned operation,const char *name) {
    FoamOp code=0;FoamOpInfo info{};
    const std::string spelling=std::string(family==2?"Int":"Nat")+std::to_string(1u<<width)+"_"+name+(mode?"Sat":"");
    check(foamOpEncode(family,width,mode,operation,code),spelling+" wire fields remain encodable");
    check(code==((family<<11)|(width<<8)|(mode<<6)|operation),spelling+" encoding unchanged");
    check(!foamScalarOpDescriptor(code),spelling+" has no descriptor");
    check(!foamOpInfo(code,info),spelling+" cannot resolve numeric selector");
    FoamOp decoded=0;
    check(!foamOpFromName(spelling,decoded),spelling+" cannot resolve canonical name");
    ++removed;
}
int main() {
    osInit();dbInit();sxiInit();foamInit();
    // Eight valid signed/unsigned type views survive, with their exact widths.
    for(unsigned family:{2u,3u}) for(unsigned width=0;width<4;++width) {
        std::string name=std::string(family==2?"Int":"Nat")+std::to_string(1u<<width);
        FoamScalarType type{};FoamScalarInfo scalar{};
        check(foamScalarFromName(name,type)&&foamScalarInfo(type,scalar),name+" remains a type");
        check(type.code==family*8+width&&scalar.width==(1u<<width),name+" retains identity/width");
        check(foamFixedBitWidth(scalar.carrier)==scalar.width,name+" retains fixed-Bits carrier");
        for(unsigned operation:{16u,17u,18u,19u,20u,21u,22u,24u,29u,30u}) {
            FoamOp code;FoamOpInfo info{};foamOpEncode(family,width,0,operation,code);
            check(foamOpInfo(code,info),name+" permitted operation "+std::to_string(operation));
            for(auto backend:{FoamOpBackend::C99,FoamOpBackend::Interpreter,FoamOpBackend::CommonLisp,FoamOpBackend::Scheme})
                check(info.support(backend)==FoamOpSupport::Implemented,name+" permitted backend");
        }
        if(family==2) for(unsigned operation:{25u,26u}) {
            FoamOp code;FoamOpInfo info{};foamOpEncode(family,width,0,operation,code);
            check(foamOpInfo(code,info),name+" signed predicate");
        }
        // Signed -1 < 0 and unsigned 0 < max: actual evaluator, not only names.
        FoamOp lt;foamOpEncode(family,width,0,19,lt);
        foamc_value args[2]{};foamc_result result{};
        args[0].bits=foamc_make(family==2?((UINT64_C(1)<<(1u<<width))-1):0,0);
        args[1].bits=foamc_make(family==2?0:((UINT64_C(1)<<(1u<<width))-1),0);
        check(foamcScalarEvaluate(lt,args,result)==FOAMC_OK&&result.count==1&&result.values[0].bits.lo==1,name+" executes comparison");
        for(unsigned op:{2u+width,10u+width,26u+width,34u+width,42u+width}) {
            FoamOp conversion;FoamOpInfo info{};foamOpEncode(8,6,0,op,conversion);
            check(foamOpInfo(conversion,info),name+" permitted widening/conversion");
        }
    }
    // The exact40 previously registered invalid combinations, without renumbering.
    for(unsigned family:{2u,3u}) for(unsigned width=0;width<4;++width) {
        invalid(family,width,0,8,"Min");invalid(family,width,0,9,"Max");
        if(width!=3)continue;
        for(auto entry:{std::pair{0u,"Add"},{1u,"Sub"},{2u,"Mul"},{3u,"Div"},{10u,"Quo"},{11u,"Rem"},{12u,"Mod"}})
            invalid(family,width,0,entry.first,entry.second);
        if(family==2) {invalid(family,width,0,4,"Neg");invalid(family,width,0,5,"Abs");}
        for(auto entry:{std::pair{0u,"Add"},{1u,"Sub"},{2u,"Mul"}})
            invalid(family,width,1,entry.first,entry.second);
        if(family==2) {invalid(family,width,1,4,"Neg");invalid(family,width,1,5,"Abs");}
    }
    check(removed==40,"exactly40 invalid descriptors removed");
    std::printf("%u narrow type/operation checks passed; %u invalid selectors rejected\n",checks,removed);
}
