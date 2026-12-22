#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "division-code.c"
extern void storageReset(void);
extern unsigned long storageCounts[32],stoBytesAlloc;
extern void stoRootRegion(void*,void*);
extern void stoRemoveRootRegion(void*,void*);
TRACE_DECLARATIONS
#define W(n) ((FiWord)(uintptr_t)(n))
#define G UINT64_C(0xfedcba9876543210)
static uint64_t read64(void){uint64_t x;if(scanf("%" SCNu64,&x)!=1)exit(3);return x;}
int main(void){
 setvbuf(stdout,NULL,_IOLBF,0);fiInitialiseFpu();TASK_INIT();TASK_INITIALIZE;
 unsigned cases=read64();
 for(unsigned ci=0;ci<cases;++ci){
  unsigned nx=read64(),ny=read64(),nq=read64(),nr=read64(),flags=read64();
  unsigned only=flags&1,local=flags&2,config=(flags>>2)&1,overlap=(flags>>3)&1;
  static FiWord a,b,q,r,w,xs,ys,qs,rs,ws;
  a=b=q=r=w=xs=ys=qs=rs=ws=0;
  FiWord *roots[]={&a,&b,&q,&r,&w,&xs,&ys,&qs,&rs,&ws};
  for(unsigned i=0;i<10;++i)stoRootRegion(roots[i],roots[i]+1);
  dConfigure(W(config));unsigned nw=(uintptr_t)dSize(W(nx),W(ny),W(only));
  storageReset();unsigned long startBytes=stoBytesAlloc;(void)dSize(W(nx),W(ny),W(only));unsigned long queryBytes=stoBytesAlloc-startBytes;
  a=dArray(W(nx+6));b=dArray(W(ny+8));q=dArray(W(nq+10));r=dArray(W(nr+10));w=dArray(W(nw+12));
  for(unsigned i=0;i<nx+6;++i)dPut(a,W(i),W(read64()));
  for(unsigned i=0;i<ny+8;++i)dPut(b,W(i),W(read64()));
  for(unsigned i=0;i<nq+10;++i)dPut(q,W(i),W(G));
  for(unsigned i=0;i<nr+10;++i)dPut(r,W(i),W(G));
  for(unsigned i=0;i<nw+12;++i)dPut(w,W(i),W(G));
  xs=dRO(a,W(2),W(nx+2));ys=dRO(overlap?a:b,W(3),W(ny+3));
  qs=dRW(q,W(4),W(nq+4));rs=dRW(r,W(4),W(nr+4));ws=dRW(w,W(5),W(nw+5));
  unsigned long bytes=0,count=0;
  for(unsigned pass=0;pass<2;++pass){
   for(unsigned i=0;i<nq;++i)dPut(q,W(4+i),W(G));for(unsigned i=0;i<nr;++i)dPut(r,W(4+i),W(G));
   for(unsigned i=0;i<nw;++i)dPut(w,W(5+i),W(pass?UINT64_C(0xa5a5a5a5a5a5a5a5):G));
   if(ci%19==0)fiStoForceGC();storageReset();startBytes=stoBytesAlloc;
   if(local)dLocal(q,W(nq),r,W(nr),a,W(nx),overlap?a:b,W(ny),w,W(nw),W(only));else dRun(qs,rs,xs,ys,ws,W(only));
   bytes=stoBytesAlloc-startBytes;count=0;for(unsigned i=0;i<32;++i)count+=storageCounts[i];
#ifndef DIVISION_VALIDATE_BOTH
   if(pass==0)continue;
#endif
  if(ci%19==0)fiStoForceGC();
  unsigned long trace[3]={0,0,0};TRACE_READ
#ifdef DIVISION_VALIDATE_BOTH
  printf("%u ",pass);
#endif
  printf("%u %lu %lu %lu %lu %lu %lu",nw,count,bytes,queryBytes,trace[0],trace[1],trace[2]);
  for(unsigned i=0;i<nx+6;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)dGet(a,W(i)));
  for(unsigned i=0;i<ny+8;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)dGet(b,W(i)));
  for(unsigned i=0;i<nq+10;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)dGet(q,W(i)));
  for(unsigned i=0;i<nr+10;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)dGet(r,W(i)));
  for(unsigned i=0;i<5;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)dGet(w,W(i)));
  for(unsigned i=nw+5;i<nw+12;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)dGet(w,W(i)));
  putchar('\n');
  }
  for(unsigned i=0;i<10;++i)stoRemoveRootRegion(roots[i],roots[i]+1);
 }
}
