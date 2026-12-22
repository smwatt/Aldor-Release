// B41.2: regression witnesses for exact literal reading and signed-zero output.
#include "axltop.h"
#include "foam.h"
#include "util.h"
#include "foamscalarsem.h"
#include <bit>
#include <climits>
#include <cstdio>
static unsigned passed,failed;
static void check(const char *name,bool ok){std::printf("%s %s\n",ok?"PASS":"FAIL",name);ok?++passed:++failed;}
static Foam roundtrip(Foam f) {
    FILE *file=std::tmpfile();foamWrSExpr(file,f,0);std::rewind(file);
    auto result=foamRdSExpr(file,nullptr,nullptr);std::fclose(file);return result;
}
int main(){
    osInit();dbInit();sxiInit();foamInit();
    for(AInt value:{AInt(0),AInt(1),AInt(-1),AInt(LONG_MAX),AInt(LONG_MIN),AInt(1L<<40)}) {
        auto f=foamNewSInt(value),g=roundtrip(f);check("SInt/full-AInt-text-roundtrip",g && g->foamSInt.SIntData==value);foamFree(f);foamFree(g);
    }
    for(bool reduced:{false,true}) {
        cmdFloatRepFlag=reduced;char buffer[128];
        check("C-float-formatter/negative-zero",DFloatSprint(buffer,-0.0)[0]=='-');
        for(auto tag:{FOAM_SFlo,FOAM_DFlo}) {
            auto f=tag==FOAM_SFlo?foamNewSFlo(-0.0f):foamNewDFlo(-0.0),g=roundtrip(f);
            bool ok=g && (tag==FOAM_SFlo?std::bit_cast<unsigned>(foamToSFlo(g))==0x80000000u:
                         std::bit_cast<unsigned long long>(foamToDFlo(g))==0x8000000000000000ull);
            check("float/signed-zero-text-roundtrip",ok);foamFree(f);foamFree(g);
        }
    }
    cmdFloatRepFlag=false;
    unsigned charChecks=0;
    for(unsigned a=0;a<256;++a)for(unsigned b=0;b<256;++b) {
        Foam x=foamNewChar(a),y=foamNewChar(b);Foam args[]={x,y};
        const FoamOp ops[]={FOAM_BVal_CharEQ,FOAM_BVal_CharNE,FOAM_BVal_CharLT,FOAM_BVal_CharLE};
        const bool expected[]={a==b,a!=b,a<b,a<=b};
        for(unsigned i=0;i<4;++i){auto r=aldor::scalar::evaluate(ops[i],args);bool v=false;
            if(r.refusal==aldor::scalar::Refusal::None && r.count==1 && foamBoolConstantValue(r.results[0],v) && v==expected[i])++charChecks;
            else ++failed;
            for(Foam f:r.values())foamFree(f);
        }
        foamFree(x);foamFree(y);
    }
    passed+=charChecks;
    std::printf("CHAR_EXHAUSTIVE %u / 262144\n",charChecks);
    std::printf("TOTAL %u %u\n",passed,failed);return failed?1:0;
}
