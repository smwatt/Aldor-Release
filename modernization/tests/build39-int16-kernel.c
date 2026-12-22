/* Build 39: independent wide-integer oracle for the 16-bit runtime slice. */
#include "foam_c.h"
#include <stdio.h>
#include <stdlib.h>
static unsigned long checks;
static void equal(uint16_t actual, int64_t expected) {
    ++checks;
    if (actual != (uint16_t)expected) {
        fprintf(stderr,"check %lu: got %u expected %u\n",checks,actual,(uint16_t)expected);
        exit(1);
    }
}
static int64_t signed16(uint16_t x) {return x<32768 ? x : (int64_t)x-65536;}
static int64_t clamp(int64_t x,int s) {
    int64_t lo=s?-32768:0,hi=s?32767:65535;
    return x<lo?lo:x>hi?hi:x;
}
static void pair(uint16_t a,uint16_t b) {
    int s,m;
    for(s=0;s<2;++s) {
        int64_t x=s?signed16(a):a,y=s?signed16(b):b;
        for(m=0;m<2;++m) {
            foamc_signedness sign=s?FOAMC_SIGNED:FOAMC_UNSIGNED;
            foamc_arithmetic_mode mode=m?FOAMC_SATURATE:FOAMC_WRAP;
            equal(foamc_i16_add(a,b,sign,mode).value,m?clamp(x+y,s):x+y);
            equal(foamc_i16_sub(a,b,sign,mode).value,m?clamp(x-y,s):x-y);
            equal(foamc_i16_mul(a,b,sign,mode).value,m?clamp(x*y,s):x*y);
        }
        equal(s?foamc_Int16_Min(a,b):foamc_Nat16_Min(a,b),x<y?x:y);
        equal(s?foamc_Int16_Max(a,b):foamc_Nat16_Max(a,b),x>y?x:y);
        {
            foamc_i16_division d;uint16_t r;
            foamc_status status=foamc_i16_div(a,b,s?FOAMC_SIGNED:FOAMC_UNSIGNED,&d);
            ++checks;
            if (status!=(y==0?FOAMC_DIVIDE_BY_ZERO:s&&x==-32768&&y==-1?FOAMC_OVERFLOW:FOAMC_OK))exit(2);
            if(status==FOAMC_OK) {
                equal(d.quotient,x/y);equal(d.remainder,x%y);
                equal(s?foamc_Int16_Quo(a,b):foamc_Nat16_Quo(a,b),x/y);
                equal(s?foamc_Int16_Rem(a,b):foamc_Nat16_Rem(a,b),x%y);
            }
            status=foamc_i16_mod(a,b,s?FOAMC_SIGNED:FOAMC_UNSIGNED,&r);
            ++checks;if(status!=(y==0?FOAMC_DIVIDE_BY_ZERO:FOAMC_OK))exit(3);
            if(status==FOAMC_OK) {
                int64_t den=y<0?-y:y,expected=x%den;if(expected<0)expected+=den;
                equal(r,expected);equal(s?foamc_Int16_Mod(a,b):foamc_Nat16_Mod(a,b),expected);
            }
        }
    }
}
/* Assembly is inspected against the obvious native expression at -O3. */
uint16_t probe16(uint16_t a,uint16_t b) {return foamc_Int16_Mul(a,b);}
uint16_t native16(uint16_t a,uint16_t b) {return (uint16_t)((uint32_t)a*b);}
int main(void) {
    static const uint16_t edge[]={0,1,2,3,127,128,255,256,32766,32767,32768,32769,65533,65534,65535};
    uint32_t i,j,state=390016;
    for(i=0;i<65536;++i) {
        int64_t x=signed16((uint16_t)i),a=x<0?-x:x;
        equal(foamc_Int16_Neg((uint16_t)i),-x);
        equal(foamc_Int16_NegSat((uint16_t)i),clamp(-x,1));
        equal(foamc_Int16_Abs((uint16_t)i),a);
        equal(foamc_Int16_AbsSat((uint16_t)i),clamp(a,1));
    }
    for(i=0;i<sizeof edge/sizeof *edge;++i)for(j=0;j<sizeof edge/sizeof *edge;++j)pair(edge[i],edge[j]);
    for(i=0;i<20000;++i) {
        uint16_t a,b;state=state*1664525u+1013904223u;a=(uint16_t)(state>>16);
        state=state*1664525u+1013904223u;b=(uint16_t)(state>>16);pair(a,b);
    }
    printf("INT16_ORACLE PASS=%lu FAIL=0 SKIP=0\n",checks);return 0;
}
