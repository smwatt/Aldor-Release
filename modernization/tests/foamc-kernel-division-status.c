/* Status success is a no-op; retain every argument effect and error boundary. */
#ifdef __cplusplus
extern "C" {
#endif
extern void observed_raise(unsigned long) __attribute__((__noreturn__));
#ifdef __cplusplus
}
#endif
#define foamc_require_status observed_status
#define fiRaiseException observed_raise
#include "foamc_adapter.h"
#undef fiRaiseException
#undef foamc_require_status
#include <setjmp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static jmp_buf recovery;
static unsigned checks, calls, effects;
static foamc_status last_status;
static const char *last_reason;
void observed_status(foamc_status status) { ++calls; last_status=status; }
void observed_raise(unsigned long reason) {
    last_reason=(const char *)reason;
    longjmp(recovery,1);
}
#define VERIFY(condition) do { ++checks; if(!(condition)) { \
    fprintf(stderr,"FAIL division status line %d check %u\n",__LINE__,checks); \
    exit(2); } } while(0)
static FiBits64 effect(FiBits64 value) { ++effects; return value; }
/* External entries make the native constant-divisor output inspectable too. */
FiBits64 half(FiBits64 value) { return foamc_Nat64_Quo(value,2); }
FiBits64 low_word_half(FiBits64 value) {
    return foamc_Nat64_Rem(value,UINT64_C(4294967296));
}
FiBits64 word_quotient(FiBits64 a,FiBits64 b) { return foamc_Nat64_Quo(a,b); }
FiBits64 word_remainder(FiBits64 a,FiBits64 b) { return foamc_Nat64_Rem(a,b); }
/* Python exact-integer reference values, including both full-word high bits. */
static const struct { FiBits64 a,b,q,r; } word_cases[] = {
    {UINT64_C(0),UINT64_C(1),UINT64_C(0),UINT64_C(0)},
    {UINT64_C(18446744073709551615),UINT64_C(1),UINT64_C(18446744073709551615),UINT64_C(0)},
    {UINT64_C(18446744073709551615),UINT64_C(2),UINT64_C(9223372036854775807),UINT64_C(1)},
    {UINT64_C(18446744073709551615),UINT64_C(3),UINT64_C(6148914691236517205),UINT64_C(0)},
    {UINT64_C(9223372036854775808),UINT64_C(1),UINT64_C(9223372036854775808),UINT64_C(0)},
    {UINT64_C(9223372036854775808),UINT64_C(3),UINT64_C(3074457345618258602),UINT64_C(2)},
    {UINT64_C(9223372036854775808),UINT64_C(18446744073709551615),UINT64_C(0),UINT64_C(9223372036854775808)},
    {UINT64_C(18446744073709551615),UINT64_C(9223372036854775808),UINT64_C(1),UINT64_C(9223372036854775807)},
    {UINT64_C(18446744073709551615),UINT64_C(18446744073709551615),UINT64_C(1),UINT64_C(0)},
    {UINT64_C(18446744073709551615),UINT64_C(4294967297),UINT64_C(4294967295),UINT64_C(0)},
    {UINT64_C(140737488355328),UINT64_C(2147483647),UINT64_C(65536),UINT64_C(65536)},
    {UINT64_C(18446744073709551614),UINT64_C(18446744073709551615),UINT64_C(0),UINT64_C(18446744073709551614)},
    {UINT64_C(9223372036854775807),UINT64_C(4294967297),UINT64_C(2147483647),UINT64_C(2147483648)},
    {UINT64_C(1),UINT64_C(18446744073709551615),UINT64_C(0),UINT64_C(1)}
};
int main(void) {
    volatile foamc_status success=FOAMC_OK;
    foamc_require_division_status(success);
    VERIFY(calls==0);
    VERIFY(half(UINT64_MAX)==UINT64_MAX/2);
    VERIFY(low_word_half(UINT64_MAX)==UINT32_MAX);
    VERIFY(calls==0);
    VERIFY(foamc_Nat64_Quo(effect(UINT64_MAX),effect(3))==UINT64_MAX/3);
    VERIFY(effects==2);
    (void)foamc_Nat64_Rem(effect(UINT64_MAX),effect(3));
    VERIFY(effects==4);
    VERIFY(calls==0);
    {
        FiBits64 both=0;
        foamc_Nat64_Div(UINT64_MAX,3,&both,&both);
        VERIFY(both==UINT64_MAX%3);
        foamc_Nat64_Div(UINT64_MAX,3,0,0);
        VERIFY(calls==0);
    }
    {
        unsigned i;
        for(i=0;i<sizeof word_cases/sizeof word_cases[0];++i) {
            volatile FiBits64 a=word_cases[i].a,b=word_cases[i].b;
            VERIFY(word_quotient(a,b)==word_cases[i].q);
            VERIFY(word_remainder(a,b)==word_cases[i].r);
        }
        VERIFY(calls==0);
    }
    {
        const foamc_status statuses[]={FOAMC_DIVIDE_BY_ZERO,FOAMC_BAD_ARGUMENT,FOAMC_OVERFLOW};
        const char *reasons[]={"FOAM-DIVISION-BY-ZERO", "FOAM-CHAIN64-DIVSTEP-PRECONDITION", "FOAM-DIVISION-OVERFLOW"};
        unsigned i;
        for(i=0;i<3;++i) {
            last_reason=0;
            if(!setjmp(recovery)) {
                foamc_require_division_status(statuses[i]);
                VERIFY(0);
            }
            VERIFY(last_reason && !strcmp(last_reason,reasons[i]));
            VERIFY(calls==0);
        }
    }
    last_reason=0;
    if(!setjmp(recovery)) {
        (void)foamc_Nat64_Quo(effect(7),effect(0));
        VERIFY(0);
    }
    VERIFY(effects==6);
    VERIFY(last_reason && !strcmp(last_reason,"FOAM-DIVISION-BY-ZERO"));
    VERIFY(calls==0);
    last_reason=0;
    if(!setjmp(recovery)) {
        (void)word_remainder(effect(7),effect(0));
        VERIFY(0);
    }
    VERIFY(effects==8);
    VERIFY(last_reason && !strcmp(last_reason,"FOAM-DIVISION-BY-ZERO"));
    VERIFY(calls==0);
    foamc_require_division_status(FOAMC_BAD_WIDTH);
    VERIFY(calls==1 && last_status==FOAMC_BAD_WIDTH);
    printf("PASS %u division status checks\n",checks);
    return 0;
}
