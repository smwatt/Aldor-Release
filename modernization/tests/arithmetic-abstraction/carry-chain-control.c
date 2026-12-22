/* Diagnostic C controls only. No Aldor variant calls these functions. */
#include <stdint.h>
#include <stdio.h>
#include "foam_c.h"
#define ADAPT(i) foamc_Chain64_AddStep(c,a[i],b[i],&v[i],&c)
#define STORE() r[0]=v[0];r[1]=v[1];r[2]=v[2];r[3]=v[3]
uint64_t adapterFour(const uint64_t *a,const uint64_t *b,uint64_t *r){
 uint64_t c=0,v[4];ADAPT(0);ADAPT(1);ADAPT(2);ADAPT(3);STORE();return c;
}
uint64_t maskedFour(const uint64_t *a,const uint64_t *b,uint64_t *r){
 uint64_t c=0,v[4];ADAPT(0);c&=1;ADAPT(1);c&=1;ADAPT(2);c&=1;ADAPT(3);c&=1;STORE();return c;
}
#define CLANG_ADD(i) v[i]=__builtin_addcll(a[i],b[i],c,&c)
uint64_t clangFour(const uint64_t *a,const uint64_t *b,uint64_t *r){
 unsigned long long c=0;uint64_t v[4];CLANG_ADD(0);CLANG_ADD(1);CLANG_ADD(2);CLANG_ADD(3);STORE();return c;
}
static uint64_t state=UINT64_C(0x359e12bca4567801);
static uint64_t randomWord(void){state^=state<<13;state^=state>>7;state^=state<<17;return state;}
int main(void){
 size_t checks=0;
 for(size_t test=0;test<100000;test++){
  uint64_t a[4],b[4],expected[4],r[4],carry=0;
  for(size_t i=0;i<4;i++){a[i]=test%7?randomWord():UINT64_MAX;b[i]=test%11?randomWord():UINT64_MAX;__uint128_t t=(__uint128_t)a[i]+b[i]+carry;expected[i]=t;carry=t>>64;}
  uint64_t (*functions[])(const uint64_t*,const uint64_t*,uint64_t*)={adapterFour,maskedFour,clangFour};
  for(size_t f=0;f<3;f++){
   if(functions[f](a,b,r)!=carry)return 2;for(size_t i=0;i<4;i++)if(r[i]!=expected[i])return 3;checks++;
  }
 }
 printf("PASS carry lowering controls: %zu checked four-digit additions; FAIL=0 SKIP=0\n",checks);return 0;
}
