/* Exercise real compiler passes on imported FOAM; no new CLI semantics. */
#include "axltop.h"
#include "optfoam.h"
#include "of_inlin.h"
#include "of_cfold.h"
#include "of_peep.h"
#include "of_retyp.h"

int main(int argc, char **argv)
{
        if (argc != 3) return 2;
        osInit(); dbInit(); sxiInit(); foamInit(); optSetInit();
        FILE *input = fopen(argv[1], "r");
        if (!input) return 2;
        Foam unit = foamRdSExpr(input, nullptr, nullptr);
        fclose(input);
        for (int i=0; i<foamArgc(unit->foamUnit.defs); ++i) {
                Foam f = unit->foamUnit.defs->foamDDef.argv[i]->foamDef.rhs;
                if (foamTag(f) == FOAM_Prog) {
                        foamOptInfo(f) = inlInfoNew(nullptr, f, nullptr, false);
                        optSetPeepPending(f);
                }
        }
        optSetOptimization("3");
        unit = optimizeFoam(unit);
        FILE *output = fopen(argv[2], "w");
        if (!output) return 2;
        foamWrSExpr(output, unit, 0); fclose(output);
        return 0;
}
