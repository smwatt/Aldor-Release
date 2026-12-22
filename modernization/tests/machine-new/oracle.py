# oracle.py: B41.6d independent Python-integer oracle and native driver
# generation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.6d independent Python-integer oracle and native driver generation."""
import random

def generate(work):
    B=1<<64
    rng=random.Random(416)
    def ds(x):
     x=abs(x);a=[]
     while x:a.append(x%(B));x//=B
     return a
    def val(x):
     a=ds(x);return '{%d,%d,{%s}}'%(int(x<0),len(a),','.join('UINT64_C(%d)'%d for d in a)or'0')
    cases=[]
    controls=[0,1,-1,(1<<31)-1,1<<31,-(1<<31),-(1<<31)-1,(1<<63)-1,-(1<<63),B-1,-(B-1),B,-B,B**6-1,1-B**6]
    for a in controls:
     for b in controls:cases.append((a,b))
    for n in range(500):
     a=rng.getrandbits(rng.randrange(1,450))*(-1 if rng.randrange(2) else 1);b=rng.getrandbits(rng.randrange(1,450))*(-1 if rng.randrange(2) else 1);cases.append((a,b))
    s='typedef struct { unsigned sign,count; uint64_t d[9]; } V;\nstatic const V fixtures[][3]={\n'+',\n'.join('{'+','.join(map(val,[a+b,a,b]))+'}'for a,b in cases)+'\n};\n'
    imm=controls[:9];s+='static const uint64_t immediates[][2]={'+','.join('{UINT64_C(%d),UINT64_C(%d)}'%(a%(B),b%(B))for a in imm for b in imm)+'};\nstatic const V immediateExpected[]={'+','.join(val(a+b)for a in imm for b in imm)+'};\n';(work/'fixtures.h').write_text(s)
    (work/'mini-driver.c').write_text('''#include "foam_c.h"
    #include <assert.h>
    #include <inttypes.h>
    #include <stdio.h>\n#include <stdlib.h>
    #include "fixtures.h"
    extern void b416dMini(FiBool,uint64_t,FiBool,uint64_t);
    extern void b416dImmediate(uint64_t,uint64_t);
    extern uint64_t b416dDigits(uint64_t);
    extern uint64_t b416dRaw(uint64_t);
    static const V *expected;
    static const V *input;
    static unsigned phase,checks,caseNo;
    uint64_t inputDigit(uint64_t which,uint64_t i){ assert(which<2&&i<9);return input[which].d[i]; }
    void outputSize(FiBool sign,uint64_t n){ const V *e=&expected[phase++];assert(sign==e->sign&&n==e->count);++checks; }
    void outputDigit(uint64_t i,uint64_t d){ if(i>=expected[phase-1].count||d!=expected[phase-1].d[i]){fprintf(stderr,"case %u phase %u digit %llu got %llu want %llu\\n",caseNo,phase,(unsigned long long)i,(unsigned long long)d,(unsigned long long)expected[phase-1].d[i]);abort();}++checks; }
    int main(void){
     fiInitialiseFpu();
     for(unsigned i=0;i<sizeof(fixtures)/sizeof(*fixtures);++i){caseNo=i;expected=fixtures[i];input=fixtures[i]+1;phase=0;b416dMini(input[0].count?input[0].sign:1,input[0].count+1,input[1].count?input[1].sign:1,input[1].count+1);assert(phase==3);}
     for(unsigned i=0;i<sizeof(immediates)/sizeof(*immediates);++i){expected=&immediateExpected[i];phase=0;b416dImmediate(immediates[i][0],immediates[i][1]);assert(phase==1);}
     uint64_t control=0;for(uint64_t j=0;j<1000;++j)control=control*1000+j;
     assert(b416dDigits(1000)==control&&b416dRaw(1000)==control);checks+=2;
     printf("%u MiniBigInt semantic checks passed\\n",checks);return 0;
    }''')
    return dict(magnitude_pairs=len(cases), immediate_pairs=len(imm)**2)
