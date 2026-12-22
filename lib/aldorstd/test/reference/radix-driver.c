#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "radix-code.c"
extern void storageReset(void);
extern unsigned long storageCounts[32],storageBytes,stoBytesAlloc;
#define W(n) ((FiWord)(uintptr_t)(n))
#define G UINT64_C(0xfedcba9876543210)
static uint64_t read64(void){uint64_t x;if(scanf("%" SCNu64,&x)!=1)exit(3);return x;}
extern int INIT__0_rtexns(void);extern FiClos G_UGN5B_rtexns;
static void query(unsigned kind,uint64_t b,uint64_t p,uint64_t digit){
 if(kind==0){FiWord k,d,f;rGrouping(W(b),&k,&d,&f);printf("%" PRIu64 " %" PRIu64 " %" PRIu64 "\n",(uint64_t)(uintptr_t)k,(uint64_t)(uintptr_t)d,(uint64_t)(uintptr_t)f);return;}
 if(kind==1){FiWord f,bits,ell,upper;rInfo(W(b),&f,&bits,&ell,&upper);printf("%" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\n",(uint64_t)(uintptr_t)f,(uint64_t)(uintptr_t)bits,(uint64_t)(uintptr_t)ell,(uint64_t)(uintptr_t)upper);return;}
 if(kind==2)(void)rCapacity(W(0),W(128),W(b));
 if(kind==3)(void)rCapacity(W(1),W(2),W(b));
 if(kind==4){FiWord a=rArray(W(1)),r=rArray(W(2)),w=rArray(W(0));rPut(a,W(0),W(digit));(void)rRun(W(1),rRW(r,W(0),W(2)),rRO(a,W(0),W(1)),W(b),rRW(w,W(0),W(0)));}
 if(kind==5)(void)rAdd(W(b),W(p));
 if(kind==6)(void)rMul(W(b),W(p));
 if(kind==7)(void)rCapacity(W(1),W(UINT64_MAX),W(b));
 if(kind==8)(void)rStorage(W(b));
}
int main(int argc,char **argv){
 setvbuf(stdout,NULL,_IOLBF,0);INIT__0_rtexns();fiCall0(void,G_UGN5B_rtexns);
 fiInitialiseFpu();TASK_INIT();TASK_INITIALIZE;rConfigure();
 if(argc>1){
  unsigned kind=(unsigned)strtoul(argv[1],0,10);uint64_t b=strtoull(argv[2],0,10),p=strtoull(argv[3],0,10),digit=argc>4?strtoull(argv[4],0,10):0;
  FiBool ok;FiWord exception;fiVoidBlock(ok,exception,query(kind,b,p,digit));
  if(!ok||kind<2)return 0;puts("UNEXPECTED SUCCESS");return 9;
 }
 unsigned cases=read64();
 for(unsigned ci=0;ci<cases;++ci){
  unsigned into=read64(),nx=read64(),h=read64(),pad=read64();uint64_t b=read64();
  unsigned nr=(uintptr_t)rCapacity(W(into),W(into?nx:h),W(b))+pad;
  unsigned nw=(uintptr_t)rWorkspace(W(into),W(nx),W(h),W(b));
  FiWord a=rArray(W(nx+7)),r=rArray(W(nr+9)),w=rArray(W(nw+11));
  for(unsigned i=0;i<nx+7;++i)rPut(a,W(i),W(read64()));
  for(unsigned i=0;i<nr+9;++i)rPut(r,W(i),W(G));
  for(unsigned i=0;i<nw+11;++i)rPut(w,W(i),W(G));
  FiWord xs=rRO(a,W(2),W(nx+2)),rs=rRW(r,W(4),W(nr+4)),ws=rRW(w,W(5),W(nw+5));
  unsigned long bytes=0,count=0,requested=0;uint64_t used=0;
  for(unsigned pass=0;pass<2;++pass){
   if(ci%23==0)fiStoForceGC();storageReset();unsigned long before=stoBytesAlloc;
   used=(uintptr_t)rRun(W(into),rs,xs,W(b),ws);
   bytes=stoBytesAlloc-before;requested=storageBytes;count=0;for(unsigned i=0;i<32;++i)count+=storageCounts[i];
  }
  if(ci%23==0)fiStoForceGC();
  printf("%u %u %" PRIu64 " %lu %lu %lu",nr,nw,used,count,bytes,requested);
  for(unsigned i=0;i<nx+7;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)rGet(a,W(i)));
  for(unsigned i=0;i<nr+9;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)rGet(r,W(i)));
  for(unsigned i=0;i<5;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)rGet(w,W(i)));
  for(unsigned i=nw+5;i<nw+11;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)rGet(w,W(i)));
  putchar('\n');
 }
}
