#include "foam_c.h"
#include <stdio.h>
#include <stdint.h>
#include <string.h>
static unsigned long requests,requested;
static double *countedRec(unsigned long n,int code){requests++;requested+=n;return fi0RecAlloc(n,code);}
#define fi0RecAlloc countedRec
struct NumericBox { FiDFlo X0_double; };
#include "numeric.c"
#undef fi0RecAlloc
extern unsigned long stoBytesAlloc;
static uint64_t bits(double x){uint64_t b;memcpy(&b,&x,8);return b;}
int main(void){
 @FMT@ input;unsigned i,j,mode;unsigned long before,delta;long n;double result,x;volatile double expected;
 uint64_t words[]={0,UINT64_C(0x8000000000000000),1,UINT64_C(0x8000000000000001),UINT64_C(0x0010000000000000),UINT64_C(0x7fefffffffffffff),UINT64_C(0xffefffffffffffff),UINT64_C(0x3fe0000000000000),UINT64_C(0x7ff0000000000000),UINT64_C(0xfff0000000000000),UINT64_C(0x7ff8000000000042),UINT64_C(0x7ff0000000000042)};
 fiInitialiseFpu();INIT__0_numeric();fiCall0(void,@INIT@);
 input.X0_double=0.5;
 for(j=0;j<5;j++){(void)@BOXED@( @BENV@,8,(FiWord)&input);(void)@RAW@( @RENV@,8,(FiWord)&input);}
 for(mode=0;mode<2;mode++)for(i=0;i<sizeof(words)/sizeof(words[0]);i++)for(j=0;j<4;j++){
  n=j==3?8:j;memcpy(&x,&words[i],8);input.X0_double=x;expected=0.0;
  {long k;for(k=0;k<n;k++)expected=expected+x;}
  requests=requested=0;before=stoBytesAlloc;
  if(mode==0){FiWord box=@BOXED@( @BENV@,(FiWord)n,(FiWord)&input);result=((@FMT@*)box)->X0_double;}
  else result=@RAW@( @RENV@,(FiWord)n,(FiWord)&input);
  delta=stoBytesAlloc-before;
  if(bits(result)!=bits(expected)){printf("VALUE FAIL mode=%u word=%u n=%ld actual=%016llx expected=%016llx\n",mode,i,n,(unsigned long long)bits(result),(unsigned long long)bits(expected));return 1;}
  if(@Q@==3 && (requests!=(mode==0?1UL:0UL)||requested!=(mode==0?8UL:0UL)||delta!=(mode==0?8UL:0UL))){printf("ALLOCATION FAIL %lu %lu %lu\n",requests,requested,delta);return 2;}
 }
 puts("DOUBLEFLOAT PASS values=96");return 0;
}
