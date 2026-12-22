#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/resource.h>
#include "radix-text.c"
extern void storageReset(void);
extern unsigned long storageCounts[32],storageBytes,stoBytesAlloc;
extern unsigned long integerCalls[16];
typedef struct{FiWord time,start,live;} TextTimer;
extern TextTimer *gcTimer(void);extern FiSInt tmRead(TextTimer*);
extern void stoWeakRegion(void*,void*,void(*)(void**),void(*)(void));
static void *weakSlot;static unsigned long collections;static void collected(void){++collections;}
extern int INIT__0_rtexns(void);extern FiClos G_UGN5B_rtexns;
#define W(n) ((FiWord)(uintptr_t)(n))
static volatile FiWord observed;
static unsigned long objects(void){unsigned long n=0;for(unsigned j=0;j<32;++j)n+=storageCounts[j];return n;}
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static char *line(void){char *p=0;size_t n=0;ssize_t l=getline(&p,&n,stdin);if(l<0)exit(3);if(l&&p[l-1]=='\n')p[l-1]=0;return p;}
int main(int argc,char **argv){
 setvbuf(stdout,NULL,_IOLBF,0);INIT__0_rtexns();fiCall0(void,G_UGN5B_rtexns);
 fiInitialiseFpu();TASK_INIT();TASK_INITIALIZE;
 stoWeakRegion(&weakSlot,&weakSlot+1,0,collected);
 unsigned count;if(scanf("%u\n",&count)!=1)return 3;
 if(argc>1){
  for(unsigned ci=0;ci<count;++ci){
   uint64_t base;unsigned n;if(scanf("%" SCNu64 " %u\n",&base,&n)!=2)return 18;char *hex=line();
   tMode(W(0));storageReset();
   if(strcmp(argv[1],"output")==0){
    FiWord size=tOutputCount(W(n),W(base));unsigned long ic=integerCalls[14],oc=integerCalls[15];
    if((uintptr_t)size!=strtoull(hex,0,10))return 20;printf("%u %lu %lu\n",ci,ic,oc);
   }else{
    FiWord x=tGrouped(W(n),W(base));unsigned long ic=integerCalls[14],oc=integerCalls[15];
    if(strcmp((char*)tFormat(W(0),x,W(16)),hex))return 19;
    printf("%u %lu %lu\n",ci,ic,oc);
   }
   free(hex);
  }
  return 0;
 }
 for(unsigned ci=0;ci<count;++ci){
  unsigned nat,base,pos,next,samples,mask;if(scanf("%u %u %u %u %u %u\n",&nat,&base,&pos,&next,&samples,&mask)!=6)return 4;
  char *input=line(),*expected=line(),*hex=line();
  for(unsigned sample=0;sample<samples;++sample)for(unsigned order=0;order<3;++order){
   unsigned mode=(sample+order)%3;if(!(mask&(1u<<mode)))continue;
   tMode(W(mode));FiWord x=0,after=0;FiBool ok;FiWord exception;
   fiVoidBlock(ok,exception,{tParse(W(nat),(FiWord)input,W(pos),&x,&after);});if(!ok)return 5;
   if((uintptr_t)after!=next||strcmp((char*)tFormat(W(nat),x,W(16)),hex))return 6;
   if(strcmp((char*)tFormat(W(nat),x,W(base)),expected))return 7;
   for(unsigned direction=0;direction<2;++direction){
    storageReset();unsigned long before=stoBytesAlloc,bg=collections,bt=tmRead(gcTimer());uint64_t start=now();FiWord out=0;
    if(direction)tParse(W(nat),(FiWord)input,W(pos),&x,&after);
    else out=tFormat(W(nat),x,W(base));
    observed=direction?x:out;uint64_t dt=now()-start;
    unsigned long ac=objects(),ab=stoBytesAlloc-before,rb=storageBytes,inputCalls=integerCalls[14],outputCalls=integerCalls[15],gcs=collections-bg,gct=tmRead(gcTimer())-bt;
    if(direction){if((uintptr_t)after!=next||strcmp((char*)tFormat(W(nat),x,W(16)),hex))return 8;}
    else if(strcmp((char*)out,expected))return 9;
    struct rusage ru;getrusage(RUSAGE_SELF,&ru);
    printf("%u %u %u %u %" PRIu64 " %lu %lu %lu %ld %lu %lu %lu %lu\n",ci,mode,sample,direction,dt,ac,ab,rb,ru.ru_maxrss,inputCalls,outputCalls,gcs,gct);
   }
  }
  free(input);free(expected);free(hex);
 }
 return 0;
}
