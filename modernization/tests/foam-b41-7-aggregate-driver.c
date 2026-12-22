/* B41.7: compile beside generated aggregate-loops.c, preserving exact C types. */
#include "aggregate-loops.c"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static double cpu(void){struct timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return t.tv_sec+1e-9*t.tv_nsec;}
int main(int argc,char **argv){
    if(argc!=5)return 2;const char *mode=argv[1];
    uint64_t n=strtoull(argv[2],0,10),rounds=strtoull(argv[3],0,10),seed=strtoull(argv[4],0,10);
    if(n>65536||rounds>100000000||seed>10000)return 2;
    fiInitialiseFpu();b417ArrRun(1,0,seed);b417GarRun(1,0,seed);b417HetRun(0,seed);b417PairRun(0,seed);
    double t=cpu();uint64_t got;
    if(!strcmp(mode,"Arr"))got=b417ArrRun(n,rounds,seed);
    else if(!strcmp(mode,"Gar"))got=b417GarRun(n,rounds,seed);
    else if(!strcmp(mode,"Het"))got=b417HetRun(rounds,seed);
    else if(!strcmp(mode,"Pair"))got=b417PairRun(rounds,seed);
    else return 2;
    t=cpu()-t;uint64_t expected;
    if(!strcmp(mode,"Arr")||!strcmp(mode,"Gar"))
        expected=(uint64_t)((__uint128_t)n*seed*rounds*(rounds+3)/2+(__uint128_t)rounds*n*(n?n-1:0)/2);
    else if(!strcmp(mode,"Het"))expected=seed*(rounds+1)+(rounds&1)+(rounds?(seed*(rounds+1)&1):0);
    else {uint32_t a=0,b=(uint32_t)seed;for(uint64_t i=0;i<rounds;++i){uint32_t c=a+b;a=b;b=c;}expected=a;}
    if(got!=expected){fprintf(stderr,"%s got %llu expected %llu\n",mode,(unsigned long long)got,(unsigned long long)expected);return 3;}
    printf("{\"family\":\"%s\",\"n\":%llu,\"rounds\":%llu,\"seed\":%llu,\"result\":%llu,\"cpu_seconds\":%.9f}\n",mode,(unsigned long long)n,(unsigned long long)rounds,(unsigned long long)seed,(unsigned long long)got,t);
    return 0;
}
