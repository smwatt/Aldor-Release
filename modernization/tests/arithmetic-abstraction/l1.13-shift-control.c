/* Independent fixture: raw noncanonical narrow carriers and every count edge. */
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include "foam_c.h"
static unsigned readsA,readsS;
static uint64_t av,sv;
static uint64_t nextA(void){++readsA;return av;}
static uint64_t nextS(void){++readsS;return sv;}
#define CASE(W,T) case W: \
 left=foamc_Bits##W##_ShL((T)nextA(),nextS()); \
 right=foamc_Bits##W##_ShR((T)nextA(),nextS());break
int main(void){unsigned w;uint64_t a,s;while(scanf("%u %" SCNu64 " %" SCNu64,&w,&a,&s)==3){
 av=a;sv=s;readsA=readsS=0;uint64_t left=0,right=0;
 switch(w){CASE(1,FiBits1);CASE(2,FiBits2);CASE(4,FiBits4);CASE(8,FiBits8);CASE(16,FiBits16);CASE(32,FiBits32);CASE(64,FiBits64);default:return 3;}
 if(readsA!=2||readsS!=2)return 4;
 unsigned container=w<=8?8:w;uint64_t carrier=container==64?a:a&((UINT64_C(1)<<container)-1);
 uint64_t refL=foamc_bits_shl_count(foamc_make(carrier,0),s,w).lo;
 uint64_t refR=foamc_bits_shr_count(foamc_make(carrier,0),s,w).lo;
 if(left!=refL||right!=refR)return 5;
 printf("%" PRIu64 " %" PRIu64 "\n",left,right);
 }
 FiBits128 v=foamc_make(1,2);FiBits128 z=foamc_Bits128_ShL(v,128);
 if(z.lo||z.hi)return 6;return 0;
}
