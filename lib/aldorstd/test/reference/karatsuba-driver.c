#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "karatsuba-code.c"
extern void storageReset(void);
extern unsigned long storageCounts[32],stoBytesAlloc;
#define W(n) ((FiWord)(uintptr_t)(n))
static uint64_t read64(void){uint64_t x;if(scanf("%" SCNu64,&x)!=1)exit(3);return x;}
int main(void){
 setvbuf(stdout,NULL,_IOLBF,0);fiInitialiseFpu(); TASK_INIT(); TASK_INITIALIZE;
 unsigned cases=read64();
 for(unsigned ci=0;ci<cases;++ci){
  unsigned nx=read64(),ny=read64(),pad=read64(),c=read64(),flags=read64(),augment=flags&1,overlap=flags&2;
  kConfigure(W(c));
  unsigned nw=(uintptr_t)kSize(W(nx),W(ny),W(augment)),nr=nx+ny+pad;
  storageReset();unsigned long queryBefore=stoBytesAlloc;(void)kSize(W(nx),W(ny),W(augment));unsigned long queryBytes=stoBytesAlloc-queryBefore,queryCount=0;for(unsigned i=0;i<32;++i)queryCount+=storageCounts[i];
  FiWord a=kArray(W(nx+6)),b=kArray(W(ny+8)),r=kArray(W(nr+10)),w=kArray(W(nw+12));
  for(unsigned i=0;i<nx+6;++i)kPut(a,W(i),W(read64()));
  for(unsigned i=0;i<ny+8;++i)kPut(b,W(i),W(read64()));
  for(unsigned i=0;i<nr+10;++i)kPut(r,W(i),W(UINT64_C(0xfedcba9876543210)));
  for(unsigned i=0;i<nw+12;++i)kPut(w,W(i),W(UINT64_C(0xfedcba9876543210)));
  FiWord xs=kRO(a,W(2),W(nx+2)),ys=kRO(overlap?a:b,W(3),W(ny+3)),rs=kRW(r,W(4),W(nr+4)),ws=kRW(w,W(5),W(nw+5));
  unsigned long bytes=0,count=0;FiWord out=0;
  for(unsigned pass=0;pass<2;++pass){
   for(unsigned i=0;i<nr;++i)kPut(r,W(4+i),W(UINT64_C(0xfedcba9876543210)));
   if(ci%13==0)fiStoForceGC();storageReset();unsigned long before=stoBytesAlloc;
   out=kProduct(rs,xs,ys,ws,W(augment));
   bytes=stoBytesAlloc-before;count=0;for(unsigned i=0;i<32;++i)count+=storageCounts[i];
  }
  if(ci%13==0)fiStoForceGC();
  printf("%u %lu %lu %lu %lu %" PRIu64,nw,count,bytes,queryCount,queryBytes,(uint64_t)(uintptr_t)out);
  for(unsigned i=0;i<nx+6;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)kGet(a,W(i)));
  for(unsigned i=0;i<ny+8;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)kGet(b,W(i)));
  for(unsigned i=0;i<nr+10;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)kGet(r,W(i)));
  for(unsigned i=0;i<5;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)kGet(w,W(i)));
  for(unsigned i=nw+5;i<nw+12;++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)kGet(w,W(i)));
  putchar('\n');
 }
 return 0;
}
