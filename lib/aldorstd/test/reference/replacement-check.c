/* Generated entry declarations are included deliberately: tests exercise the
 * actual native SFlo/DFlo ABI, not guessed word-carrier function prototypes. */
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <gmp.h>
#include "replacement-entry.c"
#include "entry-init.h"
#ifndef STRICT_ALLOC
#define STRICT_ALLOC 1
#endif
#define W(x) ((FiWord)(uintptr_t)(x))
extern unsigned long storageCounts[32],storageBytes,stoBytesAlloc;
extern void storageReset(void);
static unsigned long objects(void){unsigned long n=0;for(unsigned i=0;i<32;++i)n+=storageCounts[i];return n;}
static FiBox integer(mpz_t x){size_t n=0;uint16_t*a=calloc((mpz_sizeinbase(x,2)+15)/16,2);mpz_export(a,&n,-1,2,0,0,x);FiBox v=l11FromU16(W(mpz_sgn(x)<0),(FiArr)a,W(n));free(a);return v;}
static int equal(FiBox v,mpz_t expected){size_t n=(uintptr_t)l11U16Length(v);uint16_t*a=calloc(n+4,2);a[0]=a[1]=a[n+2]=a[n+3]=0x5a71;FiWord neg,used;
 unsigned long before=stoBytesAlloc;l11WriteU16((FiArr)(a+2),W(n),v,&neg,&used);if((STRICT_ALLOC&&stoBytesAlloc!=before)||(uintptr_t)used!=n||a[0]!=0x5a71||a[1]!=0x5a71||a[n+2]!=0x5a71||a[n+3]!=0x5a71){fprintf(stderr,"unpack extent/allocation failure n=%zu used=%zu bytes=%lu\n",n,(size_t)used,stoBytesAlloc-before);return 0;}
 mpz_t got;mpz_init(got);mpz_import(got,n,-1,2,0,0,a+2);if((uintptr_t)neg)mpz_neg(got,got);int ok=mpz_cmp(got,expected)==0;if(!ok)gmp_fprintf(stderr,"got=%Zx expected=%Zx\n",got,expected);free(a);mpz_clear(got);return ok;}
extern int INIT__0_rtexns(void);extern FiClos G_UGN5B_rtexns;
int main(int argc,char**argv){INIT__0_rtexns();fiCall0(void,G_UGN5B_rtexns);fiInitialiseFpu();entryInitialize();
 /* Force all tested domain exports before per-operation allocation accounting. */
 FiBox zero=l11Word(W(0));(void)l11FromBits(W(0),W(0),W(0));(void)l11ToBits(zero,W(0),W(5));
 uint16_t warm[8]={65535,65535,65535,65535,65535,65535,65535,65535},tmp[8];FiWord wn,ws;FiBox warmValue=l11FromU16(W(1),(FiArr)warm,W(8));l11WriteU16((FiArr)tmp,W(8),warmValue,&ws,&wn);
 if(argc>1){unsigned code=strtoul(argv[1],0,10);FiBool ok;FiWord exception;fiVoidBlock(ok,exception,{
  if(code==0)(void)l11FromBits(W(UINT64_C(0x7ff0000000000000)),W(1),W(0));
  if(code==1)(void)l11FromBits(W(UINT64_C(0x7fc00000)),W(0),W(1));
  if(code==2)(void)l11FromBits(W(0),W(0),W(6));
  if(code==3)(void)l11FromU16(W(0),(FiArr)0,W(UINT64_MAX));
  if(code==4){uint16_t a[1];FiWord n;FiWord s;l11WriteU16((FiArr)a,W(0),zero,&s,&n);}
  if(code==5){mpz_t v;mpz_init_set_ui(v,1);mpz_mul_2exp(v,v,20000);(void)l11ToBits(integer(v),W(1),W(5));}
  });if(!ok)return 0;fputs("ERROR WAS NOT REJECTED\n",stderr);return 90;
 }
 unsigned op,wide,mode,padding;char input[32768],answer[32768];unsigned checks=0;
 while(scanf("%u %u %u %u %32767s %32767s",&op,&wide,&mode,&padding,input,answer)==6){
  mpz_t x,e;mpz_inits(x,e,NULL);if(mpz_set_str(x,input,16)||mpz_set_str(e,answer,16))return 1;
  FiBox result=zero;uint64_t bits=mpz_get_ui(x),out=0;unsigned long bytes,objs;
  if(op==0){size_t n=mpz_sgn(x)?(mpz_sizeinbase(x,2)+15)/16:0;n+=padding;uint16_t*a=calloc(n+4,2);a[0]=a[1]=a[n+2]=a[n+3]=0x5a71;size_t used=0;mpz_export(a+2,&used,-1,2,0,0,x);uint16_t*copy=malloc((n+4)*2);memcpy(copy,a,(n+4)*2);
   storageReset();unsigned long before=stoBytesAlloc;result=l11FromU16(W(mpz_sgn(x)<0),(FiArr)(a+2),W(n));bytes=stoBytesAlloc-before;objs=objects();
   if(memcmp(copy,a,(n+4)*2)||!equal(result,e)||(STRICT_ALLOC&&objs>1)){fprintf(stderr,"U16 row=%u n=%zu objects=%lu bytes=%lu\n",checks,n,objs,bytes);return 2;}free(a);free(copy);
  }else if(op==1||op==3||op==4){storageReset();unsigned long before=stoBytesAlloc;
   result=op==1?l11FromBits(W(bits),W(wide),W(mode)):op==3?l11MantissaBits(W(bits),W(wide)):l11ExponentBits(W(bits),W(wide));bytes=stoBytesAlloc-before;objs=objects();
   if(!equal(result,e)||(STRICT_ALLOC&&objs>1))return 3;
   if(op==1&&mode<=4){float f;double d;uint32_t small=(uint32_t)bits;memcpy(&f,&small,4);memcpy(&d,&bits,8);
    FiBox raw=wide?l11DFloRound(d,(FiBits64)mode):l11SFloRound(f,(FiBits64)mode);if(!equal(raw,e))return 4;
    if(mode==0){raw=wide?l11DFloTruncate(d):l11SFloTruncate(f);if(!equal(raw,e))return 5;}
   }
  }else if(op==2){result=integer(x);storageReset();unsigned long before=stoBytesAlloc;out=(uintptr_t)l11ToBits(result,W(wide),W(mode));bytes=stoBytesAlloc-before;objs=objects();
   if(out!=mpz_get_ui(e)||(STRICT_ALLOC&&(objs||bytes)))return 6;
   if(mode==5){uint64_t actual=0;if(wide){double d=l11ToDFlo(result);memcpy(&actual,&d,8);}else{float f=l11ToSFlo(result);uint32_t t;memcpy(&t,&f,4);actual=t;}if(actual!=out)return 7;}
  }else return 8;
  ++checks;printf("ROW %u %lu %lu\n",op,objs,bytes);mpz_clears(x,e,NULL);
 }
 printf("PASS replacement values %u\n",checks);return 0;
}
