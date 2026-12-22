// C generation must not force unavailable library types to choose a call ABI.
// Attach the lazy/Unknown state observed after cross-module FOAM inlining.
#include "axltop.h"
#include "foamop.h"
#include "genc.h"
#include "ccode.h"
#include "optfoam.h"
#include "syme.h"
#include "tform.h"
#include <cstdio>
#include <cstring>
static unsigned marked;
static void mark(Foam f) {
    if (foamTag(f)==FOAM_CCall) {
        Syme s=symeNew(SYME_Import,Symbol::intern("unresolvedLibraryExport"),tfUnknown,nullptr);
        symeSetLazy(s);
        foamSyme(f->foamCCall.op)=s;
        ++marked;
    }
    foamIter(f,a,mark(*a));
}
int main(int argc,char **argv) {
    if(argc!=5)return 2;
    osInit();dbInit();sxiInit();foamInit();optSetInit();tfInit();
    optSetOptimization("0");optSetOptimization(argv[4]);
    FILE *in=fopen(argv[1],"r");if(!in)return 2;
    Foam u=foamRdSExpr(in,nullptr,nullptr);fclose(in);
    if(!foamAudit(u))return 3;
    if(!strcmp(argv[3],"lazy"))mark(u);
    CCodeList code=genC(u,strCopy("smoke"));
    FILE *out=fopen(argv[2],"w");if(!out)return 2;
    genCWriteNonAssocPolicy(out);genCWriteMustTailPolicy(out);
    for(CCodeList p=code;p;p=cdr(p))ccoPrint(out,car(p),CCOM_StandardC);
    fclose(out);printf("MARKED %u\n",marked);return 0;
}
