"""Scoped compatibility island using existing generated FOAM BInt operations.

Only a newly generated client C file is redirected. All NewInteger code keeps
its existing Box representation. No installed object or runtime is modified.
The poison provider forbids accidental legacy arithmetic on the island.
"""
from pathlib import Path
import importlib.util,json,re,shutil,sys
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('bint_build',base/'bench/bint-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
w=base/'build/L1.10-bint';name='bint-foam-client';tag=sys.argv[1]if len(sys.argv)>1 else'Q3';stem=name+'-'+tag;label='prototype-'+tag
source=(base/'test'/(name+'.as')).read_text()
if tag.endswith('native'):
 source=source.replace('import from Integer;\ninline from Integer;\n','import {l10CompatFixedLiteral:()->BBInt;} from Foreign C;\n').replace('123456789012345678901234567890123456789@Integer pretend BBInt','l10CompatFixedLiteral()')
(w/(stem+'.as')).write_text(source)
flags=['-Q0']if tag.startswith('Q0')else['-Q3','-Qno-inline']if tag.startswith('noinline')else['-Q3']
b.run(w,label+'-aldor',[b.ROOT/'bin/aldor','-laxllib',*flags,'-Fao='+stem+'.ao','-Fc='+stem+'.c','-Ffm='+stem+'.fm',stem+'.as'])
c=(w/(stem+'.c')).read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];g=re.search(r'extern FiClos (G_\w+);',c)[1]
symbols=['SIntToBInt','BIntPlus','BIntTimes','BIntDivide','BIntEQ','BIntFrPlacev','BIntFrInt','BInt0','BInt1','ArrToBInt']
redirect=['-Dfi'+s+'=l10Compat'+s for s in symbols]
cc=[b.CC,'-std=c99','-O3','-I'+str(w),'-I'+str(b.ROOT/'include')]
b.run(w,label+'-client-c',[*cc,*redirect,'-c',stem+'.c','-o',stem+'.o'])
driver=r'''
#define FOAM_BOX_REP 2
#include "foam_c.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "new-init.h"
#define W(x) ((FiWord)(uintptr_t)(x))
#define B(x) ((FiBInt)(uintptr_t)(x))
extern FiWord l10NewWord(FiWord),l10NewParse(FiWord),l10NewFormat(FiWord,FiWord),l10NewAdd(FiWord,FiWord),l10NewMul(FiWord,FiWord),l10NewCmp(FiWord,FiWord),l10Words(FiWord),l10FromWords(FiWord,FiWord,FiWord);
extern void l10Put(FiWord,FiWord,FiWord),l10NewOp(FiWord,FiWord,FiWord,FiWord,FiWord,FiWord*,FiWord*);
FiBInt l10CompatSIntToBInt(FiSInt x){return B(l10NewWord(W(x)));}
FiBInt l10CompatBIntFrInt(long x){return l10CompatSIntToBInt(x);}
FiBInt l10CompatBIntPlus(FiBInt x,FiBInt y){return B(l10NewAdd(W(x),W(y)));}
FiBInt l10CompatBIntTimes(FiBInt x,FiBInt y){return B(l10NewMul(W(x),W(y)));}
FiBool l10CompatBIntEQ(FiBInt x,FiBInt y){return l10NewCmp(W(x),W(y))==W(0);}
void l10CompatBIntDivide(FiBInt x,FiBInt y,FiBInt*q,FiBInt*r){FiWord a,b;l10NewOp(W(5),W(x),W(y),W(0),W(0),&a,&b);*q=B(a);*r=B(b);}
FiBInt l10CompatBIntFrPlacev(int neg,unsigned long n,FiBIntS*digits){FiWord a=l10Words(W(n));for(unsigned long i=0;i<n;++i)l10Put(a,W(i),W(digits[i]));return B(l10FromWords(W(neg),W(65536),a));}
FiBInt l10CompatBInt0(void){return l10CompatSIntToBInt(0);}
FiBInt l10CompatBInt1(void){return l10CompatSIntToBInt(1);}
FiBInt l10CompatArrToBInt(FiArr x){return B(l10NewParse(W(x)));}
FiBInt l10CompatFixedLiteral(void){static FiBIntS digits[]={FIXED_DIGITS};return l10CompatBIntFrPlacev(0,sizeof(digits)/sizeof(*digits),digits);}
CLIENT_INIT
extern FiBInt l10FWord(FiSInt),l10FAdd(FiBInt,FiBInt),l10FMul(FiBInt,FiBInt),l10FLiteral(void),l10FLoad(FiWord);
extern FiBool l10FEQ(FiBInt,FiBInt);extern FiWord l10FHold(FiBInt);
extern void l10FDivide(FiBInt,FiBInt,FiBInt*,FiBInt*);
extern unsigned long historicalCalls;
static unsigned checks;
static int equal(FiBInt x,const char*s){++checks;return !strcmp((char*)l10NewFormat(W(x),W(10)),s);}
static __attribute__((noinline)) FiWord retained(void){return l10FHold(l10FMul(l10FLiteral(),l10FLiteral()));}
static __attribute__((noinline)) void collect(void){volatile uintptr_t scrub[4096];for(unsigned j=0;j<4096;++j)scrub[j]=j;fiStoForceGC();}
int main(void){fiInitialiseFpu();newInitialize();CLIENT_INITIALIZE;
 FiBInt a=l10FWord(12345),b=l10FWord(37);
 if(!equal(l10FAdd(a,b),"12382")||!equal(l10FMul(a,b),"456765"))return 1;
 if(!equal(l10FAdd(l10FWord(140737488355327L),b),"140737488355364"))return 2;
 FiBInt x=l10FLiteral(),square=l10FMul(x,x),q,r;l10FDivide(square,x,&q,&r);
 if(!equal(x,"123456789012345678901234567890123456789")||!l10FEQ(q,x)||!equal(r,"0"))return 3;
 FiWord record=retained();for(unsigned j=0;j<7;++j){collect();FiBInt v=l10FLoad(record);l10FDivide(v,x,&q,&r);if(!l10FEQ(q,x)||!equal(r,"0"))return 4;}
 printf("PASS scoped FOAM compatibility: %u string checks, existing BInt construction/add/multiply/promotion/divide/literal/record-GC; legacy calls %lu\n",checks,historicalCalls);
 return historicalCalls!=0;
}
'''.replace('FIXED_DIGITS',','.join(str((123456789012345678901234567890123456789>>(16*i))&65535)for i in range(8))).replace('CLIENT_INITIALIZE',f'{init}();((void(*)(FiEnv)){g}->prog->fun)({g}->env)').replace('CLIENT_INIT',f'extern int {init}(void);extern FiClos {g};')
(w/(label+'.c')).write_text(driver)
b.run(w,label+'-link',[*cc,label+'.c',stem+'.o','poison.o',*[s+'.o'for s in b.PROVIDERS+['bint-new-entry']],'count.o','-L'+str(b.ROOT/'lib'),'-laxllib','-lfoam','-lm','-Wl,-map,'+label+'.map','-o',label])
p=b.run(w,label,[w/label],required=False)
expectedCohortFailure=tag in ['Q0','noinline']
if expectedCohortFailure:
 assert p.returncode!=0 and'LEGACY-FOAM: fiBIntFrInt'in p.stderr,(tag,p.returncode,p.stderr)
 print(tag,'EXPECTED REJECTION: non-inlined historical Integer literal initializes old cohort; cannot mix representations',flush=True)
else:
 assert p.returncode==0 and'PASS scoped FOAM'in p.stdout,(tag,p.returncode,p.stdout,p.stderr)
 print(tag,p.stdout,flush=True)
b.run(w,label+'-assembly',['/usr/bin/otool','-tvV',w/label])
(w/(label+'.json')).write_text(json.dumps(dict(configuration=tag,exit=p.returncode,stdout=p.stdout,stderr=p.stderr,expectedOldCohortRejection=expectedCohortFailure,redirectedClientSymbols=symbols,scope='only the generated experimental client C translation unit',installedRuntimeModified=False,newRepresentationPreserved=True,legacyArithmeticTrapped=True),indent=2)+'\n')
