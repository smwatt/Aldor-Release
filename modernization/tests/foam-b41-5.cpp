// B41.5 — Compiler Scalar Transition. Production lowering/array/pass driver.
#include "axltop.h"
#include "compcfg.h"
#include "foamop.h"
#include "foamscalarsem.h"
#include "optfoam.h"
#include "of_emerg.h"
#include "of_comex.h"
#include "opttools.h"
#include "of_inlin.h"
#include "of_deadv.h"
#include "inlutil.h"
#include "gf_util.h"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <map>
static unsigned passed=0,failed=0;
static void check(bool ok) { if(ok)++passed; else ++failed; }
static Foam add() { return foamNew(FOAM_BCall,3,FOAM_BVal_SIntPlus,foamNewSInt(20),foamNewSInt(22)); }
static Foam inner(Foam f) { return foamTag(f)==FOAM_Cast ? f->foamCast.expr : f; }
static void unit() {
    using namespace aldor::scalar;
    for(unsigned w:{0u,16u,32u,64u}) {
        Target t{w,w,true}; Foam f=foamEmitScalarOps(add(),t); Foam g=inner(f); FoamOpInfo i{};
        bool modern=w==32 || w==64;
        check(foamIsNewBuiltin(g)==modern);
        if(modern) check(foamOpInfo(g->foamBCall.op,i) && std::string(i.name())=="Nat"+std::to_string(w)+"_Add" && foamTag(f)==FOAM_Cast && f->foamCast.type==FOAM_SInt);
        foamFree(f);
    }
    for(Target t: {Target{0,64,true},Target{32,64,true},Target{64,0,true}}) {
        Foam f=foamEmitScalarOps(add(),t);check(!foamIsNewBuiltin(inner(f)));foamFree(f);
    }
    for(unsigned w:{32u,64u}) {
        Foam f=foamNew(FOAM_BCall,3,FOAM_BVal_SIntPlus,foamNewPar(0),foamNewSInt(1));
        f=foamEmitScalarOps(f,{w,w,true});check(f->foamBCall.op==FOAM_BVal_SIntPlus);foamFree(f);
    }
    for (auto [legacy,modern] : {std::pair{FOAM_BVal_CharEQ,"Bits32_EQ"},
                                std::pair{FOAM_BVal_CharNE,"Bits32_NE"},
                                std::pair{FOAM_BVal_CharLT,"Nat32_LT"},
                                std::pair{FOAM_BVal_CharLE,"Nat32_LE"}}) {
        Foam f=foamEmitScalarOps(foamNew(FOAM_BCall,3,legacy,foamNewPar(0),foamNewPar(1)),{64,64,true});
        FoamOpInfo info{};check(foamTag(f)==FOAM_Cast && f->foamCast.type==FOAM_Bool &&
            foamOpInfo(inner(f)->foamBCall.op,info) && std::string(info.name())==modern);foamFree(f);
        f=foamEmitScalarOps(foamNew(FOAM_BCall,3,legacy,foamNewPar(0),foamNewPar(1)),{64,64,false});
        check(foamTag(f)==FOAM_BCall && f->foamBCall.op==legacy);foamFree(f);
    }
    // B41.6: source optimization must see the canonical hash intrinsic;
    // final lowering still uses modern arithmetic, subject to target facts.
    for (unsigned width : {0u,16u,32u,64u}) {
        Target target{width,width,true};
        Foam hash=foamNew(FOAM_BCall,3,FOAM_BVal_AldorHash32Combine,
                          foamNewPar(0),foamNewPar(1));
        Foam original=foamCopy(hash);
        hash=foamEmitScalarOps(hash,target,false);
        check(foamEqual(hash,original));
        hash=foamEmitScalarOps(hash,target,true);
        if(width==32 || width==64)
            check(foamTag(hash)==FOAM_Cast && hash->foamCast.type==FOAM_SInt &&
                  foamHasNewBuiltins(hash));
        else check(foamEqual(hash,original));
        foamFree(hash);foamFree(original);
    }
    for(unsigned n=0;n<256;++n) {
        Foam f=foamNew(FOAM_Char,1,n);auto e=convert(FOAM_Bits32,f,{64,64,true});Constant c;
        check(e.refusal==Refusal::None && e.count==1 && readConstant(e.results[0],c)==Refusal::None && c.bits.lo==n);
        if(e.count)foamFree(e.results[0]);check(convert(FOAM_Bits32,f,{64,64,false}).refusal==Refusal::NotAudited);foamFree(f);
    }
    for(auto [legacy,modern] : {std::pair{FOAM_BVal_SFloMin,"Flo32_MinNorm"},
                               std::pair{FOAM_BVal_DFloMin,"Flo64_MinNorm"},
                               std::pair{FOAM_BVal_SFlo0,"Flo32_Zero"},
                               std::pair{FOAM_BVal_DFlo1,"Flo64_One"}}) {
        Foam f=foamEmitScalarOps(foamNew(FOAM_BCall,1,legacy),{});FoamOpInfo info{};
        check(!foamIsNewBuiltin(f) && f->foamBCall.op==legacy && !foamOpFromName(modern,info.selector));foamFree(f);
    }
    optSetOptimization("scalar-emit");
    check(gen0IndexType()==FOAM_Bits32);
    for(int n:{0,1,42,2147483647}) {Foam f=gen0Index(n);Constant c;check(readConstant(f,c)==Refusal::None && c.carrier==FOAM_Bits32 && c.bits.lo==unsigned(n));foamFree(f);}
    Foam f=gen0IndexEqual(gen0Index(1),gen0Index(1));check(foamTag(f)==FOAM_Cast && f->foamCast.type==FOAM_Bool && foamBuiltinResultType(f->foamCast.expr)==FOAM_Bits1);foamFree(f);
    optSetOptimization("no-scalar-emit");check(gen0IndexType()==FOAM_SInt);f=gen0Index(42);check(foamTag(f)==FOAM_SInt && f->foamSInt.SIntData==42);foamFree(f);
    // B41.5a: compiler-private count carriers keep the runtime SInt boundary.
    optSetOptimization("scalar-emit");
    FoamTag countType = gen0RuntimeIndexType();
    check(countType == FOAM_Bits64);
    for (FoamTag type : {FOAM_Bits32, FOAM_Bits64, FOAM_SInt}) {
        Foam one = gen0Index(1, type);
        Foam previous = gen0IndexPrevious(foamCopy(one), type);
        Foam next = gen0IndexNext(foamCopy(one), type);
        auto eval = [&](Foam expr, unsigned expected) {
            auto result = evaluate(expr->foamBCall.op,
                {expr->foamBCall.argv, std::size_t(foamArgc(expr)-1)}, {64,64,true});
            Constant c;
            check(result.refusal == Refusal::None && result.count == 1 &&
                  readConstant(result.results[0],c,{64,64,true}) == Refusal::None && c.bits.lo == expected);
            for (Foam x : result.values()) foamFree(x);
        };
        eval(previous,0); eval(next,2);
        foamFree(previous); foamFree(next); foamFree(one);
        Foam boundary = gen0IndexAsSInt(gen0IndexFromSInt(foamNewPar(0), type), type);
        check(type == FOAM_SInt ? foamTag(boundary)==FOAM_Par :
              foamTag(boundary)==FOAM_Cast && boundary->foamCast.type==FOAM_SInt &&
              boundary->foamCast.expr->foamCast.type==type);
        foamFree(boundary);
    }
    for (FoamTag type : {FOAM_Bits1,FOAM_Bits2,FOAM_Bits4,FOAM_Bits8,FOAM_Bits16,FOAM_Bits32,FOAM_Bits64,FOAM_Bits128}) {
        Foam literal = materialize({type,foamc_make(1,0)});
        check(otIsMovableData(literal)); foamFree(literal);
    }
    f=foamNewPar(0);check(!otIsMovableData(f));foamFree(f);
    optSetOptimization("no-scalar-emit");
    // A fixed logical index does not acquire target-Word semantics.
    for(unsigned w:{1u,2u,4u,8u,16u,32u,64u,128u}) {
        FoamScalarType s;FoamScalarInfo i;check(foamScalarFromName("Bits"+std::to_string(w),s));check(foamScalarInfo(s,i,16)&&i.width==w&&!foamScalarUsesWord(s));
    }
    std::printf("B41.5 UNIT %u PASS %u FAIL\n",passed,failed);
}
static void count(Foam f,std::map<std::string,unsigned>&ops,unsigned&casts) {
    if(foamTag(f)==FOAM_BCall) {FoamOpInfo i{};if(foamOpInfo(f->foamBCall.op,i))++ops[i.name()];}
    if(foamTag(f)==FOAM_Cast)++casts;
    foamIter(f,a,count(*a,ops,casts));
}
static void inventory(unsigned width) {
    using namespace aldor::scalar;
    for(unsigned op=FOAM_BVAL_START;op<FOAM_BVAL_LIMIT;++op) {
        const auto &info=foamBValInfo(op);Foam f=foamNewEmpty(FOAM_BCall,info.argCount+1);f->foamBCall.op=op;
        for(int i=0;i<info.argCount;++i) {
            Foam arg;
            switch(info.argTypes[i]) {
            case FOAM_SInt:arg=foamNewSInt(i+2);break;
            case FOAM_HInt:arg=foamNew(FOAM_HInt,1,i+2);break;
            case FOAM_Byte:arg=foamNew(FOAM_Byte,1,i+2);break;
            case FOAM_Bool:arg=foamNewBool(i%2);break;
            case FOAM_Char:arg=foamNew(FOAM_Char,1,65+i);break;
            case FOAM_SFlo:arg=foamNewSFlo(i+1.25);break;
            case FOAM_DFlo:arg=foamNewDFlo(i+1.25);break;
            default:arg=foamNewNil();break; // Non-scalar sentinel: decision probe, not execution.
            }
            f->foamBCall.argv[i]=arg;
        }
        Foam result=foamEmitScalarOps(f,{width,width,width!=0});
        bool retained=foamTag(result)==FOAM_BCall && result->foamBCall.op==op;
        std::map<std::string,unsigned>ops;unsigned casts=0;count(result,ops,casts);
        std::printf("%u\t%s\t%s\t%u\t",op,info.str,retained?"retained":"lowered",casts);
        for(auto&[name,n]:ops)std::printf("%s:%u;",name.c_str(),n);
        std::printf("\n");foamFree(result);
    }
}

int main(int argc,char**argv) {
    osInit();dbInit();sxiInit();foamInit();dvInit();optSetInit();
    bool model = argc==4 && std::string(argv[1])=="count-model";
    if (model) { compCfgSetConfigFile(argv[2]); compCfgSetSysName("model"); }
    compCfgInit(std::getenv("ALDORROOT"));
    if (model) {
        optSetOptimization("scalar-emit");
        FoamTag expected = std::string(argv[3])=="Bits32" ? FOAM_Bits32 :
                           std::string(argv[3])=="Bits64" ? FOAM_Bits64 : FOAM_SInt;
        check(gen0RuntimeIndexType()==expected);
        check(gen0IndexType()==(expected==FOAM_SInt ? FOAM_SInt : FOAM_Bits32));
        std::printf("COUNT_MODEL %u PASS %u FAIL\n",passed,failed);
        return failed ? 1 : 0;
    }
    if(argc==2 && std::string(argv[1])=="unit"){unit();return failed?1:0;}
    if(argc==3 && std::string(argv[1])=="inventory"){inventory(unsigned(std::strtoul(argv[2],nullptr,10)));return 0;}
    if(argc!=8)return 2;
    optSetOptimization(argv[4]);optSetOptimization(std::string(argv[5])=="modern"?"scalar-emit":"no-scalar-emit");optSetOptimization(std::string(argv[6])=="new"?"cfold-new":"no-cfold-new");optSetOptimization(std::string(argv[7])=="new"?"peep-new":"no-peep-new");
    FILE*f=std::fopen(argv[2],"r");if(!f)return 2;Foam u=foamRdSExpr(f,nullptr,nullptr);std::fclose(f);if(!foamAudit(u))return 3;
    foamIter(u->foamUnit.defs,a,{Foam p=(*a)->foamDef.rhs;if(foamTag(p)==FOAM_Prog){foamOptInfo(p)=inlInfoNew(nullptr,p,nullptr,false);optSetCsePending(p);optSetPeepPending(p);optSetCPropPending(p);optSetJFlowPending(p);optSetDeadvPending(p);optSetCastPending(p);}});
    std::string mode=argv[1];
    if(mode=="emerg")emMergeUnit(u);
    else if(mode=="cse")cseUnit(u);
    else if(mode=="emit")u=foamEmitScalarOps(u);
    else if(mode=="pipeline")u=optimizeFoam(u,[](const char*s,Foam,void*){std::printf("ENTER %s\n",s);});
    else return 2;
    bool audited=foamAudit(u);std::printf("AUDIT %d\n",audited);std::map<std::string,unsigned>ops;unsigned casts=0;count(u,ops,casts);for(auto&[op,n]:ops)std::printf("OP %s %u\n",op.c_str(),n);std::printf("CASTS %u\n",casts);
    f=std::fopen(argv[3],"w");if(!f)return 2;foamWrSExpr(f,u,0);std::fclose(f);return audited?0:4;
}
