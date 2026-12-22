#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include <stdint.h>
#include <time.h>
#include "radix-code.c"
extern void storageReset(void);extern unsigned long storageCounts[32],storageBytes,stoBytesAlloc;
#define W(n) ((FiWord)(uintptr_t)(n))
#define GUARD UINT64_C(0xfedcba9876543210)
static uint64_t read64(void){uint64_t v;if(scanf("%" SCNu64,&v)!=1)exit(3);return v;}
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static unsigned long objects(void){unsigned long s=0;for(unsigned i=0;i<32;++i)s+=storageCounts[i];return s;}
static volatile FiWord observed;
int main(int argc,char**argv){
 setvbuf(stdout,NULL,_IOLBF,0);fiInitialiseFpu();TASK_INIT();TASK_INITIALIZE;rConfigure();
 unsigned cases=read64();
 for(unsigned ci=0;ci<cases;++ci){
  unsigned n=read64();uint64_t d=read64(),rin=read64();uint64_t *values=calloc(n?n:1,sizeof(uint64_t));for(unsigned j=0;j<n;++j)values[j]=read64();
  FiWord zl,zh;rReciprocal(W(d),&zl,&zh);
  unsigned it=argc>1?(n?32768/n:4096):1;if(!it)it=1;FiWord a=rArray(W((uint64_t)n*it+8));
  unsigned samples=argc>1?7:1;
  for(unsigned sample=0;sample<samples;++sample)for(unsigned order=0;order<2;++order){unsigned fast=order^(sample&1);
   for(unsigned j=0;j<8;++j)rPut(a,W(j<4?j:(uint64_t)n*it+j),W(GUARD));
   for(unsigned pass=0;pass<2;++pass){
    for(unsigned repeat=0;repeat<it;++repeat)for(unsigned j=0;j<n;++j)rPut(a,W(4+(uint64_t)repeat*n+j),W(values[j]));
    storageReset();unsigned long before=stoBytesAlloc;uint64_t begin=now();
    for(unsigned repeat=0;repeat<it;++repeat)observed=rFixedRaw(a,W(4+(uint64_t)repeat*n),W(n),W(fast),W(d),W(rin),zl,zh);
    uint64_t elapsed=now()-begin;unsigned long ac=objects(),ab=stoBytesAlloc-before,rb=storageBytes;
    if(pass==1){
     printf("%u %u %u %u %" PRIu64 " %lu %lu %lu %" PRIu64,ci,fast,sample,it,elapsed,ac,ab,rb,(uint64_t)(uintptr_t)observed);
     for(unsigned j=0;j<n;++j)printf(" %" PRIu64,(uint64_t)(uintptr_t)rGet(a,W(4+j)));
     for(unsigned j=0;j<4;++j)printf(" %" PRIu64 " %" PRIu64,(uint64_t)(uintptr_t)rGet(a,W(j)),(uint64_t)(uintptr_t)rGet(a,W(4+(uint64_t)n*it+j)));
     putchar('\n');
    }
   }
  }
  free(values);
 }
}
