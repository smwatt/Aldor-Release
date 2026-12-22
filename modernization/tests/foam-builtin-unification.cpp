// Canonical builtin identity/transport and real optimizer-entry evidence.
#include "axltop.h"
#include "foamop.h"
#include "foam-scalar-literals.hpp"
#include "optfoam.h"
#include "of_inlin.h"
#include "of_deadv.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
static unsigned checks,currentSelector;
static void checkImpl(bool b,unsigned line) {if(!b){fprintf(stderr,"unification check %u failed: selector %u line %u\n",checks+1,currentSelector,line);exit(1);}++checks;}
#define check(b) checkImpl(bool(b),__LINE__)
// Legacy foamEqual compares the whole scalar union slot for SFlo, including
// allocation padding after a binary decode. Compare the actual IEEE value bits
// for transport, without changing the production equality/hash implementation.
static bool transportEqual(Foam a,Foam b) {
 if(foamTag(a)!=foamTag(b) || foamArgc(a)!=foamArgc(b))return false;
 if(foamTag(a)==FOAM_SFlo) {auto x=foamToSFlo(a),y=foamToSFlo(b);return !std::memcmp(&x,&y,sizeof(x));}
 if(foamTag(a)==FOAM_DFlo) {auto x=foamToDFlo(a),y=foamToDFlo(b);return !std::memcmp(&x,&y,sizeof(x));}
 if(foamTag(a)!=FOAM_BCall)return foamEqual(a,b);
 if(a->foamBCall.op!=b->foamBCall.op)return false;
 for(int i=1;i<foamArgc(a);++i)if(!transportEqual(foamArgv(a)[i].code,foamArgv(b)[i].code))return false;
 return true;
}
static std::map<unsigned,unsigned> selectors(Foam f) {
 std::map<unsigned,unsigned> n;if(foamTag(f)==FOAM_BCall)++n[unsigned(f->foamBCall.op)];
 check(foamTag(f)!=FOAM_ScalarOp && foamTag(f)!=FOAM_BitsOp);
 foamIter(f,a,{auto s=selectors(*a);for(auto p:s)n[p.first]+=p.second;});return n;
}
static void entered(const char *pass,Foam u,void*) {printf("PASS %s %zu\n",pass,selectors(u).size());}
int main(int argc,char **argv) {
 osInit();dbInit();sxiInit();foamInit();optSetInit();
    // Historical-pass retention/reference witness; independent of compiler defaults.
    optSetOptimization("no-scalar-emit");optSetOptimization("no-cfold-new");optSetOptimization("no-peep-new");dvInit();
 if(argc==3 && (!std::strcmp(argv[1],"bad-read") || !std::strcmp(argv[1],"bad-write"))) {
  unsigned long selector=std::strtoul(argv[2],nullptr,0);Buffer b=Buffer::create();
  if(!std::strcmp(argv[1],"bad-read")) {
   BUF_PUT_BYTE(b,foamWireTag(FOAM_BCall,0));BUF_PUT_SINT(b,1);BUF_PUT_HINT(b,selector);b.start();foamFrBuffer(b);
  }
  else {Foam f=foamNewEmpty(FOAM_BCall,1);f->foamBCall.op=selector;foamToBuffer(b,f);}
  return 0;
 }
 if(argc==4) {
  optSetOptimization(argv[1]);FILE *f=fopen(argv[2],"r");if(!f)return 2;
  Foam u=foamRdSExpr(f,nullptr,nullptr);fclose(f);check(foamAudit(u));selectors(u);
  foamIter(u->foamUnit.defs,a,{Foam p=(*a)->foamDef.rhs;if(foamTag(p)==FOAM_Prog){foamOptInfo(p)=inlInfoNew(nullptr,p,nullptr,false);optSetPeepPending(p);optSetCPropPending(p);optSetCsePending(p);optSetJFlowPending(p);optSetDeadvPending(p);optSetCastPending(p);}});
  u=optimizeFoam(u,entered,nullptr);check(foamAudit(u));selectors(u);
  f=fopen(argv[3],"w");if(!f)return 2;foamWrSExpr(f,u,0);fclose(f);printf("CHECKS %u\n",checks);return 0;
 }
 unsigned legacy=0,assigned=0;
 for(unsigned op=0;op<65536;++op) {
  FoamOpInfo info{};if(!foamOpInfo(op,info))continue;currentSelector=op;
  if(foamOpLegacy(op)){++legacy;check(info.legacy && info.legacy->tag==op);}
  else ++assigned;
  printf("META %u %s",op,info.name());for(unsigned i=0;i<info.argumentCount();++i)printf(" %s",foamStr(info.argument(i).type));printf(" ->");for(unsigned i=0;i<info.resultCount();++i)printf(" %s",foamStr(info.result(i).type));puts("");printf("SUPPORT %u %d\n",op,foamOpExecutable(info.support(FoamOpBackend::C99)) && foamOpExecutable(info.support(FoamOpBackend::CommonLisp)) && foamOpExecutable(info.support(FoamOpBackend::Scheme)));
  // Historical metadata transport uses its unchanged builtin-value node;
  // inventing operand values for legacy pointer/closure/variadic calls is unsafe.
  Foam f=foamOpLegacy(op) ? foamNew(FOAM_BVal,1,op) : foamNewEmpty(FOAM_BCall,info.argumentCount()+1);
  if(!foamOpLegacy(op)) {
   f->foamBCall.op=op;
   for(unsigned i=0;i<info.argumentCount();++i)f->foamBCall.argv[i]=scalarZero(info.argument(i).type);
  }
  Foam copy=foamCopy(f);check(foamEqual(f,copy));check(foamHash(f)==foamHash(copy));foamFree(copy);
  Buffer b=Buffer::create();foamToBuffer(b,f);b.start();Foam back=foamFrBuffer(b);check(foamTag(back)==foamTag(f) && unsigned(foamArgv(back)[0].data)==op);
  check(transportEqual(f,back));foamFree(back);b.free();
  FILE *file=tmpfile();check(file);foamWrSExpr(file,f,0);rewind(file);back=foamRdSExpr(file,nullptr,nullptr);check(foamTag(back)==foamTag(f) && unsigned(foamArgv(back)[0].data)==op);
  check(transportEqual(f,back));foamFree(back);fclose(file);foamFree(f);
 }
 check(FOAM_BVal_HostEnvironment==313);check(FOAM_BVal_TryBoxIData==317);check(FOAM_BVal_UnboxIData==318);check(FOAM_BVal_IsBoxIData==319);check(FOAM_BVal_RepCellLow==320);check(FOAM_BVal_DataCall==328);check(legacy==legacyRegistryCount);check(assigned==scalarRegistryCount);printf("TOTAL %u %u %u\n",checks,legacy,assigned);
}
