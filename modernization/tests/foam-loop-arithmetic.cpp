// Focused direct-pass driver; the Python gate also exercises normal compilation.
// Copyright (C) 2026 Stephen M. Watt. Apache-2.0; see legal/LICENSE.
#include "axltop.h"
#include "compcfg.h"
#include "of_unroll.h"
#include "of_coalesce.h"
#include "of_peepnew.h"
#include "of_schedule.h"
#include "inlutil.h"
#include "of_inlin.h"
#include "optfoam.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>

int main(int argc,char **argv) {
        if (argc!=5) return 2;
        osInit(); dbInit(); sxiInit(); foamInit(); optSetInit();
        compCfgInit(std::getenv("ALDORROOT"));
        FILE *input=fopen(argv[2],"r"); if (!input) return 2;
        Foam unit=foamRdSExpr(input,nullptr,nullptr); fclose(input);
        if (!foamAudit(unit)) return 3;
        Foam definitions=unit->foamUnit.defs;
        for (int i=0;i<foamArgc(definitions);++i) {
                Foam p=definitions->foamDDef.argv[i]->foamDef.rhs;
                if (foamTag(p)==FOAM_Prog)
                        foamOptInfo(p)=inlInfoNew(nullptr,p,nullptr,false);
        }
        bool changed=false;
        if (!strcmp(argv[1],"wide")) {
                for (int i=0;i<foamArgc(definitions);++i) {
                        Foam p=definitions->foamDDef.argv[i]->foamDef.rhs;
                        if (foamTag(p)==FOAM_Prog) optSetPeepPending(p);
                }
                PeepNewStats stats;
                peepNewUnit(unit,false,optScalarTarget(),&stats);
                changed=stats.rewritten!=0;
        }
        else if ((!strcmp(argv[1],"schedule") || !strcmp(argv[1],"schedule-chain"))) {
                NativeSchedules plans;
                scheduleNativeUnit(unit,optScalarTarget(),false,plans,!strcmp(argv[1],"schedule-chain"));
                changed=!plans.regions.empty();
                unsigned i=0;
                for (const auto &plan:plans.regions) {
                        char name[64];snprintf(name,sizeof(name),"scheduled-%u.fm",i++);
                        FILE *stream=fopen(name,"w");if (!stream) return 2;
                        foamWrSExpr(stream,plan.ordered,0);fclose(stream);
                        int owner=-1;
                        for (int j=0;j<foamArgc(definitions);++j)
                                if (definitions->foamDDef.argv[j]->foamDef.rhs==plan.program)
                                        owner=definitions->foamDDef.argv[j]->foamDef.lhs->foamConst.index;
                        printf("PLAN %u OWNER %d FACTOR %u GUARDS %zu\n",i-1,owner,plan.factor,plan.guards.size());
                }
        }
        else if (!strcmp(argv[1],"coalesce")) changed=coalesceUnit(unit,optScalarTarget());
        else changed=unrollUnit(unit,unsigned(atoi(argv[1])),optScalarTarget());
        bool audited=foamAudit(unit);
        FILE *output=fopen(argv[3],"w"); if (!output) return 2;
        foamWrSExpr(output,unit,0); fclose(output);
        printf("CHANGED %d AUDIT %d\n",changed,audited);
        return audited && changed==bool(atoi(argv[4])) ? 0 : 1;
}
