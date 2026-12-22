// Build42.3: exact literal parsing, invalid operands and compiler state.
#include "axltop.h"
#include "foamscalarsem.h"
#include "bigint.h"
#include <bit>
#include <cerrno>
#include <cfenv>
#include <cstdio>
#include <cstring>
using namespace aldor::scalar;
static unsigned checks=0;
#define CHECK(c) do{++checks;if(!(c)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#c);return 1;}}while(0)
static Foam text(const char*s){auto n=std::strlen(s);Foam f=foamNewEmpty(FOAM_Arr,n+2);f->foamArr.baseType=FOAM_Char;for(unsigned i=0;i<=n;++i)f->foamArr.eltv[i]=s[i];return f;}
static Evaluation parse(FoamOp op,const char*s,Target t={64,64,true,64}){Foam a=text(s);auto r=evaluate(op,{&a,1},t);foamFree(a);return r;}
int main(){osInit();sxiInit();foamInit();
 for(auto op:{FOAM_BVal_ArrToSInt,FOAM_BVal_ArrToBInt,FOAM_BVal_ArrToSFlo,FOAM_BVal_ArrToDFlo}){CHECK(hasEvaluator(op));CHECK(operation(op)==Operation::TextConversion);}
 struct I{const char*s;unsigned w;long want;};
 for(auto c:{I{"0",64,0},I{"-0",64,0},I{"11",64,11},I{"+11",64,11},I{"-11",64,-11},
   I{"32767",16,32767},I{"-32768",16,-32768},I{"2147483647",32,2147483647},I{"-2147483648",32,-2147483648L},
   I{"9223372036854775807",64,9223372036854775807L},I{"-9223372036854775808",64,(-9223372036854775807L-1)},
   I{"2r101010",64,42},I{"16r7f",8,127},I{"16r-80",8,-128},I{"36rZ",64,35}}){
  auto r=parse(FOAM_BVal_ArrToSInt,c.s,{64,c.w,true,64});CHECK(r.refusal==Refusal::None);CHECK(r.count==1);CHECK(foamTag(r.results[0])==FOAM_SInt);CHECK(r.results[0]->foamSInt.SIntData==c.want);foamFree(r.results[0]);}
 for(const char*s:{"","-","+","1x","r1","37rZ","2r2","16r","1 2","0x10","9223372036854775808","-9223372036854775809"}){
  auto r=parse(FOAM_BVal_ArrToSInt,s);CHECK(r.refusal!=Refusal::None);CHECK(r.count==0);}
 CHECK(parse(FOAM_BVal_ArrToSInt,"11",{64,0,true,64}).refusal==Refusal::UnknownWidth);
 CHECK(parse(FOAM_BVal_ArrToSInt,"2147483648",{32,32,true,64}).refusal==Refusal::Preconditions);
 CHECK(parse(FOAM_BVal_ArrToSInt,"11",{64,64,false,64}).refusal!=Refusal::None);
 for(const char*s:{"0","-1234567890123456789012345678901234567890","1234567890123456789012345678901234567890"}){
  auto r=parse(FOAM_BVal_ArrToBInt,s);CHECK(r.refusal==Refusal::None);BInt want=bintFrString(const_cast<char*>(s));CHECK(bintEQ(r.results[0]->foamBInt.BIntData,want));bintFree(want);foamFree(r.results[0]);}
 struct F{const char*s;double want;};
 for(auto c:{F{"0",0.0},F{"-0",-0.0},F{"1.0",1.0},F{"1.5",1.5},F{"-2.5",-2.5},F{"125e-3",0.125},F{"1.5e2",150.0},F{"0.0000000000",0.0}}){
  for(auto op:{FOAM_BVal_ArrToSFlo,FOAM_BVal_ArrToDFlo}){
   auto r=parse(op,c.s);CHECK(r.refusal==Refusal::None);CHECK(r.count==1);
   if(op==FOAM_BVal_ArrToSFlo){CHECK(foamTag(r.results[0])==FOAM_SFlo);CHECK(std::bit_cast<unsigned>(r.results[0]->foamSFlo.SFloData)==std::bit_cast<unsigned>(float(c.want)));}
   else{CHECK(foamTag(r.results[0])==FOAM_DFlo);CHECK(std::bit_cast<unsigned long long>(r.results[0]->foamDFlo.DFloData)==std::bit_cast<unsigned long long>(c.want));}foamFree(r.results[0]);}}
 for(auto op:{FOAM_BVal_ArrToSFlo,FOAM_BVal_ArrToDFlo})for(const char*s:{"0.1","101.1","1e309","NaN","Inf","1x",".","1e","1e-"}){auto r=parse(op,s);CHECK(r.refusal!=Refusal::None);CHECK(r.count==0);}
 CHECK(parse(FOAM_BVal_ArrToSFlo,"16777217").refusal==Refusal::FloatingPoint);
 auto exact=parse(FOAM_BVal_ArrToDFlo,"16777217");CHECK(exact.refusal==Refusal::None);foamFree(exact.results[0]);
 Foam a=foamNewPar(0);auto dynamic=evaluate(FOAM_BVal_ArrToSInt,{&a,1},{64,64,true,64});CHECK(dynamic.refusal==Refusal::NotConstant);foamFree(a);
 a=text("11");a->foamArr.baseType=FOAM_Byte;auto wrong=evaluate(FOAM_BVal_ArrToSInt,{&a,1},{64,64,true,64});CHECK(wrong.refusal==Refusal::TypeMismatch);foamFree(a);
 a=text("11");a->foamArr.eltv[2]='x';auto unterminated=evaluate(FOAM_BVal_ArrToSInt,{&a,1},{64,64,true,64});CHECK(unterminated.refusal==Refusal::Preconditions);foamFree(a);
 // Actual source strings have implicit NUL and an Arr/Word carrier bridge.
 for(bool bridge:{false,true}) {
  a=foamNewEmpty(FOAM_Arr,3);a->foamArr.baseType=FOAM_Char;a->foamArr.eltv[0]='1';a->foamArr.eltv[1]='1';
  if(bridge)a=foamNewCast(FOAM_Arr,foamNewCast(FOAM_Word,a));
  auto r=evaluate(FOAM_BVal_ArrToSInt,{&a,1},{64,64,true,64});CHECK(r.refusal==Refusal::None);CHECK(r.results[0]->foamSInt.SIntData==11);foamFree(r.results[0]);foamFree(a);
 }
 std::fenv_t before;CHECK(std::fegetenv(&before)==0);CHECK(std::fesetround(FE_DOWNWARD)==0);std::feclearexcept(FE_ALL_EXCEPT);std::feraiseexcept(FE_INEXACT);errno=EDOM;
 auto state=parse(FOAM_BVal_ArrToDFlo,"1.5");CHECK(state.refusal==Refusal::None);CHECK(std::fegetround()==FE_DOWNWARD);CHECK(std::fetestexcept(FE_ALL_EXCEPT)==FE_INEXACT);CHECK(errno==EDOM);foamFree(state.results[0]);CHECK(std::fesetenv(&before)==0);
 std::printf("LITERAL CHECKS %u PASS 0 FAIL\n",checks);return 0;}
