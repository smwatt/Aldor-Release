// Existing declaration-kind identities and rejection at each codec boundary.
#include "axltop.h"
#include "foamop.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
int main(int argc, char **argv) {
    osInit(); dbInit(); sxiInit(); foamInit();
    if (argc == 3) {
        AInt usage = std::strtol(argv[2], nullptr, 0);
        Foam f = foamNewEmptyDDecl(usage);
        Buffer b = Buffer::create();
        if (!std::strcmp(argv[1], "write")) foamToBuffer(b, f);
        else if (!std::strcmp(argv[1], "print")) foamToSExpr(f);
        else if (!std::strcmp(argv[1], "read")) {
            BUF_PUT_BYTE(b, foamWireTag(FOAM_DDecl, 1));
            BUF_PUT_BYTE(b, 1); // one argument: the declaration kind
            BUF_PUT_BYTE(b, usage);
            b.start(); foamFrBuffer(b);
        }
        else return 2;
        return 0;
    }
    if (argc != 1) return 2;
    for (int usage=0; usage<FOAM_DDECL_LIMIT; ++usage) {
        Foam f=foamNewEmptyDDecl(usage); Buffer b=Buffer::create();
        foamToBuffer(b,f);
        if (!b.position() || b.bytes()[b.position()-1] != usage) return 1;
        b.start(); Foam back=foamFrBuffer(b);
        if (!foamEqual(f,back) || !foamToSExpr(back)) return 1;
        foamFree(back); foamFree(f); b.free();
    }
    std::printf("%d\n",FOAM_DDECL_LIMIT);
    return 0;
}
