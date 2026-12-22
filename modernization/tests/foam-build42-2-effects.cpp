// Build42.2: descriptor contracts and production optimizer snapshots.
#include "axltop.h"
#include "compcfg.h"
#include "optfoam.h"
#include "inlutil.h"
#include "of_inlin.h"
#include "of_deadv.h"
#include "foamop.h"
#include <cstdio>
#include <cstdlib>
#include <string>
static unsigned checks=0,passes=0;
#define CHECK(x) do { if(!(x)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#x);return 1;} ++checks; } while(0)
static void snapshot(Foam u,const std::string &path){FILE*f=std::fopen(path.c_str(),"w");foamWrSExpr(f,u,0);std::fclose(f);}
static void observer(const char *pass,Foam u,void *arg){
 auto *dir=static_cast<std::string*>(arg);char name[80];std::snprintf(name,sizeof(name),"/%03u-%s.fm",passes++,pass);snapshot(u,*dir+name);
}
int main(int argc,char**argv){
 osInit();dbInit();sxiInit();foamInit();dvInit();optSetInit();compCfgInit(std::getenv("ALDORROOT"));
 if(argc==4 && std::string(argv[1])=="passes"){
  FILE*f=std::fopen(argv[2],"r");CHECK(f);Foam u=foamRdSExpr(f,nullptr,nullptr);std::fclose(f);CHECK(foamAudit(u));
  optSetOptimization("3");optSetOptimization("no-inline");
  foamIter(u->foamUnit.defs,arg,{Foam p=(*arg)->foamDef.rhs;if(foamTag(p)==FOAM_Prog){foamOptInfo(p)=inlInfoNew(nullptr,p,nullptr,false);}});
  std::string dir=argv[3];u=optimizeFoam(u,observer,&dir);CHECK(foamAudit(u));snapshot(u,dir+"/final.fm");
  std::printf("PASSES %u CHECKS %u\n",passes,checks);return 0;
 }
 unsigned total=0;
 for(const char*kind:{"Int","Nat"}) for(unsigned w:{16u,32u,64u,128u})
  for(const char*op:{"Add","Sub","Mul"}) for(const char*mode:{"","Sat","Chk"}){
   std::string name=std::string(kind)+std::to_string(w)+"_"+op+mode;FoamOp id{};FoamOpInfo i{};
   CHECK(foamOpFromName(name,id));CHECK(foamOpInfo(id,i));CHECK(!i.hasSideEffects());CHECK(i.exceptions()==FoamOpException::CannotRaise);++total;
  }
 for(unsigned w:{1u,2u,4u,8u,16u,32u,64u,128u}) for(const char*op:{"Not","And","Or","Xor","AndNot","OrNot","Nand","Nor","Xnor"}){
  FoamOp id{};FoamOpInfo i{};CHECK(foamOpFromName("Bits"+std::to_string(w)+"_"+op,id));CHECK(foamOpInfo(id,i));CHECK(!i.hasSideEffects());CHECK(i.exceptions()==FoamOpException::CannotRaise);++total;
 }
 for(const char*kind:{"Int","Nat"})for(unsigned w:{1u,2u,4u,8u,16u,32u,64u,128u})for(const char*op:{"Cmp","EQ","NE","LT","LE","GT","GE","IsZero","MinVal","MaxVal"}){
  FoamOp id{};FoamOpInfo i{};CHECK(foamOpFromName(std::string(kind)+std::to_string(w)+"_"+op,id));CHECK(foamOpInfo(id,i));CHECK(!i.hasSideEffects());CHECK(i.exceptions()==FoamOpException::CannotRaise);++total;
 }
 auto pure=[&](const std::string &name) {
  FoamOp id{};FoamOpInfo i{};
  if(!foamOpFromName(name,id)||!foamOpInfo(id,i)||i.hasSideEffects()||i.exceptions()!=FoamOpException::CannotRaise) {
   std::fprintf(stderr,"not total/pure: %s\n",name.c_str());return false;
  }
  ++total;++checks;return true;
 };
 for(unsigned w:{1u,2u,4u,8u,16u,32u,64u,128u})for(const char*op:{"Zero","Ones"})
  CHECK(pure("Bits"+std::to_string(w)+"_"+op));
 for(const char*kind:{"Int","Nat"})for(unsigned w:{16u,32u,64u,128u})for(const char*op:{"Min","Max","Zero","One"})
  CHECK(pure(std::string(kind)+std::to_string(w)+"_"+op));
 for(unsigned w:{16u,32u,64u,128u})for(const char*op:{"Neg","Abs"})for(const char*mode:{"","Sat","Chk"})
  CHECK(pure("Int"+std::to_string(w)+"_"+op+mode));
 for(unsigned w:{1u,2u,4u,8u,16u,32u,64u,128u})for(const char*op:{"IsNeg","IsPos"})
  CHECK(pure("Int"+std::to_string(w)+"_"+op));
 for(const char*name:{"Nat64_Quo","Int64_Quo","Nat64_Rem","Flo64_Div","Flo64_Add"}){
  FoamOp id{};FoamOpInfo i{};CHECK(foamOpFromName(name,id));CHECK(foamOpInfo(id,i));CHECK(i.hasSideEffects()||i.exceptions()!=FoamOpException::CannotRaise);
 }
 std::printf("CHECKS %u PURE-SELECTORS %u\n",checks,total);return 0;
}
