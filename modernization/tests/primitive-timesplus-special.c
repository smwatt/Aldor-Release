/* D011 runtime interface tests. Compile as strict C99 with contraction off. */
#include "foam_c.h"
#include <float.h>
#ifdef FOAMC_TEST_CYGWIN_FMA
#include <fenv.h>
#include <sys/wait.h>
#include <unistd.h>
#endif
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

struct single_case { const char *name; float a,b,c,expected; int nan; };
struct double_case { const char *name; double a,b,c,expected; int nan; };
#define CASES(T,DELTA,TINY,NORMAL,MAXIMUM) \
    {"fusion",1+DELTA,1-DELTA,-1,-(DELTA*DELTA),0}, \
    {"subnormal",TINY,1,0,TINY,0}, \
    {"subnormal-round",TINY,0.5,TINY,2*TINY,0}, \
    {"underflow-tie",TINY,0.5,0,0,0}, \
    {"normal-boundary",NORMAL,1,-TINY,NORMAL-TINY,0}, \
    {"cancel",1,1,-1,0,0}, \
    {"overflow-cancel",MAXIMUM,2,-MAXIMUM,MAXIMUM,0}, \
    {"overflow",MAXIMUM,2,MAXIMUM,INFINITY,0}, \
    {"negative-zero",-0.0,1,-0.0,-0.0,0}, \
    {"mixed-zero",-0.0,1,0.0,0.0,0}, \
    {"infinity",INFINITY,2,1,INFINITY,0}, \
    {"negative-infinity",-INFINITY,2,-1,-INFINITY,0}, \
    {"nan-input",NAN,1,1,0,1}, \
    {"invalid-product",0,INFINITY,1,0,1}, \
    {"invalid-sum",INFINITY,1,-INFINITY,0,1}

static const struct single_case singles[] = {
    CASES(float,0x1p-13f,0x1p-149f,FLT_MIN,FLT_MAX)
};
static const struct double_case doubles[] = {
#ifdef FOAMC_TEST_CYGWIN_FMA
    {"tie-even",1,0x1p-53,1,1,0},
    {"tie-odd",1,0x1.8p-52,1,0x1.0000000000002p0,0},
#endif
    CASES(double,0x1p-27,0x1p-1074,DBL_MIN,DBL_MAX)
};

int main(void)
{
    unsigned i; int failed=0;
#ifdef FOAMC_TEST_CYGWIN_FMA
    int rounding=fegetround();
#endif
    if (FLT_RADIX!=2 || FLT_MANT_DIG!=24 || DBL_MANT_DIG!=53) {
        fprintf(stderr,"unsupported test floating format\n"); return 2;
    }
    for (i=0;i<sizeof(singles)/sizeof(singles[0]);i++) {
        const struct single_case *v=&singles[i];
        volatile float a=v->a,b=v->b,c=v->c;
        float actual=fiSFloTimesPlus(a,b,c);
        int pass=v->nan ? isnan(actual) : memcmp(&actual,&v->expected,sizeof(actual))==0;
        printf("F single %s %s\n",v->name,pass?"true":"false"); failed+=!pass;
    }
    for (i=0;i<sizeof(doubles)/sizeof(doubles[0]);i++) {
        const struct double_case *v=&doubles[i];
        volatile double a=v->a,b=v->b,c=v->c;
        double actual=fiDFloTimesPlus(a,b,c);
        int pass=v->nan ? isnan(actual) : memcmp(&actual,&v->expected,sizeof(actual))==0;
        printf("F double %s %s\n",v->name,pass?"true":"false"); failed+=!pass;
#ifdef FOAMC_TEST_CYGWIN_FMA
        actual=foamc_f64_fma(a,b,c);
        pass=v->nan ? isnan(actual) : memcmp(&actual,&v->expected,sizeof(actual))==0;
        printf("F inline %s %s\n",v->name,pass?"true":"false"); failed+=!pass;
        actual=fiDFloRTimesPlus(a,b,c,fiRoundNearest());
        pass=v->nan ? isnan(actual) : memcmp(&actual,&v->expected,sizeof(actual))==0;
        printf("F rounded %s %s\n",v->name,pass?"true":"false"); failed+=!pass;
#endif
    }
#ifdef FOAMC_TEST_CYGWIN_FMA
    /* The legacy direction is applied to the already fused result. */
    {
        volatile double a=1+0x1p-27, b=1-0x1p-27, c=-1;
        /* At -2^-54 the legacy step toward zero spans two smaller ulps. */
        const double up=-0x1.ffffffffffffep-55, down=-0x1.0000000000001p-54;
        const int directions[]={fiRoundUp(),fiRoundDown(),fiRoundZero()};
        for (i=0;i<sizeof(directions)/sizeof(directions[0]);i++) {
            double expected=directions[i]==fiRoundDown() ? down : up;
            double actual=fiDFloRTimesPlus(a,b,c,directions[i]);
            int pass=actual==expected;
            printf("F direction %d %s\n",directions[i],pass?"true":"false");
            failed+=!pass;
        }
    }
    /* Both the inline and runtime caches are warm in the parent. */
    {
        int status=0, pass;
        pid_t child=fork();
        if (child==0) {
            volatile double a=1+0x1p-27, b=1-0x1p-27;
            _exit(foamc_f64_fma(a,b,-1)!=-0x1p-54 ||
                  fiDFloTimesPlus(a,b,-1)!=-0x1p-54);
        }
        pass=child>0 && waitpid(child,&status,0)==child &&
             WIFEXITED(status) && WEXITSTATUS(status)==0;
        printf("F fork child %s\n",pass?"true":"false");
        failed+=!pass;
    }
    printf("F rounding preserved %s\n",fegetround()==rounding?"true":"false");
    failed+=fegetround()!=rounding;
#endif
    return failed ? 1:0;
}
