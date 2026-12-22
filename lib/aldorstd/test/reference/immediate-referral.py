"""Compile and exercise the minimal invariant-constant consumer at Q0 and Q3."""
from pathlib import Path
import json, os, re, shutil, subprocess
base=Path(__file__).resolve().parent.parent
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic',
 'arithmetic-algorithms','classical-multiplication','karatsuba-core','karatsuba','division-core',
 'classical-division','modular','ntt-field','ntt','hybrid-multiplication','recip-core','reciprocal-division','radix-parameters','radix-conversion','recursive-radix','hybrid-division','integer-core',
 'integer-functions','new-integer','bigint-producer','bigint-client']
commands=[]
for q in [0,3]:
    w=base/'build'/('constant-Q'+str(q));w.mkdir(exist_ok=True)
    def run(label,args):
        args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=120)
        commands.append(dict(argv=args,exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
        assert not p.returncode and not p.stderr,(label,p.stdout,p.stderr)
        return p.stdout
    for s in providers:shutil.copyfile(base/'build'/(s+'.ao'),w/(s+'.ao'))
    shutil.copyfile(base/'test/immediate-constant.as',w/'immediate-constant.as')
    run('consumer',[root/'bin/aldor','-laxllib','-Q'+str(q),*(['-Qno-inline'] if q==0 else []),'-Fao','-Fc','-Ffm','immediate-constant.as'])
    driver=r'''
#include <stdint.h>
#include <stdio.h>
#include "immediate-constant.c"
extern FiWord bigSigned(FiWord),bigCmp(FiWord,FiWord);
extern unsigned long stoBytesAlloc;
#define W(x) ((FiWord)(uintptr_t)(x))
int main(void){fiInitialiseFpu();FiWord x=bigSigned(W(1)),expected=bigSigned(W(1001));
 (void)literalOne(x,W(1000));(void)cachedOne(x,W(1000));
 unsigned long before=stoBytesAlloc;FiWord a=literalOne(x,W(1000)),b=cachedOne(x,W(1000));unsigned long bytes=stoBytesAlloc-before;
 if((intptr_t)bigCmp(a,expected)||(intptr_t)bigCmp(b,expected))return 2;
 if(QLEVEL==3&&bytes)return 3;
 printf("PASS constant consumer Q%d, allocated bytes %lu\n",QLEVEL,bytes);
}
'''.replace('QLEVEL',str(q))
    (w/'driver.c').write_text(driver)
    run('link',['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include'),'driver.c',*[base/'build'/(s+'.o') for s in providers],'-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','check'])
    print(run('check',[w/'check']).strip(),flush=True)
    run('assembly',['/usr/bin/otool','-tvV','check'])
(base/'build/L1.7-constant-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
