#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "radix-public-code.c"
extern void storageReset(void);extern unsigned long storageCounts[32],storageBytes,stoBytesAlloc;
#define W(n) ((FiWord)(uintptr_t)(n))
static void report(void){fprintf(stderr,"result-array-allocations %lu\n",storageCounts[CENSUS_TrailingArray]);}
/* This is a native C embedding, not an Aldor-generated main. Register its
 * runtime error callback; the Aldor error operation has already printed the
 * diagnostic. Do not continue after a reported library error. */
extern int INIT__0_rtexns(void);extern FiClos G_UGN5B_rtexns;
int main(int argc,char **argv){
 setvbuf(stdout,NULL,_IOLBF,0);INIT__0_rtexns();fiCall0(void,G_UGN5B_rtexns);
 fiInitialiseFpu();TASK_INIT();TASK_INITIALIZE;
 FiWord zero=pParse((FiWord)"0"),a=pArray(W(1));pPut(a,W(0),W(0));
 if(argc>1){
  unsigned kind=strtoul(argv[1],0,10),nat=strtoul(argv[2],0,10);uint64_t b=strtoull(argv[3],0,10);
  (void)pOutput(W(nat),zero,W(10));(void)pInput(W(nat),W(10),a);
  pPut(a,W(0),W(argc>4?strtoull(argv[4],0,10):0));storageReset();atexit(report);
  FiBool ok;FiWord exception;fiVoidBlock(ok,exception,{
  if(kind==0)pOutput(W(nat),zero,W(b));
  if(kind==1)(void)pInput(W(nat),W(b),a);
  });if(!ok)return 0;puts("UNEXPECTED SUCCESS");return 9;
 }
 unsigned count;scanf("%u",&count);
 for(unsigned i=0;i<count;++i){
  unsigned mode,nat;uint64_t b,n;scanf("%u %u %" SCNu64 " %" SCNu64,&mode,&nat,&b,&n);
  if(mode==0){char *str=malloc(n+1);scanf("%s",str);FiWord x=pParse((FiWord)str),digits=pOutput(W(nat),x,W(b));if(i%29==0)fiStoForceGC();uint64_t t=(uintptr_t)pLength(digits);printf("%" PRIu64,t);for(uint64_t j=0;j<t;++j)printf(" %" PRIu64,(uint64_t)(uintptr_t)pGet(digits,W(j)));putchar('\n');free(str);}
  else {FiWord groups=pArray(W(n));uint64_t *original=calloc(n?n:1,sizeof(uint64_t));for(uint64_t j=0;j<n;++j){scanf("%" SCNu64,&original[j]);pPut(groups,W(j),W(original[j]));}FiWord x=pInput(W(nat),W(b),groups);
   for(uint64_t j=0;j<n;++j)if((uintptr_t)pGet(groups,W(j))!=original[j])return 16;
   if(n)pPut(groups,W(0),W(~original[0]));if(i%29==0)fiStoForceGC();printf("%s\n",(char*)pFormat(x));free(original);}
 }
}
