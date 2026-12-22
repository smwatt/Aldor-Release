// Direct NonAssoc production-pass and structural property checks.
#include "axltop.h"
#include "foamop.h"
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
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <map>
#include <vector>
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
    printf("PASS %s %zu\n",pass,size_t(countTag(u,FOAM_NonAssoc)));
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
    if(argc!=4 && argc!=5 && argc!=2 && argc!=3)return 2;
    osInit();dbInit();sxiInit();foamInit();optSetInit();
    // Historical-pass retention/reference witness; independent of compiler defaults.
    optSetOptimization("no-scalar-emit");optSetOptimization("no-cfold-new");optSetOptimization("no-peep-new");dvInit();
    if(argc==3 && !strcmp(argv[1],"float-text")) {
        FILE *file=tmpfile();if(!file)return 2;
        fprintf(file,"(DFlo %s)\n",argv[2]);rewind(file);
        Foam f=foamRdSExpr(file,nullptr,nullptr);fclose(file);
        if(foamTag(f)!=FOAM_DFlo)return 3;
        std::uint64_t bits=0;DFloat value=foamToDFlo(f);
        static_assert(sizeof(bits)==sizeof(value));std::memcpy(&bits,&value,sizeof(bits));
        printf("FLOAT_BITS %016llx\n",static_cast<unsigned long long>(bits));foamFree(f);return 0;
    }
    if(argc==2 && !strcmp(argv[1],"properties")) {
        unsigned checks=0;
        auto check=[&](bool ok,const char *name) {printf("PROPERTY %d %s\n",ok,name);if(!ok)exit(1);++checks;};
        std::vector<Foam> literals={foamNewNil(),foamNewChar('a'),foamNewBool(true),
                foamNewByte(255),foamNewHInt(-19),foamNewSInt(42),foamNewSFlo(-0.0f),
                foamNewDFlo(-0.0),foamNewBInt(bintNew(42)),foamNew(FOAM_Word,1,AInt(42))};
        for(unsigned log=0;log<8;++log) {
                unsigned width=1u<<log;
                Foam literal=foamNewEmpty(FoamTag(FOAM_Bits1+log),width<8?1:width/8);
                for(int i=0;i<foamArgc(literal);++i)foamArgv(literal)[i].data=0;
                literals.push_back(literal);
        }
        for(Foam child : literals) {
                Foam barrier=foamNewNonAssoc(child),copy=foamCopy(barrier);
                check(foamTag(barrier)==FOAM_NonAssoc,"construction");
                check(foamArgc(barrier)==1,"one-operand");
                check(foamEqual(barrier,copy),"copy-equality");
                check(foamHash(barrier)==foamHash(copy),"copy-hash");
                check(!foamEqual(barrier,child),"structural-boundary");
                check(foamExprType(barrier,nullptr,nullptr,nullptr,nullptr,nullptr)==foamTag(child),"identity-type");
                check(!foamHasSideEffect(barrier),"literal-effects");
                check(foamIsData(barrier),"immediate-export-data");
                foamFree(barrier);foamFree(copy);
        }
        Foam castNil=foamNewCast(FOAM_Word,
                foamNewNonAssoc(foamNewCast(FOAM_Ptr,foamNewNil())));
        Foam castNilCopy=foamCopy(castNil);
        check(foamIsData(castNil),"protected-cast-nil-export-data");
        check(foamEqual(castNil,castNilCopy),"data-classification-keeps-boundary");
        foamFree(castNil);foamFree(castNilCopy);
        Foam reference=foamNewNonAssoc(foamNewLoc(0));
        check(!foamIsData(reference),"protected-reference-is-not-immediate");
        foamFree(reference);
        Foam arithmetic=foamNewNonAssoc(foamNew(FOAM_BCall,3,FOAM_BVal_SIntPlus,
                foamNewSInt(1),foamNewSInt(2)));
        check(!foamIsData(arithmetic),"protected-computation-is-not-immediate");
        foamFree(arithmetic);
        Foam effect=foamNewSet(foamNewLoc(0),foamNewSInt(4));
        Foam barrier=foamNewNonAssoc(effect);
        check(foamHasSideEffect(barrier)==foamHasSideEffect(effect),"identity-effects");
        foamFree(barrier);
        Foam formatted=foamNewMFmt(5,foamNew(FOAM_Values,2,foamNewSInt(1),foamNewSInt(2)));
        barrier=foamNewNonAssoc(formatted);AInt before=-2,after=-3;
        auto bt=foamExprType(formatted,nullptr,nullptr,nullptr,nullptr,&before);
        auto at=foamExprType(barrier,nullptr,nullptr,nullptr,nullptr,&after);
        check(bt==at && before==after && after==5,"identity-multiple-format");
        foamFree(barrier);
        printf("PROPERTIES %u\n",checks);return 0;
    }
    if(argc!=4 && argc!=5)return 2;
    optSetOptimization(argc==5?argv[4]:"3");
    FILE *in=fopen(argv[2],"r");if(!in)return 2;
    Foam u=foamRdSExpr(in,nullptr,nullptr);fclose(in);
    if(!foamAudit(u))return 3;
    auto before=selectors(u);
    unsigned barriersBefore=countTag(u,FOAM_NonAssoc);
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
    printf("BARRIERS %u %u\n",barriersBefore,countTag(u,FOAM_NonAssoc));
    printf("CALLS %u %u\n",callsBefore,countTag(u,FOAM_OCall)+countTag(u,FOAM_CCall));
    for(int i=0;i<foamArgc(u->foamUnit.defs);++i) {
        Foam def=u->foamUnit.defs->foamDDef.argv[i];
        if(foamTag(def->foamDef.rhs)==FOAM_Prog)
            printf("PROG_COST %d %ld\n",i,(long)def->foamDef.rhs->foamProg.size);
    }
    for(auto p:after)before.try_emplace(p.first,0);
    for(auto p:before)printf("SELECTOR %u %u %u\n",p.first,p.second,after[p.first]);
    fprintf(stderr,"LEAVE %s\n",argv[1]);
    return audited?0:4;
}
