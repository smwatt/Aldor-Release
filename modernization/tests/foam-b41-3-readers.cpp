// B41.3 — typed control readers; synthetic widths are not target execution.
#include "axltop.h"
#include "foamscalarsem.h"
#include <cstdio>
using namespace aldor::scalar;
static unsigned good,bad;
static void check(bool ok){ok?++good:++bad;}
int main(){
    osInit();dbInit();sxiInit();foamInit();
    {
        Constant value{FOAM_SInt, {99, 0}};
        Foam literal = materialize({FOAM_Bits64, {42, 0}}, {64, 64});
        Foam protectedLiteral = foamNew(FOAM_NonAssoc, 1, literal);

        check(readConstant(protectedLiteral, value, {64, 64}) == Refusal::None);
        check(value.carrier == FOAM_Bits64 && value.bits.lo == 42);
        foamFree(protectedLiteral);
        Foam reference = foamNew(FOAM_NonAssoc, 1, foamNewLoc(0));
        check(readConstant(reference, value, {64, 64}) == Refusal::NotConstant);
        check(value.carrier == FOAM_Bits64 && value.bits.lo == 42);
        foamFree(reference);
        Foam computation = foamNew(FOAM_NonAssoc, 1,
            foamNew(FOAM_BCall, 3, FOAM_BVal_SIntPlus,
                    foamNewSInt(19), foamNewSInt(23)));
        check(readConstant(computation, value, {64, 64}) == Refusal::NotConstant);
        foamFree(computation);
    }
    for(unsigned model:{0u,16u,32u,64u}) {
        Target t{model,model};
        for(int n:{0,1,2,-1}) {
            bool result=true;Foam f=foamNewBool(n);
            check(conditionValue(f,result)==(n==0||n==1));
            check(result==(n==0?false:true));foamFree(f);
        }
        for(auto type:{FOAM_Bits1,FOAM_Bits2,FOAM_Bits4,FOAM_Bits8,FOAM_Bits16,FOAM_Bits32,FOAM_Bits64,FOAM_Bits128}) {
            unsigned w=foamFixedBitWidth(type);
            for(unsigned value=0;value<(w<4?(1u<<w):16u);++value) {
                Foam f=materialize({type,{value,0}});bool truth=false;
                check(f && !conditionValue(f,truth) && !truth);
                Foam cast=foamNewCast(FOAM_Bool,foamCopy(f));
                check(conditionValue(cast,truth)==(w==1));
                if(w==1)check(truth==bool(value));foamFree(cast);
                for(unsigned labels=0;labels<5;++labels) {
                    unsigned result=99;Foam c=foamNewCast(FOAM_SInt,foamCopy(f));
                    bool expected=model!=0 && value<labels;
                    check(selectIndex(c,labels,result,t)==expected);
                    check(result==(expected?value:99));foamFree(c);
                }
                Foam barrier=foamNew(FOAM_NonAssoc,1,foamNewCast(FOAM_SInt,foamNew(FOAM_NonAssoc,1,f)));
                unsigned result=99;check(selectIndex(barrier,3,result,t)==(model && value<3));foamFree(barrier);
            }
        }
        for(AInt value:{AInt(-1),AInt(0),AInt(2),AInt(3),AInt(4294967297L),AInt(9223372036854775807L)}) {
            Foam f=foamNewSInt(value);unsigned index=99;
            bool expected=model && value>=0 && value<3;
            check(selectIndex(f,3,index,t)==expected);check(index==(expected?unsigned(value):99));foamFree(f);
        }
    }
    std::printf("CONTROL_READERS %u PASS %u FAIL\n",good,bad);return bad?1:0;
}
