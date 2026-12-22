"""Link-time poison control: prove which historical runtime arithmetic executes."""
from pathlib import Path
import importlib.util,json,re,subprocess
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('bint_build',base/'bench/bint-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
w=base/'build/L1.10-bint';src=base.parent/'distro/aldor/src';copy=w/'legacy-source';copy.mkdir(exist_ok=True)
for name in ['bigint.cpp','bigint.h','foam_i.cpp']:(copy/name).write_bytes((src/name).read_bytes())
with (w/'installed-bigint.o').open('wb')as f:
 subprocess.run(['ar','-p',str(b.ROOT/'lib/libfoam.a'),'bigint.o'],cwd=w,env=b.ENV,stdout=f,check=True)
p=b.run(w,'installed-bigint-symbols',['nm','-g',w/'installed-bigint.o']);names=re.findall(r'^[0-9a-f]+ T _(\w+)$',p.stdout,re.M);assert 'bintPlus'in names and'intLength'in names
original=(copy/'bigint.cpp').read_text();helpers=[]
for name in ['uintLength','intLength','uintBit','intBit']:
 m=re.search(r'^(Length|CBool)\s*\n'+name+r'\([^)]*\)\s*\n\{',original,re.M);assert m,name
 depth=0;start=original.index('{',m.start());end=start
 for i in range(start,len(original)):
  if original[i]=='{':depth+=1
  elif original[i]=='}':
   depth-=1
   if not depth:end=i+1;break
 helpers.append(original[m.start():end])
poison='''#include <stdint.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
typedef size_t Length;typedef int CBool;typedef unsigned long ULong;typedef unsigned long UIInt;
#define bitsizeof(T) (CHAR_BIT*sizeof(T))
uintptr_t bint0=1,bint1=3;
unsigned long historicalCalls;
'''+ '\n'.join(helpers)+'\n'
for name in names:
 if name in ['uintLength','intLength','uintBit','intBit']:continue
 poison+=f'void {name}(void){{++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: {name}\\n");abort();}}\n'
fiNames=sorted(set(re.findall(r'^(?:Fi\w+|void|char\s*\*)\s+(fi\w+)\([^;{}]*\)\s*\{',(copy/'foam_i.cpp').read_text(),re.M)))
assert 'fiBIntPlus'in fiNames
poison+='unsigned long legacyConstantCalls,legacyInitCalls;\n'
for name in fiNames:
 if name=='fiBIntInit':poison+='void fiBIntInit(void){++legacyInitCalls;}\n'
 elif name in ['fiBInt0','fiBInt1']:
  poison+=f'void* {name}(void){{++legacyConstantCalls;return(void*)(uintptr_t){1 if name=="fiBInt0"else 3};}}\n'
 else:poison+=f'void {name}(void){{++historicalCalls;fprintf(stderr,"LEGACY-FOAM: {name}\\n");abort();}}\n'
(w/'poison.c').write_text(poison)
driver=r'''
#define FOAM_BOX_REP 2
#include "foam_c.h"
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include "new-init.h"
extern unsigned long historicalCalls,legacyConstantCalls,legacyInitCalls;
extern FiWord l10NewParse(FiWord),l10NewFormat(FiWord,FiWord),l10NewAdd(FiWord,FiWord),l10NewSub(FiWord,FiWord),l10NewMul(FiWord,FiWord);
extern void l10NewOp(FiWord,FiWord,FiWord,FiWord,FiWord,FiWord*,FiWord*);
#define W(x) ((FiWord)(uintptr_t)(x))
static unsigned checks;
static int equal(FiWord x,const char*s){++checks;return !strcmp((char*)l10NewFormat(x,W(10)),s);}
static __attribute__((noinline)) FiBInt *retained(void){
 FiWord a=l10NewParse(W("340282366920938463463374607431768211463"));
 FiBInt *roots=fiArrNew_BInt(2);roots[0]=(FiBInt)(uintptr_t)a;roots[1]=(FiBInt)(uintptr_t)l10NewMul(a,a);return roots;
}
static __attribute__((noinline)) void collect(void){volatile uintptr_t scrub[4096];for(unsigned i=0;i<4096;++i)scrub[i]=i;fiStoForceGC();}
static FiWord powerTwo(unsigned hexDigits,unsigned plusOne){char*s=malloc(hexDigits+5);memset(s,'0',hexDigits+4);s[0]='1';s[1]='6';s[2]='r';s[3]='1';s[hexDigits+4]=0;if(plusOne)s[hexDigits+3]='1';FiWord x=l10NewParse(W(s));free(s);return x;}
int main(int argc,char**argv){fiInitialiseFpu();newInitialize();printf("initialized %lu constants %lu init %lu\n",historicalCalls,legacyConstantCalls,legacyInitCalls);
 if(argc>1&&!strcmp(argv[1],"error")){FiBool ok;FiWord r,e;fiBlock(ok,r,e,l10NewParse(W("invalid")));printf("PASS error catch %u legacy %lu\n",(unsigned)!ok,historicalCalls);return ok||historicalCalls;}
 if(argc>1&&!strcmp(argv[1],"large")){
  FiWord x=powerTwo(32768*16,0),p=l10NewMul(x,x),expected=powerTwo(65536*16,0),q,r,y=powerTwo(8192*16,0),eq=powerTwo((32768-8192)*16,0);
  if(!equal(l10NewSub(p,expected),"0"))return 8;
  l10NewOp(W(5),x,y,W(0),W(0),&q,&r);if(!equal(l10NewSub(q,eq),"0")||!equal(r,"0"))return 9;
  printf("PASS large NTT/reciprocal bootstrap; legacy %lu constants %lu\n",historicalCalls,legacyConstantCalls);return historicalCalls!=0;
 }
 FiWord x=l10NewParse(W("140737488355327")),y=l10NewParse(W("13"));
 if(!equal(l10NewAdd(x,y),"140737488355340"))return 1;
 FiWord a=l10NewParse(W("340282366920938463463374607431768211463"));
 FiWord result=l10NewMul(a,a),q,r;
 l10NewOp(W(5),result,a,W(0),W(0),&q,&r);if(!equal(q,"340282366920938463463374607431768211463")||!equal(r,"0"))return 2;
 /* Existing BInt pointer-array storage must retain the encoded Box bits. */
 FiBInt *roots=retained();
 for(unsigned i=0;i<7;++i){collect();FiWord a2=W(roots[0]);if(!equal(l10NewSub(W(roots[1]),l10NewMul(a2,a2)),"0"))return 3;}
 l10NewOp(W(6),W(roots[1]),W(roots[0]),W(0),W(0),&q,&r);if(!equal(q,"340282366920938463463374607431768211463"))return 4;
 printf("PASS bootstrap %u checks; historical arithmetic calls %lu\n",checks,historicalCalls);return historicalCalls!=0;
}
'''
(w/'bootstrap.c').write_text(driver);cc=[b.CC,'-std=c99','-O3','-I'+str(w),'-I'+str(b.ROOT/'include')]
b.run(w,'poison-c',[*cc,'-c','poison.c','-o','poison.o'])
b.run(w,'bootstrap-link',[*cc,'bootstrap.c','poison.o',*[s+'.o'for s in b.PROVIDERS+['bint-new-entry']], 'count.o','-L'+str(b.ROOT/'lib'),'-laxllib','-lfoam','-lm','-Wl,-map,bootstrap.map','-o','bootstrap'])
p=b.run(w,'bootstrap',[w/'bootstrap'],required=False);print(p.stdout,p.stderr,flush=True)
variants=[dict(mode='basic',exit=p.returncode,stdout=p.stdout,stderr=p.stderr)]
for mode in ['large','error']:
 p=b.run(w,'bootstrap-'+mode,[w/'bootstrap',mode],required=False);variants.append(dict(mode=mode,exit=p.returncode,stdout=p.stdout,stderr=p.stderr));print(mode,p.returncode,p.stdout,p.stderr,flush=True)
(w/'bootstrap.json').write_text(json.dumps(dict(variants=variants,trappedSymbols=[n for n in names if n not in ['uintLength','intLength','uintBit','intBit']],FOAMSymbols=fiNames,nativeHelpersRetained=['uintLength','intLength','uintBit','intBit'],method='installed bigint.o and foam_i.o excluded; arithmetic traps and separate zero/one/init counters; unchanged native scalar helpers extracted verbatim; no runtime installation changes'),indent=2)+'\n')
b.run(w,'bootstrap-assembly',['/usr/bin/otool','-tvV',w/'bootstrap'])
