// B41.2 production-pass differential driver. No alternate compiler pipeline.
#include "axltop.h"
#include "foamop.h"
#include "optfoam.h"
#include "of_inlin.h"
#include "inlutil.h"
#include "of_deadv.h"
#include "of_cfold.h"
#include "of_cfoldnew.h"
#include "compcfg.h"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <chrono>
#include <ctime>
int main(int argc,char **argv)
{
    if(argc<4)return 2;
    osInit();dbInit();sxiInit();foamInit();optSetInit();dvInit();
    compCfgInit(std::getenv("ALDORROOT"));optSetOptimization("3");
    // Isolate the folder comparison from Build 42's other new defaults.
    optSetOptimization("no-scalar-emit");optSetOptimization("no-peep-new");
    FILE *in=std::fopen(argv[2],"r");if(!in)return 2;
    Foam unit=foamRdSExpr(in,nullptr,nullptr);std::fclose(in);if(!foamAudit(unit))return 3;
    foamIter(unit->foamUnit.defs,arg,{auto f=(*arg)->foamDef.rhs;if(foamTag(f)==FOAM_Prog) {
        foamOptInfo(f)=inlInfoNew(nullptr,f,nullptr,false);optSetPeepPending(f);optSetCPropPending(f);optSetJFlowPending(f);optSetDeadvPending(f);optSetCastPending(f);
    }});
    std::printf("BEFORE %lu\n",(unsigned long)foamNodeCount(unit));
    auto clockBegin=std::clock();auto wallBegin=std::chrono::steady_clock::now();auto bytesBegin=stoBytesAlloc;
    std::string mode=argv[1];CfoldNewStats stats{};bool promoted=false;
    if(mode=="old")promoted=cfoldUnit(unit,true,true);
    else if(mode=="new" || mode=="unknown" || mode=="no-float" || mode=="float-only")
        promoted=cfoldNewUnit(unit,mode!="float-only",mode!="no-float",mode=="unknown"?aldor::scalar::Target{}:aldor::scalar::Target{64,64,true},&stats);
    else if(mode=="pipeline-old" || mode=="pipeline-new") {
        optSetOptimization(mode=="pipeline-new"?"cfold-new":"no-cfold-new");
        unit=optimizeFoam(unit,[](const char *pass,Foam,void *){std::printf("ENTER %s\n",pass);},nullptr);
    }
    else if(mode=="options") {
        bool ok=optIsNewConstantFolderWanted();optSetOptimization("all");ok &= optIsNewConstantFolderWanted();
        optSetOptimization("cfold-new");optSetOptimization("0");ok &= optIsNewConstantFolderWanted();
        optSetOptimization("all");ok &= optIsNewConstantFolderWanted();optSetOptimization("no-cfold-new");ok &= !optIsNewConstantFolderWanted();
        std::printf("OPTIONS %d\n",ok);if(!ok)return 5;
    }
    else return 2;
    auto wallEnd=std::chrono::steady_clock::now();
    std::printf("MEASURE %.9f %.9f %lu\n",double(std::clock()-clockBegin)/CLOCKS_PER_SEC,std::chrono::duration<double>(wallEnd-wallBegin).count(),(unsigned long)(stoBytesAlloc-bytesBegin));
    bool audited=foamAudit(unit);std::printf("AUDIT %d\nPROMOTED %d\nSTATS %zu %zu %zu %zu %zu\n",audited,promoted,stats.visited,stats.attempted,stats.folded,stats.castsRemoved,stats.promoted);
    for(unsigned i=0;i<stats.refused.size();++i)if(stats.refused[i])std::printf("REFUSE %s %zu\n",aldor::scalar::refusalName(aldor::scalar::Refusal(i)),stats.refused[i]);
    FILE *out=std::fopen(argv[3],"w");if(!out)return 2;foamWrSExpr(out,unit,0);std::fclose(out);
    return audited?0:4;
}
