// Direct production-pass driver: bypassing optimizeFoam cannot certify these tests.
#include "axltop.h"
#include "compcfg.h"
#include "foamop.h"
#include "foam-scalar-literals.hpp"
#include "optfoam.h"
#include "of_inlin.h"
#include "inlutil.h"
#include "of_deadv.h"
#include "of_deada.h"
#include "of_cprop.h"
#include "of_cfold.h"
#include "of_comex.h"
#include "of_peep.h"
#include "of_retyp.h"
#include "of_hfold.h"
#include "of_rrfmt.h"
#include "of_emerg.h"
#include "of_env.h"
#include "of_jflow.h"
#include "of_util.h"
#include "of_selftail.h"
#include "of_killp.h"
#include <cstdio>
#include <cstring>
#include <map>
#include <string>

static std::map<unsigned,unsigned> selectors(Foam f) {
    std::map<unsigned,unsigned> n;
    if(foamIsNewBuiltin(f)) ++n[unsigned(foamArgv(f)[0].data)];
    foamIter(f,a,{auto sub=selectors(*a);for(auto p:sub)n[p.first]+=p.second;});
    return n;
}
static unsigned countTag(Foam f,FoamTag tag) {
    unsigned n=foamTag(f)==tag;foamIter(f,a,n+=countTag(*a,tag));return n;
}
static void entered(const char *pass,Foam u,void *) {
    printf("PASS %s %zu\n",pass,selectors(u).size());
}
static void setup(Foam u) {
    for(int i=0;i<foamArgc(u->foamUnit.defs);++i) {
        Foam f=u->foamUnit.defs->foamDDef.argv[i]->foamDef.rhs;
        if(foamTag(f)!=FOAM_Prog)continue;
        foamOptInfo(f)=inlInfoNew(nullptr,f,nullptr,false);
        optSetPeepPending(f);optSetCPropPending(f);optSetCsePending(f);
        optSetJFlowPending(f);optSetDeadvPending(f);optSetCastPending(f);
    }
}
int main(int argc,char **argv) {
    if(argc!=4 && argc!=5 && argc!=2)return 2;
    osInit();dbInit();sxiInit();foamInit();optSetInit();
    // Historical-pass retention/reference witness; independent of compiler defaults.
    optSetOptimization("no-scalar-emit");optSetOptimization("no-cfold-new");optSetOptimization("no-peep-new");dvInit();compCfgInit(std::getenv("ALDORROOT"));
    compCfgInit(std::getenv("ALDORROOT"));
    if(argc==2 && !strcmp(argv[1],"metadata")) {
        for(unsigned op=2048;op<65536;++op) {
            FoamOpInfo info{};if(!foamOpInfo(op,info))continue;
            Foam f=foamNewEmpty(FOAM_BCall,int(info.argumentCount()+1));
            foamArgv(f)[0].data=op;
            // A metadata query still receives well-formed FOAM. In particular,
            // an identified chain requires a literal ChainId; the old null
            // operand skeleton crashed validation before publishing any rows.
            for(unsigned a=0;a<info.argumentCount();++a)
                f->foamBCall.argv[a]=scalarZero(info.argument(a).type);
            bool expectedEvaluation=info.hasSideEffects() || info.exceptions()!=FoamOpException::CannotRaise;
            for(auto backend : {FoamOpBackend::C99,FoamOpBackend::Interpreter,
                                FoamOpBackend::CommonLisp,FoamOpBackend::Scheme})
                expectedEvaluation |= !foamOpExecutable(info.support(backend));
            bool ok=foamBuiltinMustEvaluate(f)==expectedEvaluation &&
                foamBuiltinResultType(f)==(info.resultCount()==1?info.result(0).type:FOAM_NOp);
            printf("META %u %d %s",op,ok,info.name());
            for(unsigned a=0;a<info.argumentCount();++a)printf(" %s",foamStr(info.argument(a).type));
            printf(" ->");
            for(unsigned r=0;r<info.resultCount();++r)printf(" %s",foamStr(info.result(r).type));
            puts("");printf("SUPPORT %u %d\n",op,foamOpExecutable(info.support(FoamOpBackend::C99)));foamFree(f);
        }
        return 0;
    }
    if(argc!=4 && argc!=5)return 2;
    optSetOptimization(argc==5?argv[4]:"3");
    FILE *in=fopen(argv[2],"r");if(!in)return 2;
    Foam u=foamRdSExpr(in,nullptr,nullptr);fclose(in);
    if(!foamAudit(u))return 3;
    auto before=selectors(u);
    unsigned callsBefore=countTag(u,FOAM_OCall)+countTag(u,FOAM_CCall);
    setup(u);
    std::string pass=argv[1];
    fprintf(stderr,"ENTER %s scalars=%zu\n",argv[1],before.size());
    if(pass=="deadv")dvElim(u);
    else if(pass=="inline")inlineUnit(u,true,10000,true);
    else if(pass=="cfold")cfoldUnit(u,true,true);
    else if(pass=="cprop")cpropUnit(u,true);
    else if(pass=="peep")u=peepUnit(u,true);
    else if(pass=="retype")retypeUnit(u);
    else if(pass=="cse")cseUnit(u);
    else if(pass=="deada")deadAssign(u);
    else if(pass=="hfold")hfoldUnit(u);
    else if(pass=="rrfmt")rrUnitEmerge(u);
    else if(pass=="emerg")emMergeUnit(u);
    else if(pass=="env")oeUnit(u);
    else if(pass=="jflow")jflowUnit(u,1000);
    else if(pass=="patch")fpPatchUnit(u);
    else if(pass=="summary")inuUnitInfoRefresh(u);
    else if(pass=="selftail")selfTailUnit(u);
    else if(pass=="killp") {
        for(int i=0;i<foamArgc(u->foamUnit.defs);++i) {
            Foam f=u->foamUnit.defs->foamDDef.argv[i]->foamDef.rhs;
            if(foamTag(f)==FOAM_Prog)killProgPointers(f);
        }
    }
    else if(pass=="pipeline")u=optimizeFoam(u,entered,nullptr);
    else return 2;
    bool audited=foamAudit(u);auto after=selectors(u);
    FILE *out=fopen(argv[3],"w");if(!out)return 2;
    foamWrSExpr(out,u,0);fclose(out);
    printf("AUDIT %d\n",audited);
    printf("CANONICAL %d\n",countTag(u,FOAM_ScalarOp)==0 && countTag(u,FOAM_BitsOp)==0);
    printf("CALLS %u %u\n",callsBefore,countTag(u,FOAM_OCall)+countTag(u,FOAM_CCall));
    for(auto p:after)before.try_emplace(p.first,0);
    for(auto p:before)printf("SELECTOR %u %u %u %u\n",p.first,p.second,after[p.first],foamChainBase(p.first));
    fprintf(stderr,"LEAVE %s\n",argv[1]);
    return audited?0:4;
}
