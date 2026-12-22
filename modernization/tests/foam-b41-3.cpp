// B41.3 — Constant Branch and Select Simplification, production-pass driver.
#include "axltop.h"
#include "compcfg.h"
#include "optfoam.h"
#include "inlutil.h"
#include "of_inlin.h"
#include "of_deadv.h"
#include "of_cfold.h"
#include "of_cfoldnew.h"
#include "of_peep.h"
#include "of_peepnew.h"
#include "of_jflow.h"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <chrono>
#include <ctime>
static void snapshot(Foam u,const std::string &name) {
    FILE *f=std::fopen(name.c_str(),"w");foamWrSExpr(f,u,0);std::fclose(f);
}
static void observer(const char *pass,Foam,void *) {std::printf("ENTER %s\n",pass);}
int main(int argc,char **argv) {
    if(argc!=5)return 2;
    osInit();dbInit();sxiInit();foamInit();dvInit();optSetInit();compCfgInit(std::getenv("ALDORROOT"));
    optSetOptimization(argv[4]);
    std::string mode=argv[1];bool modern=mode.find("new")!=std::string::npos;
    optSetOptimization(modern?"cfold-new":"no-cfold-new");
    bool newPeep=std::getenv("ALDOR_B41_4_PEEP_NEW")!=nullptr;
    optSetOptimization(newPeep?"peep-new":"no-peep-new");
    if(mode.find("once")!=std::string::npos) {
        for(const char *flag:{"cfold","ffold","peep","cprop","flow"})optSetOptimization(flag);
    }
    FILE *f=std::fopen(argv[2],"r");if(!f)return 2;Foam u=foamRdSExpr(f,nullptr,nullptr);std::fclose(f);
    if(!foamAudit(u))return 3;
    foamIter(u->foamUnit.defs,arg,{Foam p=(*arg)->foamDef.rhs;if(foamTag(p)==FOAM_Prog){
        foamOptInfo(p)=inlInfoNew(nullptr,p,nullptr,false);
        optSetPeepPending(p);optSetCPropPending(p);optSetCsePending(p);optSetJFlowPending(p);optSetDeadvPending(p);optSetCastPending(p);
    }});
    aldor::scalar::Target target=mode.find("unknown")!=std::string::npos?aldor::scalar::Target{}:aldor::scalar::Target{64,64,true};
    auto begin=std::clock();auto wall=std::chrono::steady_clock::now();auto allocated=stoBytesAlloc;
    if (mode == "late-new")
        u = optimizeFoamForC(u);
    else if(mode.find("pipeline")!=std::string::npos)u=optimizeFoam(u,observer,nullptr);
    else {
        if(mode.find("fold")!=std::string::npos) {
            if(modern)cfoldNewUnit(u,true,true,target);else cfoldUnit(u,true,true);
            snapshot(u,std::string(argv[3])+".fold.fm");
        }
        if(mode.find("peep")!=std::string::npos) {
#ifdef B41_3_CONTROLS
            u=newPeep?peepNewUnit(u,false,target):peepUnit(u,false,modern?&target:nullptr);
#else
            u=peepUnit(u,false);
#endif
            snapshot(u,std::string(argv[3])+".peep.fm");
        }
        if(mode.find("flow")!=std::string::npos)jflowUnit(u,1000);
    }
    std::printf("MEASURE %.9f %.9f %lu\n",double(std::clock()-begin)/CLOCKS_PER_SEC,std::chrono::duration<double>(std::chrono::steady_clock::now()-wall).count(),(unsigned long)(stoBytesAlloc-allocated));
    foamAuditSetAll();
    bool audit=foamAudit(u) && foamAuditAll(u,0xffff);
    std::printf("AUDIT %d\n",audit);snapshot(u,argv[3]);return audit?0:4;
}
