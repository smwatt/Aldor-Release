/* B41.7a: forcing guard preserves legacy/N3V2 initializer effects and traps. */
#include "foam_c.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned calls,checks;
static int retain,trap_mode;
static void require(int good){if(!good)abort();++checks;}
static FiWord typed(FiEnv e){
    ++calls;
    if(trap_mode){puts("environment initializer trap");fiHalt(29);}
    if(!retain)e->info=0;
    return (FiWord)17;
}
static FiWord uniform(FiEnv e,FiWord a,FiWord b,FiWord c){
    require(a==0&&b==0&&c==0);return typed(e);
}
int main(int argc,char **argv){
    struct _FiEnv e={0,0,0};
    struct _FiProg p={(FiFun)typed,0,0,0};
    struct _FiClos closure={&e,&p};
    if(argc>1){
        trap_mode=1;e.info=(FiWord)&closure;
        if(!strcmp(argv[1],"old"))fiEnvEnsureFun(&e);else fiEnvEnsure(&e);
        return 99;
    }
    for(unsigned generic=0;generic<2;++generic){
        p.fcall=generic?(FiFun)uniform:0;
        for(unsigned mode=0;mode<2;++mode){
            retain=mode;
            for(unsigned old=0;old<2;++old){
                calls=0;e.info=0;
                for(unsigned i=0;i<100;++i){
                    if(old)fiEnvEnsureFun(&e);else fiEnvEnsure(&e);
                    require(calls==0);
                }
                e.info=(FiWord)&closure;
                for(unsigned i=0;i<100;++i){
                    if(old)fiEnvEnsureFun(&e);else fiEnvEnsure(&e);
                    require(calls==(retain?i+1:1));
                    require(e.info==(retain?(FiWord)&closure:0));
                }
            }
        }
    }
    printf("%u environment checks passed\n",checks);return 0;
}
