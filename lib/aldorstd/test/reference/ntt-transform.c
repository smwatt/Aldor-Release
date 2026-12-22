#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include "karatsuba-code.c"
extern void storageReset(void);
extern unsigned long storageCounts[32],stoBytesAlloc;
#define W(x) ((FiWord)(uintptr_t)(x))
#define G UINT64_C(0xfedcba9876543210)
static uint64_t read64(void){uint64_t v;if(scanf("%" SCNu64,&v)!=1)exit(3);return v;}
int main(void){
 setvbuf(stdout,0,_IOLBF,0);fiInitialiseFpu();TASK_INIT();TASK_INITIALIZE;kConfigure(W(32));
 unsigned cases=read64();
 for(unsigned ci=0;ci<cases;++ci){
  unsigned n=read64(),inverse=read64(),organization=read64();
  uint64_t *input=malloc(n*sizeof(*input));if(!input)return 4;
  FiWord a=kArray(W(n+8));
  for(unsigned i=0;i<n+8;++i)kPut(a,W(i),W(G));
  for(unsigned i=0;i<n;++i)input[i]=read64();
  FiWord view=kRW(a,W(3),W(n+3));unsigned long count=0,bytes=0;
  for(unsigned pass=0;pass<2;++pass){
   for(unsigned i=0;i<n;++i)kPut(a,W(i+3),W(input[i]));
   fiStoForceGC();storageReset();unsigned long start=stoBytesAlloc;
   kTransform(view,W(inverse),W(organization));
   bytes=stoBytesAlloc-start;count=0;for(unsigned i=0;i<32;++i)count+=storageCounts[i];
  }
  printf("%lu %lu",count,bytes);
  for(unsigned i=0;i<n+8;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)kGet(a,W(i)));
  putchar('\n');free(input);
 }
 return 0;
}
