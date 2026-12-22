// REP1: target knowledge, purity and exact constant-folding boundaries.
#include "axltop.h"
#include "foamscalarsem.h"
#include <cstdio>
#include <cstdlib>
using namespace aldor::scalar;
static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { std::fprintf(stderr,"line %d: %s\n",__LINE__,#x); return 1; } } while (0)

int main()
{
        osInit(); dbInit(); sxiInit(); foamInit();
        for (unsigned op : {unsigned(FOAM_BVal_SFixBits),unsigned(FOAM_BVal_SFloBits)}) {
                FoamOpInfo info{};
                CHECK(foamOpInfo(op,info));
                CHECK(info.argumentCount()==0 && info.resultCount()==1);
                CHECK(info.result(0).type==FOAM_SInt);
                CHECK(!info.hasSideEffects() && info.exceptions()==FoamOpException::CannotRaise);
                CHECK(!usesFloatingPoint(op) && hasEvaluator(op));
                CHECK(evaluate(op,{}).refusal==Refusal::UnknownWidth);
                for (unsigned representation : {1u,2u}) {
                        Target target{64,64,true,64,64,64,representation};
                        AInt expected=op==FOAM_BVal_SFixBits ? (representation==1 ? 61 : 48)
                                                                         : (representation==1 ? 50 : 53);
                        AInt answer=-1;
                        CHECK(foamRepresentationParameter(op,target,answer) && answer==expected);
                        auto result=evaluate(op,{},target);
                        CHECK(result.refusal==Refusal::None && result.count==1);
                        Constant constant;
                        CHECK(readConstant(result.results[0],constant,target)==Refusal::None);
                        CHECK(constant.carrier==FOAM_SInt && constant.bits.lo==unsigned(expected) && constant.bits.hi==0);
                        foamFree(result.results[0]);
                        Foam extra=foamNewSInt(0);
                        CHECK(evaluate(op,std::span<const Foam>(&extra,1),target).refusal==Refusal::Arity);
                        foamFree(extra);
                        for (unsigned width : {0u,16u,32u,128u}) {
                                Target invalid=target; invalid.boxWidth=width;
                                answer=-1;
                                CHECK(!foamRepresentationParameter(op,invalid,answer) && answer==-1);
                                CHECK(evaluate(op,{},invalid).refusal==Refusal::UnknownWidth);
                        }
                        for (unsigned box : {0u,3u}) {
                                Target invalid=target; invalid.boxRepresentation=box;
                                CHECK(evaluate(op,{},invalid).refusal==Refusal::UnknownWidth);
                        }
                        target.wordWidth=32;
                        CHECK(evaluate(op,{},target).refusal==Refusal::UnknownWidth);
                }
        }
        std::printf("REP1 queries PASS=%u FAIL=0 SKIP=0\n",checks);
}
