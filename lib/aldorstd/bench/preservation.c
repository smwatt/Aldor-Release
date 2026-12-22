#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <gmp.h>
#include "entry.h"
#include "init.h"
#define W(n) ((FiWord)(uintptr_t)(n))
#define U(n) ((uint64_t)(uintptr_t)(n))
extern unsigned long stoBytesAlloc;
extern void stoWeakRegion(void*,void*,void(*)(void**),void(*)(void));
static void *weakSlot;static unsigned long collections;
static void collected(void){++collections;}
static volatile uint64_t sink;
static uint64_t ticks(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return(uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static uint64_t state=150013;
static uint64_t word(void){state^=state<<13;state^=state>>7;state^=state<<17;return state;}
static void fail(const char*s){fprintf(stderr,"FAIL %s\n",s);exit(3);}
static void checkInteger(FiBox x,mpz_srcptr z){
 if((((intptr_t)bCmp(x,bSmall(W(0))))>0)-(((intptr_t)bCmp(x,bSmall(W(0))))<0)!=mpz_sgn(z))fail("public sign");
 size_t n=(mpz_sizeinbase(z,2)+63)/64;uint64_t *v=calloc(n,8);size_t used=0;mpz_export(v,&used,-1,8,0,0,z);
 for(size_t i=0;i<n;i++)if(U(bBits(x,W(64*i),W(64)))!=v[i])fail("public value");
 if(U(bBits(x,W(64*n),W(64))))fail("public high zero");free(v);
}
int main(int argc,char**argv){
 if(argc!=3||sizeof(mp_limb_t)!=8)return 2;unsigned mode=strtoul(argv[1],0,10);size_t n=strtoull(argv[2],0,10);taskInit();
 stoWeakRegion(&weakSlot,(&weakSlot)+1,0,collected);
 size_t m=mode==4?n/2:n,nr=n+m;
 mp_limb_t *a=calloc(n+1,8),*b=calloc(m+1,8),*expected=calloc(nr+1,8);for(size_t i=0;i<n;i++)a[i]=word();for(size_t i=0;i<m;i++)b[i]=word();a[n-1]|=UINT64_C(1)<<63;b[m-1]|=UINT64_C(1)<<63;
 FiWord aa=bArray(W(n)),bb=bArray(W(m)),rr=bArray(W(nr));
 FiWord aw=bWords(W(n)),bw=bWords(W(m));
 for(size_t i=0;i<n;i++){bPut(aa,W(i),W(a[i]));bWordPut(aw,W(i),W(a[i]));}
 for(size_t i=0;i<m;i++){bPut(bb,W(i),W(b[i]));bWordPut(bw,W(i),W(b[i]));}
 FiWord xs=bRO(aa,W(0),W(n)),ys=bRO(bb,W(0),W(m)),rs=bRW(rr,W(0),W(nr)),rowSpan=bRW(rr,W(0),W(n));
 FiBox x=bFrom(aw),y=bFrom(bw),out=x;FiWord groups=0;
 mpz_t za,zb,zr;mpz_inits(za,zb,zr,NULL);mpz_import(za,n,-1,8,0,0,a);mpz_import(zb,m,-1,8,0,0,b);
 FiWord ww=0,ws=0,qa=0,ra=0,qs=0,rems=0;size_t nw=0,it=1;uint64_t carry=0;
 if(mode<=2){bConfigure(W(mode==2?2:1));nw=U(bMulSize(W(n),W(m)));ww=bArray(W(nw));ws=bRW(ww,W(0),W(nw));it=mode==0?20000:mode==1?20:1;mpz_mul(zr,za,zb);mpz_export(expected,NULL,-1,8,0,0,zr);}
 if(mode==3){it=100;mpz_add(zr,za,zb);}
 if(mode==4){it=30;nw=U(bDivSize(W(n),W(m)));ww=bArray(W(nw));ws=bRW(ww,W(0),W(nw));qa=bArray(W(n+1));ra=bArray(W(m));qs=bRW(qa,W(0),W(n+1));rems=bRW(ra,W(0),W(m));mpz_tdiv_q(zr,za,zb);}
 if(mode==5){it=20;groups=bRadix(x);}
 if(mode==6){it=20;groups=bRadix(x);}
 if(mode==7){it=100;mpz_sub(zr,za,zb);}
 if(mode==8||mode==9){it=1000000;x=bSmall(W(17));y=bSmall(W(1));}
 for(int sample=-1;sample<7;sample++){
  if(mode==0)for(size_t i=0;i<nr;i++)bPut(rr,W(i),W(0));
  unsigned long before=stoBytesAlloc,gcBefore=collections;uint64_t start=ticks();
  if(mode==0)for(size_t j=0;j<it;j++)carry=U(bRow(rowSpan,xs,W(3)));
  if(mode==1||mode==2)for(size_t j=0;j<it;j++)bMul(rs,xs,ys,ws);
  if(mode==3)for(size_t j=0;j<it;j++)out=bAdd(x,y);
  if(mode==4)for(size_t j=0;j<it;j++)bDiv(qs,rems,xs,ys,ws);
  if(mode==5)for(size_t j=0;j<it;j++)groups=bRadix(x);
  if(mode==6)for(size_t j=0;j<it;j++)out=bBack(groups);
  if(mode==7)for(size_t j=0;j<it;j++)out=bSub(x,y);
  if(mode==8||mode==9)out=bImmediate(x,y,W(it),W(mode==9));
  uint64_t elapsed=ticks()-start;unsigned long bytes=stoBytesAlloc-before;
  if(mode<=2||mode==4||mode>=8)if(sample>=0&&bytes)fail("prepared/immediate allocation");
  if(mode==0){memset(expected,0,n*8);uint64_t c=0;for(size_t j=0;j<it;j++)c=mpn_addmul_1(expected,a,n,3);if(c!=carry)fail("carry");for(size_t i=0;i<n;i++)if(U(bGet(rr,W(i)))!=expected[i])fail("row");sink=carry;}
  if(mode==1||mode==2)for(size_t i=0;i<nr;i++)if(U(bGet(rr,W(i)))!=expected[i])fail("product");
  if(mode==3||mode==7)checkInteger(out,zr);
  if(mode==4){size_t used=0;memset(expected,0,(nr+1)*8);mpz_export(expected,&used,-1,8,0,0,zr);for(size_t i=0;i<n+1;i++)if(U(bGet(qa,W(i)))!=expected[i])fail("quotient");}
  if(mode==5){if((intptr_t)bCmp(bBack(groups),x))fail("radix out");sink=U(bLength(groups));}
  if(mode==6){if((intptr_t)bCmp(out,x))fail("radix in");sink=U(bBits(out,W(0),W(64)));}
  if(mode>=8){FiBox ref=bSmall(W(mode==8?17+it:17));if((intptr_t)bCmp(out,ref))fail("immediate");sink=U(bBits(out,W(0),W(48)));}
  if(sample>=0)printf("SAMPLE %u %zu %d %zu %"PRIu64" %lu %zu %lu\n",mode,n,sample,it,elapsed,bytes,nw,collections-gcBefore);
 }
 puts("PASS preservation values and allocation contracts");return 0;
}
