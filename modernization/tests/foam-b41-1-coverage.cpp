// B41.1: resolved live metadata, not a competing operation registry.
#include "foamscalarsem.h"
#include <cstdio>
using namespace aldor::scalar;
static const char *names[]={"Unknown","Not","And","Or","Xor","Add","Sub","Mul","Div","Neg","Abs","Quo","Rem","Mod","Cmp","EQ","NE","LT","LE","GT","GE","IsZero","IsNeg","IsPos","Zero","One","Ones","SmallestNormal","LowestFinite","Conversion","Prev","Next","MulAdd","IsEven","IsOdd","Shl","Shr","Sar","RotL","RotR","BitAndNot","BitOrNot","Nand","Nor","Xnor","Minimum","Maximum","Length","CharacterConstant","Ordinal","Character","HashCombine","ScalarConstant","BitOperation","AddMod","SubMod","MulMod","IsValid","Mul2n","Quo2n","Multiword","Sqrt","Classify","TextConversion"};
static_assert(sizeof(names)/sizeof(*names)==unsigned(Operation::TextConversion)+1);
int main() {
    for(unsigned id=0;id<=UINT16_MAX;++id) {
        FoamOpInfo info{};if(!foamOpInfo(id,info))continue;
        auto classification=unsigned(operation(id));
        if(classification>=sizeof(names)/sizeof(*names)) {
            std::fprintf(stderr,"Unmapped operation classification %u for selector %u\n",classification,id);
            return 1;
        }
        std::printf("%u\t%s\t%s\t%d\t%s\t",id,info.name(),names[classification],hasEvaluator(id),
                    isPredicate(id)?"predicate":"other");
        for(unsigned i=0;i<info.argumentCount();++i) {
            auto s=info.argument(i);FoamScalarInfo t{};
            std::printf("%s%s",i?",":"",foamScalarInfo(s.scalar,t)?t.name.c_str():foamStr(s.type));
        }
        std::putchar('\t');
        for(unsigned i=0;i<info.resultCount();++i) {
            auto s=info.result(i);FoamScalarInfo t{};
            std::printf("%s%s",i?",":"",foamScalarInfo(s.scalar,t)?t.name.c_str():foamStr(s.type));
        }
        std::putchar('\n');
    }
}
