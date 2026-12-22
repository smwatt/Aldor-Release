/* B41.7b: Foreign C callers establish Catch before a possibly raising call. */
#include "probe.c"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
int main(int argc,char**argv){
 fiInitialiseFpu();INIT__0_probe();
 if(argc==2){FiBool ok=0;FiWord value=0,exn=0;fiBlock(ok,value,exn,b417UnIData((FiBox)strtoull(argv[1],0,16)));if(ok)return 99;puts("IData type error caught");return 2;}
 const int64_t v[]={0,1,-1,INT32_MAX,INT32_MIN,INT64_MAX,INT64_MIN,
  INT64_C(1)<<47,-(INT64_C(1)<<47),(INT64_C(1)<<60)-1,-(INT64_C(1)<<60)};
 for(unsigned i=0;i<sizeof(v)/sizeof(*v);++i){uint64_t bits;memcpy(&bits,&v[i],8);FoamBoxWord expected=0;
  int ok=foamBoxOfIData(v[i],&expected)==FOAM_BOX_OK;
  FiBox b=b417TryIData((FiWord)bits);if(b417TryValid((FiWord)bits)!=ok)return 1;
  if((FoamBoxWord)b!=(ok?expected:0))return 2;
  if(ok&&(!b417IsIData(b)||b417UnIData(b)!=(FiWord)bits))return 3;
 }
 for(unsigned tag=0;tag<8;++tag){if(tag==2)continue;
  FoamBoxWord b=FOAM_BOX_REP==FOAM_BOX_LOBOX?tag:((UINT64_C(0x7ff8)+tag)<<48);
  if(b417IsIData((FiBox)b))return 4;
 }
 puts("IData linked boundaries PASS");return 0;
}
