// B41.4 — distinct C tokens for distinct unary operations.
#include "axltop.h"
#include <cstdio>
int main() {
    osInit();
    dbInit();
    sxiInit();
    foamInit();
    CCode x = ccoIdOf("x");
    CCode expressions[] = {ccoPreMinus(ccoPreMinus(ccoCopy(x))), ccoPrePlus(ccoPrePlus(ccoCopy(x))),
                           ccoPreMinus(ccoIntOf(-7)), ccoPreMinus(ccoNewNodeT(CCO_PreDec, 1, ccoCopy(x))),
                           ccoPrePlus(ccoNewNodeT(CCO_PreInc, 1, ccoCopy(x)))};
    for (auto e : expressions) {
        ccoPrint(stdout, e, CCOM_StandardC);
        std::putchar('\n');
    }
}
