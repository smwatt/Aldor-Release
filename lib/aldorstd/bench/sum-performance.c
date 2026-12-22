/* Bounded public-operation comparison; no arithmetic implementation is supplied. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <gmp.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
#endif
#ifndef G21_GMP
#include "api.h"
extern unsigned long stoBytesAlloc;
extern void stoWeakRegion(void*,void*,void(*)(void**),void(*)(void));
static void *weakSlot;
static unsigned long collections;
static void collected(void){++collections;}
#endif
static uint64_t ticks(void){
#ifdef __APPLE__
 static mach_timebase_info_data_t scale;
 if(!scale.denom)mach_timebase_info(&scale);
 return (uint64_t)((__uint128_t)mach_absolute_time()*scale.numer/scale.denom);
#else
 struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
#endif
}
static uint64_t cpu(void){struct timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return(uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
#define W(x) ((FiWord)(uintptr_t)(x))
#ifndef G21_GMP
static void words(FiWord r,int natural){
#ifdef G21_MINI
 unsigned long n=(unsigned long)miniCount(r),negative=(unsigned long)miniNegative(r);
#else
 if(natural)r=natInteger(r);
 unsigned long n=((unsigned long)bigBits(r)+63)/64;
 unsigned long negative=(long)bigCmp(r,bigSigned(W(0)))<0;
#endif
 printf("\"negative\":%lu,\"words\":[",negative);
 for(unsigned long i=0;i<n;++i){
#ifdef G21_MINI
  uint64_t d=(uint64_t)miniWord(r,W(i));
#else
  uint64_t d=(uint64_t)bigRadix(r,W(i),W(64));
#endif
  printf("%s\"%016" PRIx64 "\"",i?",":"",d);
 }
 printf("]");
}
#endif
int main(int argc,char **argv){
 if(argc!=5)return 2;
 int op=atoi(argv[1]);unsigned long iterations=strtoul(argv[4],0,10);
 uint64_t started=cpu();(void)ticks();
#ifdef G21_GMP
 mpz_t a,b,r;mpz_init_set_str(a,argv[2],10);mpz_init_set_str(b,argv[3],10);
#ifndef G21_FRESH
 mpz_init(r);
#endif
 /* Establish reusable capacity and warm the selected GMP instruction path. */
 for(unsigned warm=0;warm<256;++warm){
#ifdef G21_FRESH
  mpz_init(r);
#endif
  if(op==0||op==2)mpz_add(r,a,b);else if(op==1||op==3)mpz_sub(r,a,b);else mpz_mul(r,a,b);
#ifdef G21_FRESH
  mpz_clear(r);
#endif
 }
 uint64_t c0=cpu(),t0=ticks();
 for(unsigned long i=0;i<iterations;++i){
#ifdef G21_FRESH
  mpz_init(r);
#endif
  if(op==0||op==2)mpz_add(r,a,b);else if(op==1||op==3)mpz_sub(r,a,b);else mpz_mul(r,a,b);
#ifdef G21_FRESH
  if(i+1<iterations)mpz_clear(r);
#endif
 }
 uint64_t ns=ticks()-t0,cn=cpu()-c0;char *result=mpz_get_str(NULL,10,r);
 printf("{\"iterations\":%lu,\"ns\":%" PRIu64 ",\"cpuNs\":%" PRIu64 ",\"result\":\"%s\",\"mainCpuNs\":%" PRIu64 "}\n",iterations,ns,cn,result,cpu()-started);
 free(result);mpz_clear(a);mpz_clear(b);mpz_clear(r);
#else
 fiInitialiseFpu();G21_INITIALIZE;
 stoWeakRegion(&weakSlot,&weakSlot+1,0,collected);
 volatile FiWord roots[3];
#ifdef G21_MINI
 mpz_t a;mpz_init(a);
 for(int j=0;j<2;++j){
  mpz_set_str(a,argv[j+2],10);int neg=mpz_sgn(a)<0;size_t n=0;
  uint64_t *raw=mpz_export(NULL,&n,-1,sizeof(uint64_t),0,0,a);
  FiArr data=(FiArr)fiArrNewScalar(n*sizeof(uint64_t));
  for(size_t k=0;k<n;++k)((uint64_t*)data)[k]=raw[k];
  roots[j]=miniMake(W(neg),data,W(n));free(raw);
 }
 mpz_clear(a);
#define ADD miniAdd
#define MUL miniMul
#else
 roots[0]=bigParse(W(argv[2]));roots[1]=bigParse(W(argv[3]));
 if(op==2||op==3){roots[0]=bigNatural(roots[0]);roots[1]=bigNatural(roots[1]);}
#define ADD bigAdd
#define MUL bigMul
#endif
 roots[2]=roots[0];
 /* Warm only the selected operation; normal allocation/GC continues afterward. */
 unsigned long n=256;
 for(int pass=0;pass<2;++pass){
  unsigned long before=stoBytesAlloc,gc=collections;
  uint64_t c0=cpu(),t0=ticks();
  switch(op){
  case 0:for(unsigned long i=0;i<n;++i)roots[2]=ADD(roots[0],roots[1]);break;
  case 4:for(unsigned long i=0;i<n;++i)roots[2]=MUL(roots[0],roots[1]);break;
#ifndef G21_MINI
  case 1:for(unsigned long i=0;i<n;++i)roots[2]=bigSub(roots[0],roots[1]);break;
  case 2:for(unsigned long i=0;i<n;++i)roots[2]=natAdd(roots[0],roots[1]);break;
  case 3:for(unsigned long i=0;i<n;++i)roots[2]=natSub(roots[0],roots[1]);break;
#endif
  default:return 3;
  }
  uint64_t ns=ticks()-t0,cn=cpu()-c0;
  if(pass){
   printf("{\"iterations\":%lu,\"ns\":%" PRIu64 ",\"cpuNs\":%" PRIu64 ",\"bytes\":%lu,\"collections\":%lu,",n,ns,cn,stoBytesAlloc-before,collections-gc);
   words(roots[2],op==2||op==3);
   printf(",\"mainCpuNs\":%" PRIu64 "}\n",cpu()-started);
  }
  n=iterations;
 }
#endif
 return 0;
}
