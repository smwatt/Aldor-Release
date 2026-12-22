# preservation.py: Small matched L1.13/AldorStd archive comparison; no
# compiler patch or LTO.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Small matched L1.13/AldorStd archive comparison; no compiler patch or LTO."""
from pathlib import Path
import argparse,hashlib,json,os,re,shutil,statistics,subprocess,time

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--reuse-baseline',action='store_true');a=p.parse_args()
library=Path(__file__).resolve().parent.parent;root=a.root.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
cc=os.environ.get('AS1_NATIVE_CC','gcc-mp-15');gmp=Path(os.environ.get('ALDOR_GMP_ROOT','/opt/homebrew/Cellar/gmp/6.3.0'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+':/opt/local/bin:'+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1')
commands=[]
def run(w,label,args):
    args=list(map(str,args));r=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=180)
    (w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr)
    commands.append(dict(cwd=str(w),argv=args,exit=r.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if r.returncode:raise RuntimeError(label+': '+r.stdout+r.stderr)
    return r
modules=[Path(s).name for s in(library/'src/modules.list').read_text().splitlines()]
sourceHashes={}
for cohort in ['L1.13','AldorStd']:
    w=out/cohort;w.mkdir(exist_ok=True);native=[cc,'-std=c99','-fno-builtin','-O3','-I'+str(root/'include'),'-I'+str(gmp/'include')]
    links=['-laldorstd']
    if cohort=='L1.13':
        for f in a.baseline.resolve().glob('*.as'):
            if a.reuse_baseline:assert(w/f.name).read_bytes()==f.read_bytes(),('changed baseline',f)
            shutil.copyfile(f,w/f.name);sourceHashes[f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
        objects=[]
        for name in modules:
            if a.reuse_baseline:
                assert(w/(name+'.ao')).is_file()and(w/(name+'.o')).is_file()
            else:
                run(w,name+'-aldor',[root/'bin/aldor','-laxllib','-Q3','-Fao','-Fc','-Ffm',name+'.as'])
            run(w,name+'-native',[*native,'-c',name+'.c','-o',name+'.o'])
            objects.append(name+'.o')
        run(w,'archive',['ar','rcs','libbaseline.a',*objects]);links=['libbaseline.a']
    client=(library/'bench/preservation.as').read_text()
    if cohort=='L1.13':
        needed=['digit-arithmetic','arithmetic-algorithms','classical-multiplication','karatsuba','ntt','classical-division','reciprocal-division','new-integer']
        imports='\n'.join('#library AS1'+str(i)+' "'+name+'.ao"\nimport from AS1'+str(i)+';'for i,name in enumerate(needed))
        client=client.replace('#include "aldorstd"','#include "axllib"\n#include "storage.as"\n'+imports+'\nmacro Integer==NewInteger;\nmacro Array==NewArray;')
    (w/'preservation.as').write_text(client)
    run(w,'client',[root/'bin/aldor',*(['-laldorstd']if cohort=='AldorStd'else[]),'-laxllib','-Q3','-Fao','-Fc','-Ffm','preservation.as'])
    c=(w/'preservation.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];glob=re.search(r'extern FiClos (G_\w+);',c)[1]
    declarations=['#include "foam_c.h"',f'extern int {init}(void);extern FiClos {glob};']
    declarations+=['extern '+ret+' '+name+'('+args+');'for ret,name,args in re.findall(r'^(Fi\w+|void)\n(b\w+)\((.*?)\)\n\{',c,re.M|re.S)]
    (w/'entry.h').write_text('\n'.join(declarations)+'\n')
    (w/'init.h').write_text(f'static void taskInit(void){{fiInitialiseFpu();{init}();fiCall0(void,{glob});}}\n')
    run(w,'client-native',[*native,'-c','preservation.c','-o','client.o'])
    run(w,'link',[*native,'-I'+str(w),library/'bench/preservation.c','client.o',*links,'-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-L'+str(gmp/'lib'),'-lgmp','-o','bench'])
    run(w,'assembly',['/usr/bin/otool','-tvV','bench'])
rows=[]
for mode,n in [(8,1),(9,1),(0,256),(1,1024),(2,32768),(3,256),(7,256),(4,256),(5,256),(6,256)]:
    for cohort in ['L1.13','AldorStd']:
        w=out/cohort;r=run(w,f'mode-{mode}',[w/'bench',mode,n]);assert not r.stderr and r.stdout.endswith('PASS preservation values and allocation contracts\n'),r.stdout
        samples=[];alloc=[]
        for line in r.stdout.splitlines():
            if line.startswith('SAMPLE '):
                op,size,s,it,ns,nb,nw,gc=map(int,line.split()[1:]);samples.append(ns/it);alloc.append(nb/it)
        assert len(samples)==7
        rows.append(dict(cohort=cohort,mode=mode,nativeDigits=n,samples_ns=samples,median_ns=statistics.median(samples),min_ns=min(samples),max_ns=max(samples),allocatedBytesPerOperation=alloc,workspaceDigits=nw,collections=[int(line.split()[-1])for line in r.stdout.splitlines()if line.startswith('SAMPLE ')]))
    print('PASS preservation mode',mode,'digits',n,flush=True)
(out/'results.json').write_text(json.dumps(dict(compiler=str(root/'bin/aldor'),nativeCompiler=cc,options='Q3; native C99/-fno-builtin/O3 (matched to distribution unicl); no LTO; identical operands; 7 samples, one warm-up; normal GC',baselineSourceHashes=sourceHashes,rows=rows),indent=2)+'\n')
