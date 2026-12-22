/* Independent test transport only; reference arithmetic lives in Python. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "digit-code.c"
extern void storageReset(void);
extern double *storageScalarAlloc(unsigned long);
extern unsigned long storageCounts[32];
extern unsigned long stoBytesAlloc;
extern void stoRootRegion(void*,void*);
extern void stoRemoveRootRegion(void*,void*);
#define W(n) ((FiWord)(uintptr_t)(n))
static unsigned long allocations(void) {unsigned long n=0;for(int i=0;i<32;++i)n+=storageCounts[i];return n;}
static uint64_t read64(void) {uint64_t x;if(scanf("%" SCNu64,&x)!=1)exit(3);return x;}
int main(void) {
 setvbuf(stdout,NULL,_IOLBF,0);
 fiInitialiseFpu(); DIGIT_INIT(); DIGIT_INITIALIZE;
 /* Resolve lazy exports outside every measured arithmetic interval. */
 static FiWord warmA=0,warmB=0,warmX=0,warmY=0;
 stoRootRegion(&warmA,&warmA+1);stoRootRegion(&warmB,&warmB+1);
 stoRootRegion(&warmX,&warmX+1);stoRootRegion(&warmY,&warmY+1);
 warmA=digitArray(W(1));warmB=digitArray(W(1));
 digitPut(warmA,W(0),W(1));digitPut(warmB,W(0),W(2));
 warmX=digitRO(warmA,W(0),W(1));warmY=digitRO(warmB,W(0),W(1));
 (void)digitLen(warmX);(void)digitCmp(warmX,warmY);
 unsigned long allocationControl=stoBytesAlloc;
 (void)digitRW(warmA,W(0),W(1));
 if(stoBytesAlloc<=allocationControl)return 5;
 storageReset();allocationControl=stoBytesAlloc;
 (void)storageScalarAlloc(32);
 if(storageCounts[CENSUS_ScalarStorage]!=1 || stoBytesAlloc<=allocationControl)return 8;
 unsigned cases=(unsigned)read64();
 for(unsigned ci=0;ci<cases;++ci) {
  unsigned op=read64(),rs=read64(),nr=read64(),xs=read64(),nx=read64(),ys=read64(),ny=read64(),xi=read64(),yi=read64();
  uint64_t d=read64(),carry=read64(),k=read64(),pos=read64();
  static FiWord a[3],r,empty,x,y;unsigned counts[3];uint64_t *original[3];
  for(unsigned j=0;j<3;++j)a[j]=0;r=empty=x=y=0;
  stoRootRegion(a,a+3);stoRootRegion(&r,&r+1);stoRootRegion(&empty,&empty+1);
  stoRootRegion(&x,&x+1);stoRootRegion(&y,&y+1);
  for(unsigned j=0;j<3;++j) {counts[j]=read64();original[j]=malloc(counts[j]*sizeof(uint64_t));if(!original[j])return 6;a[j]=digitArray(W(counts[j]));for(unsigned i=0;i<counts[j];++i){original[j][i]=read64();digitPut(a[j],W(i),W(original[j][i]));}}
  r=digitRW(a[0],W(rs),W(rs+nr));
  empty=digitRW(a[0],W(rs),W(rs));
  x=digitRO(a[xi],W(xs),W(xs+nx));y=digitRO(a[yi],W(ys),W(ys+ny));
  if(ci%17==0)fiStoForceGC();
  FiWord out=0;unsigned long alloc=0,bytes=0;
  for(unsigned pass=0;pass<2;++pass) {
  /* Warm any delayed export and restore the complete input outside counters. */
  if(pass)for(unsigned j=0;j<3;++j)for(unsigned i=0;i<counts[j];++i)digitPut(a[j],W(i),W(original[j][i]));
  storageReset();unsigned long beforeBytes=stoBytesAlloc;
  switch(op) {
   case 0:out=digitSig(x);break;
   case 1:out=digitLen(x);break;
   case 2:out=digitCmp(x,y);break;
   case 3:out=digitRadix(x,W(pos),W(k));break;
   case 4:out=digitAdd(r,x,y,W(carry));break;
   case 5:out=digitSub(r,x,y,W(carry));break;
   case 6:out=digitInto(r,x,W(carry));break;
   case 7:out=digitFrom(r,x,W(carry));break;
   case 8:out=digitAddOne(r,W(d));break;
   case 9:out=digitSubOne(r,W(d));break;
   case 23:out=digitSetOne(r,x,W(d));break;
   case 24:out=digitSetSubOne(r,x,W(d));break;
   case 10:out=digitMulOne(r,W(d),W(carry));break;
   case 11:out=digitDivOne(r,W(d),W(carry));break;
   case 12:out=digitSetRow(r,x,W(d),W(carry));break;
   case 13:out=digitAddRow(r,x,W(d),W(carry));break;
   case 14:out=digitSubRow(r,x,W(d),W(carry));break;
   case 25:out=digitSetShl(r,x,W(k),W(carry));break;
   case 26:out=digitSetShr(r,x,W(k),W(carry));break;
   case 15:out=digitShl(r,W(k),W(carry));break;
   case 16:out=digitShr(r,W(k),W(carry));break;
   case 17:digitProduct(r,x,y,empty);break;
   case 18:out=digitAugment(r,x,y,empty);break;
   case 19:out=digitLocalRow(a[0],a[xi],W(rs),W(rs+nr),W(xs),W(xs+nx),W(d),W(carry));break;
   case 20:digitLocalMul(a[0],a[xi],a[yi],W(rs),W(rs+nr),W(xs),W(xs+nx),W(ys),W(ys+ny));break;
   case 21:out=digitLocalAug(a[0],a[xi],a[yi],W(rs),W(rs+nr),W(xs),W(xs+nx),W(ys),W(ys+ny));break;
   case 22:out=digitLocalAdd(a[0],a[xi],a[yi],W(rs),W(rs+nr),W(xs),W(xs+nx),W(ys),W(ys+ny),W(carry));break;
   default:return 4;
  }
  alloc=allocations();bytes=stoBytesAlloc-beforeBytes;
  }
  if(ci%17==0)fiStoForceGC();
  printf("%" PRIu64 " %lu %lu",(uint64_t)(uintptr_t)out,alloc,bytes);
  for(unsigned j=0;j<3;++j)for(unsigned i=0;i<counts[j];++i)printf(" %" PRIu64,(uint64_t)(uintptr_t)digitGet(a[j],W(i)));
  putchar('\n');for(unsigned j=0;j<3;++j)free(original[j]);
  stoRemoveRootRegion(a,a+3);stoRemoveRootRegion(&r,&r+1);stoRemoveRootRegion(&empty,&empty+1);
  stoRemoveRootRegion(&x,&x+1);stoRemoveRootRegion(&y,&y+1);
 }
 stoRemoveRootRegion(&warmA,&warmA+1);stoRemoveRootRegion(&warmB,&warmB+1);
 stoRemoveRootRegion(&warmX,&warmX+1);stoRemoveRootRegion(&warmY,&warmY+1);
 return 0;
}
