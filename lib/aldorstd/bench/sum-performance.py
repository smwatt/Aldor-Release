#!/usr/bin/env python3
# sum-performance.py: Frozen before/after public sums, unchanged Mini and
# fresh/reused GMP controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Frozen before/after public sums, unchanged Mini and fresh/reused GMP controls.

Build, check and measure are separate phases. Raw samples are independently checked
with Python integers. This is a bounded development comparison, not a paper campaign.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, os, random, re, resource, shutil, statistics, subprocess, sys, time
BASE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('sum_regression',BASE.parent/'test/sum-regression.py');reg=importlib.util.module_from_spec(spec);spec.loader.exec_module(reg)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cases():
    rows=[]
    def add(name,op,x,y):rows.append(dict(name=name,op=op,x=x,y=y,expected=x+y if op in [0,2] else x-y if op in [1,3] else x*y))
    add('immediate-add',0,123,456);add('immediate-sub',1,456,123);add('immediate-mul',4,123,456)
    add('promotion',0,(1<<47)-1,1) # Explicit NanBox historical boundary control.
    for n in [1,2,8,64,256]:
        x=sum((17+i)<<(64*i) for i in range(n));y=sum((19+i)<<(64*i) for i in range(n))
        if n==1:x=(1<<47)+17;y=(1<<47)+19 # Stored one-digit NanBox controls, not immediates.
        add(f'mixed-add-{n}',0,x,7);add(f'mixed-reverse-{n}',0,7,x)
        add(f'mixed-sub-{n}',1,x,7);add(f'negative-add-{n}',0,-x,-7)
        add(f'opposite-add-{n}',0,x,-7);add(f'allocated-add-{n}',0,x,y)
        add(f'allocated-sub-{n}',1,y,x);add(f'natural-add-{n}',2,x,7);add(f'natural-sub-{n}',3,x,7)
    add('cancellation',0,(1<<256)+7,-((1<<256)+7));add('small-product',4,(1<<64)+17,(1<<64)+19)
    return rows

def api(w,stems):
    declarations=['#include "foam_c.h"'];initializers=[]
    for stem in stems:
        c=(w/(stem+'.c')).read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];glob=re.search(r'extern FiClos (G_\w+);',c)[1]
        declarations.append('extern int '+init+'(void);extern FiClos '+glob+';');initializers.append(init+'();fiCall0(void,'+glob+');')
        declarations.extend('extern '+ret+' '+name+'('+args+');' for ret,name,args in re.findall(r'^(Fi\w+|void)\n([a-zA-Z]\w*)\((.*?)\)\n\{',c,re.M|re.S))
    (w/'api.h').write_text('\n'.join(declarations)+'\n#define G21_INITIALIZE '+''.join(initializers)+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--phase',choices=['build','check','measure'],required=True);p.add_argument('--cc',default='/usr/bin/clang');p.add_argument('--gmp',type=Path,default=Path('/opt/homebrew/opt/gmp'));p.add_argument('--samples',type=int,default=5);p.add_argument('--max-load',type=float,default=6);p.add_argument('--ambient',action='store_true',help='Retain explicitly provisional measurements above the unchanged quiet ceiling');a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);gmp=a.gmp.resolve()
    roots={'before':a.before.resolve(),'after':a.after.resolve()};builds={name:reg.Build(root,out/name,a.cc) for name,root in roots.items()}
    if any(b.profile['boxing']!='2' for b in builds.values()):p.error('This bounded control selects the qualified native64 NanBox profile explicitly')
    identities={name:b.inputs for name,b in builds.items()}
    for name,value in identities['before'].items():
        if not name.startswith('lib/libaldorstd'):
            assert identities['after'][name]==value,('Mismatched compiler/runtime input',name)
    state=out/'inputs.json'
    if a.phase=='build':
        bins={}
        for name,b in builds.items():
            w=b.public(3);api(w,['bigint-producer','bigint-client','bigint-controls'])
            b.run(w,'separate-client',b.native()+['-c','bigint-client.c','-o','client.o'])
            b.run(w,'performance',b.native()+['-I'+str(w),'-I'+str(gmp/'include'),BASE/'sum-performance.c','client.o','bigint-producer.o','bigint-controls.o','-L'+str(b.root/'lib'),'-laldorstd','-laxllib','-lfoam','-L'+str(gmp/'lib'),'-lgmp','-lm','-o','performance'])
            bins[name]=str(w/'performance')
        # Original Mini sources are checked, not adapted mathematical implementations.
        b=builds['after'];w=b.prepare('mini');repo=BASE.parents[3]
        mini=BASE.parents[2]/'modernization/tests/machine-new'
        mini_hashes={}
        for name in ['mini-core','mini-bigint']:
            src=mini/(name+'.as');original=subprocess.check_output(['git','--no-pager','show','322e8a3e:distro/modernization/tests/machine-new/'+src.name],cwd=repo)
            assert original==src.read_bytes(),src;mini_hashes[src.name]=digest(src);shutil.copyfile(src,w/src.name)
            b.run(w,name,b.flags(3)+['-Fao','-Fo','-Fc','-Ffm',src.name])
        (w/'mini-client.as').write_text('''#include "axllib"
#library Mini "mini-bigint.ao"
#library Core "mini-core.ao"
import from Mini,Core,MachineNew,SingleInteger,Boolean,MiniBigInt;
inline from MiniBigInt;
export {miniMake:(Boolean,Arr$MachineNew,SingleInteger)->MiniBigInt;miniAdd:(MiniBigInt,MiniBigInt)->MiniBigInt;miniMul:(MiniBigInt,MiniBigInt)->MiniBigInt;miniCount:MiniBigInt->SingleInteger;miniWord:(MiniBigInt,SingleInteger)->Word$MachineNew;miniNegative:MiniBigInt->Boolean;} to Foreign C;
miniMake(neg?:Boolean,a:Arr$MachineNew,n:SingleInteger):MiniBigInt==fromDigits(neg? pretend Bool$MachineNew,a,fromRaw(n pretend NatW$MachineNew)$(Index$Core));
miniAdd(x:MiniBigInt,y:MiniBigInt):MiniBigInt==x+y;
miniMul(x:MiniBigInt,y:MiniBigInt):MiniBigInt==x*y;
miniCount(x:MiniBigInt):SingleInteger==raw(nDigits x)$(Index$Core) pretend SingleInteger;
miniWord(x:MiniBigInt,i:SingleInteger):Word$MachineNew==raw(getDigit(x,fromRaw(i pretend NatW$MachineNew)$(Index$Core)))$(Digit$Core) pretend Word$MachineNew;
miniNegative(x:MiniBigInt):Boolean==negative?(x) pretend Boolean;
''')
        b.run(w,'mini-client',b.flags(3)+['-Fao','-Fo','-Fc','-Ffm','mini-client.as']);api(w,['mini-core','mini-bigint','mini-client'])
        b.run(w,'mini-performance',b.native()+['-DG21_MINI','-I'+str(w),'-I'+str(gmp/'include'),BASE/'sum-performance.c','mini-client.o','mini-bigint.o','mini-core.o','-L'+str(b.root/'lib'),'-laxllib','-lfoam','-L'+str(gmp/'lib'),'-lgmp','-lm','-o','performance']);bins['Mini']=str(w/'performance')
        for name,defs in [('GMP-fresh',['-DG21_GMP','-DG21_FRESH']),('GMP-reuse',['-DG21_GMP'])]:
            b.run(w,name,[a.cc,'-std=c99','-O',*defs,'-I'+str(gmp/'include'),BASE/'sum-performance.c','-L'+str(gmp/'lib'),'-lgmp','-o',name]);bins[name]=str(w/name)
        state.write_text(json.dumps(dict(identities=identities,binaries={n:dict(path=p,sha256=digest(p)) for n,p in bins.items()},miniHashes=mini_hashes,harnessHashes={p.name:digest(p) for p in [BASE/'sum-performance.c',Path(__file__).resolve(),BASE.parent/'test/sum-regression.py']},native='C99 -O (O1); Q3 providers/clients; no LTO; ordinary uninstrumented runtime',gmp=str(gmp),gmpHash=digest(gmp/'lib/libgmp.dylib')),indent=2)+'\n');print('PASS built bounded sum comparison');return
    frozen=json.loads(state.read_text());assert identities==frozen['identities'],'Provider identity changed'
    assert str(gmp)==frozen['gmp'] and digest(gmp/'lib/libgmp.dylib')==frozen['gmpHash'],'GMP provider changed'
    for name,r in frozen['binaries'].items():assert digest(r['path'])==r['sha256'],name
    for name,sha in frozen['harnessHashes'].items():
        path=BASE/name if name!='sum-regression.py' else BASE.parent/'test'/name;assert digest(path)==sha,name
    samples=[];rng=random.Random(2101);calibration={}
    for index,c in enumerate(cases()):
        providers=['before','after','GMP-fresh','GMP-reuse']+(['Mini'] if c['op'] in [0,4] else [])
        if a.phase=='measure' and os.getloadavg()[0]>a.max_load and not a.ambient:raise RuntimeError('Quiet load ceiling exceeded; retain evidence and retry a new cohort')
        n=2000
        # Fixed cohort counts are calibrated outside primary samples, identically for A/B.
        for repeat in range(3):
            r=subprocess.run([frozen['binaries']['before']['path'],str(c['op']),str(c['x']),str(c['y']),str(n)],capture_output=True,text=True,check=True);z=json.loads(r.stdout)
            if a.phase=='check' or z['ns']>=20000000:break
            n=min(2000000,max(n+1,int(n*25000000/max(1,z['ns']))))
        calibration[c['name']]=n
        for round_no in range(a.samples if a.phase=='measure' else 1):
            order=providers[:];rng.shuffle(order)
            for name in order:
                usage=resource.getrusage(resource.RUSAGE_CHILDREN);t=time.monotonic()
                argv=[frozen['binaries'][name]['path'],str(c['op']),str(c['x']),str(c['y']),str(n)]
                proc=subprocess.run(argv,capture_output=True,text=True,timeout=60)
                after=resource.getrusage(resource.RUSAGE_CHILDREN)
                row=dict(case=c['name'],provider=name,round=round_no,argv=argv,exit=proc.returncode,stdout=proc.stdout,stderr=proc.stderr,wallSeconds=time.monotonic()-t,processCpuSeconds=after.ru_utime+after.ru_stime-usage.ru_utime-usage.ru_stime,load=os.getloadavg()[0])
                row['verified']=False;samples.append(row)
                (out/(a.phase+'-samples.json')).write_text(json.dumps(samples,indent=2)+'\n')
                if proc.returncode or proc.stderr:raise RuntimeError(row)
                z=json.loads(proc.stdout)
                value=int(z['result']) if 'result' in z else sum(int(w,16)<<(64*i) for i,w in enumerate(z['words']))*(-1 if z['negative'] else 1)
                assert value==c['expected'],(c,row);row.update(z,nsPerOperation=z['ns']/n,verified=True)
                (out/(a.phase+'-samples.json')).write_text(json.dumps(samples,indent=2)+'\n')
    summary=[]
    for c in cases():
        row=dict(case=c['name'])
        for name in frozen['binaries']:
            values=[r['nsPerOperation'] for r in samples if r['case']==c['name'] and r['provider']==name]
            if values:
                med=statistics.median(values);row[name]=dict(medianNs=med,minNs=min(values),maxNs=max(values),madNs=statistics.median(abs(v-med) for v in values))
        row['afterBefore']=row['after']['medianNs']/row['before']['medianNs'];summary.append(row)
    result=dict(phase=a.phase,samples=len(samples),quiet=all(r['load']<=a.max_load for r in samples),ambient=a.ambient,quietCeiling=a.max_load,rows=summary,iterations=calibration,scope='Bounded development comparison; initialization/warmup excluded from kernel and included in process CPU; normal GC; no forced collection or policy change')
    (out/(a.phase+'-summary.json')).write_text(json.dumps(result,indent=2)+'\n');print('PASS',a.phase,len(samples),'exact samples; quiet',result['quiet'])
if __name__=='__main__':main()
