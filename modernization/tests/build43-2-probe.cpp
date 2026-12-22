// Build43.2: selected target facts and production folder/emission diagnostics.
#include "axltop.h"
#include "compcfg.h"
#include "foamscalarsem.h"
#include "foamop.h"
#include "optfoam.h"
#include "of_cfoldnew.h"
#include "of_deadv.h"
#include "of_inlin.h"
#include <cstdio>
#include <cstdlib>
#include <string>

static unsigned uses(Foam f,Foam needle) {
    unsigned n=f==needle;foamIter(f,arg,n+=uses(*arg,needle));return n;
}
static int emissionChecks() {
    unsigned passed=0,failed=0;
    auto check=[&](const char *name,bool ok) {
        std::printf("CHECK %s %s\n",ok?"PASS":"FAIL",name);ok?++passed:++failed;
    };
    auto round=[](Foam x){return foamNewCast(FOAM_Bits1,foamNewCast(FOAM_Bool,x));};
    aldor::scalar::Target target{64,64,true,64};
    FoamOp lt,band;foamOpEncode(4,6,0,19,lt);foamOpEncode(1,3,0,1,band);
    Foam left=foamNew(FOAM_CCall,2,FOAM_DFlo,foamNewPar(0));
    Foam right=foamNew(FOAM_CCall,2,FOAM_DFlo,foamNewPar(1));
    Foam predicate=foamNew(FOAM_BCall,3,lt,left,right);
    Foam original=foamNew(FOAM_BCall,2,FOAM_BVal_BoolNot,foamNewCast(FOAM_Bool,predicate));
    original->hdr.defnId=77;
    Foam result=foamEmitScalarOps(original,target);
    bool shape=foamTag(result)==FOAM_Cast && result->foamCast.type==FOAM_Bool;
    Foam bit=shape?result->foamCast.expr:nullptr;
    check("outer-logical-type",shape);
    check("not-kept",bit && foamIsNewBuiltin(bit) && foamOpFamily(FoamOp(foamArgv(bit)[0].data))==1 && foamOpWidth(FoamOp(foamArgv(bit)[0].data))==0 && foamOpOperation(FoamOp(foamArgv(bit)[0].data))==0);
    check("predicate-direct",bit && foamArgv(bit)[1].code==predicate);
    check("float-relation-not-inverted",FoamOp(foamArgv(predicate)[0].data)==lt);
    check("left-once",uses(result,left)==1);check("right-once",uses(result,right)==1);
    check("operand-order",predicate->foamBCall.argv[0]==left && predicate->foamBCall.argv[1]==right);
    check("outer-annotation",result->hdr.defnId==77);
    Foam snapshot=foamCopy(result);result=foamEmitScalarOps(result,target);
    check("idempotent",foamEqual(snapshot,result));foamFree(snapshot);foamFree(result);
    for(int value=0;value<2;++value) {
        Foam literal=foamNewEmpty(FOAM_Bits1,1);foamArgv(literal)[0].data=value;
        Foam output=foamEmitScalarOps(round(literal),target);
        check(value?"one-roundtrip":"zero-roundtrip",foamTag(output)==FOAM_Bits1 && foamArgv(output)[0].data==value);
        foamFree(output);
    }
    // A declaration, wider value, Word boundary or multiple-result operation
    // is not the single, canonical Bits1 producer used by this proof.
    for(int kind=0;kind<6;++kind) {
        Foam value;
        if(kind==0)value=foamNewPar(0);
        else if(kind==1)value=foamNewCast(FOAM_Word,foamNewPar(0));
        else if(kind==2)value=foamNew(FOAM_BCall,3,band,foamNewPar(0),foamNewPar(1));
        else if(kind==3)value=foamNew(FOAM_CCall,2,FOAM_Bool,foamNewPar(0));
        else if(kind==4)value=foamNew(FOAM_CCall,2,FOAM_Bits1,foamNewPar(0));
        else {value=foamNewEmpty(FOAM_Bits1,1);foamArgv(value)[0].data=2;}
        Foam f=round(value),saved=foamCopy(f);Foam output=foamEmitScalarOps(f,target);
        check((std::string("unproved-retained-")+std::to_string(kind)).c_str(),foamEqual(saved,output));
        foamFree(saved);foamFree(output);
    }
    for(auto destination:{FOAM_Bits8,FOAM_Bits32,FOAM_Bits128}) {
        Foam output=foamEmitScalarOps(foamNewCast(destination,foamNewSInt(-1)),target);
        aldor::scalar::Constant value;
        check((std::string("final-literal-")+foamStr(destination)).c_str(),aldor::scalar::readConstant(output,value,target)==aldor::scalar::Refusal::None &&
              value.bits.lo==(destination==FOAM_Bits8?255u:destination==FOAM_Bits32?UINT64_C(0xffffffff):UINT64_MAX) && value.bits.hi==0);
        foamFree(output);
    }
    for(auto source:{FOAM_Word,FOAM_SFlo}) {
        Foam value=source==FOAM_Word?foamNew(FOAM_Word,1,0):foamNew(FOAM_SFlo,1,0);
        Foam input=foamNewCast(FOAM_Bits32,value),snapshot=foamCopy(input);
        Foam output=foamEmitScalarOps(input,target);
        check(source==FOAM_Word?"Word-boundary-retained":"floating-boundary-retained",foamEqual(snapshot,output));
        foamFree(snapshot);foamFree(output);
    }
    Foam unknown=foamNewCast(FOAM_Bits32,foamNewSInt(7)),saved=foamCopy(unknown);
    Foam output=foamEmitScalarOps(unknown,aldor::scalar::Target{});
    check("unknown-literal-transport-retained",foamEqual(saved,output));foamFree(saved);foamFree(output);
    std::printf("EMISSION CHECKS %u PASS %u FAIL\n",passed,failed);
    return failed?1:0;
}

int main(int argc,char **argv) {
    bool unitMode=argc==2 && std::string(argv[1])=="--unit";
    if(!unitMode && argc<5)return 2;
    osInit();dbInit();sxiInit();foamInit();optSetInit();dvInit();
    if(unitMode)return emissionChecks();
    compCfgSetSysName(argv[1]);
    if(argc>6)compCfgSetConfigFile(argv[6]);
    compCfgInit(std::getenv("ALDORROOT"));
    std::printf("SYSTEM %s\nNATIVE %s\n",compCfgGetSysName(),CONFIGSYS);
    for(auto key:{"foam-word-bits","foam-sint-bits","foam-float-bits","foam-char-ascii","fortran-cmplx-fns","fortran-name-scheme","cc-name","cc-opts"}) {
        MutString raw=compCfgLookupString(key);
        std::printf("PROFILE %s %s\n",key,raw?raw:"unknown");if(raw)strFree(raw);
    }
    for (auto key : {"foam-pointer-bits", "foam-box-bits", "foam-box-representation"}) {
        MutString raw = compCfgLookupTargetString(key);
        std::printf("CAPABILITY %s %s\n", key, raw ? raw : "unknown");
        if (raw) strFree(raw);
    }
    auto target=optScalarTarget();
    std::printf("TARGET %u %u %u %u\n",target.wordWidth,target.sintWidth,target.floatWidth,target.asciiCharacters);
    FILE *in=std::fopen(argv[2],"r");if(!in)return 2;
    Foam unit=foamRdSExpr(in,nullptr,nullptr);std::fclose(in);if(!foamAudit(unit))return 3;
    foamIter(unit->foamUnit.defs,arg,{
        Foam p=(*arg)->foamDef.rhs;
        if(foamTag(p)==FOAM_Prog) {
            foamOptInfo(p)=inlInfoNew(nullptr,p,nullptr,false);
            optSetPeepPending(p);optSetCPropPending(p);optSetJFlowPending(p);
            optSetDeadvPending(p);optSetCastPending(p);
        }
    });
    optSetOptimization(argc>5?argv[5]:"3");
    std::string mode=argv[4];CfoldNewStats stats{};
    if(mode=="fold")cfoldNewUnit(unit,true,true,target,&stats);
    else if(mode=="emit")unit=foamEmitScalarOps(unit,target);
    else if(mode=="pipeline")unit=optimizeFoam(unit);
    else if(mode=="historical") {
        optSetOptimization("no-scalar-emit");optSetOptimization("no-cfold-new");optSetOptimization("no-peep-new");
        unit=optimizeFoam(unit);
    }
    else return 2;
    std::printf("STATS %zu %zu %zu\n",stats.attempted,stats.folded,stats.castsRemoved);
    for(unsigned i=0;i<stats.refused.size();++i)
        if(stats.refused[i])std::printf("REFUSE %s %zu\n",aldor::scalar::refusalName(aldor::scalar::Refusal(i)),stats.refused[i]);
    bool audited=foamAudit(unit);std::printf("AUDIT %d\n",audited);
    FILE *out=std::fopen(argv[3],"w");if(!out)return 2;foamWrSExpr(out,unit,0);std::fclose(out);
    return audited?0:4;
}
