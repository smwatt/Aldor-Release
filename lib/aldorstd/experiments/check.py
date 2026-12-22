#!/usr/bin/env python3
"""Relocated mathematical experiments against installed AldorStd providers.

Reuse the existing generic MultiplyAlgorithm C guard driver and Python product
oracles. Only experimental modules/entry points are compiled here; accepted
arithmetic comes from the selected archive. These are diagnostic experiments,
not production zero-allocation acceptance or algorithm-selection candidates.
"""
from pathlib import Path
import argparse,ast,hashlib,json,os,re,shutil,subprocess
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--kind',choices=['natural','toom','masked','four','rows','comba','direct'],required=True);p.add_argument('--q',choices=[0,3],type=int,default=3);a=p.parse_args()
library=Path(__file__).resolve().parent.parent;reference=library/'test/reference';root=a.root.resolve();w=a.output.resolve();w.mkdir(parents=True,exist_ok=True);(w/'tmp').mkdir(exist_ok=True)
env=dict(os.environ,ALDORROOT=str(root),ALDOR_ROOT=str(root),TMPDIR=str(w/'tmp'),ALDORTMP=str(w/'tmp'),PYTHONDONTWRITEBYTECODE='1');commands=[]
def run(label,args,stdin=None):
 args=list(map(str,args));r=subprocess.run(args,cwd=w,env=env,text=True,input=stdin,capture_output=True,timeout=240);(w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr);commands.append(dict(argv=args,exit=r.returncode));(w/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 if r.returncode:raise RuntimeError(label+': '+r.stdout[-2000:]+r.stderr[-2000:])
 return r
sources={'natural':('multiplication/l1.13-natural-karatsuba.as','NaturalKaratsuba(c)'), 'toom':('multiplication/l1.13-toom.as','Toom3Multiplication(KaratsubaMultiplication(32@SNat),c)'), 'masked':('classical-multiplication/four-masked-row.as','MaskedFourDigitRow'), 'four':('classical-multiplication/four-digit-row.as','FourDigitRow')}
if a.kind in sources:rel,algorithm=sources[a.kind]
else:rel,algorithm='classical-multiplication/kernels.as',None
src=library/'experiments'/rel;shutil.copyfile(src,w/src.name)
run('experiment',[root/'bin/aldor','-laldorstd','-laxllib','-Q'+str(a.q),'-Fao','-Fc','-Ffm',src.name])
native=['/usr/bin/clang','-std=c99','-fno-builtin','-O3','-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
run('experiment-native',[*native,*inst,'-c',src.stem+'.c','-o','experiment.o'])
client=(reference/'karatsuba-code.as').read_text().replace('"storage.as"','"aldorstd-internal/storage.as"')
client=client.replace('#library Algorithms','#library Experiment "'+src.stem+'.ao"\nimport from Experiment;\n#library Algorithms',1)
if algorithm:client=client.replace('MultiplyTest(KaratsubaMultiplication(c))','MultiplyTest('+algorithm+')')
else:
 operation={'rows':'rows!','comba':'comba!','direct':'direct!'}[a.kind]
 start=client.index(' if c=0 then');end=client.index('\n}',start)
 client=client[:start]+' sizeQuery:=experimentSize;runProduct:=experimentRun;'+client[end:]
 client+='\nexperimentSize(nx:SNat,ny:SNat,aug:Boolean):SNat==0;\n'
 client+='experimentRun(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW,aug:Boolean):Digit=='
 client+=operation+'(r,x,y,aug)$ExperimentalKernels;\n'if a.kind!='direct'else'if aug then direct!(r,x,y)$ExperimentalKernels else {directSet!(r,x,y)$ExperimentalKernels;0@Digit;};\n'
(w/'karatsuba-code.as').write_text(client);run('client',[root/'bin/aldor','-laldorstd','-laxllib','-Q'+str(a.q),'-Fao','-Fc','-Ffm','karatsuba-code.as'])
c=(w/'karatsuba-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];g=re.search(r'extern FiClos (G_\w+);',c)[1]
driver=(reference/'karatsuba-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE','fiCall0(void,'+g+')');(w/'driver.c').write_text(driver)
run('counter',[*native,'-c',reference/'storage-count.c','-o','count.o'])
run('link',[*native,*inst,'driver.c','experiment.o','count.o','-L'+str(root/'lib'),'-laldorstd','-laxllib','-lfoam','-lm','-o','check'])
# Execute only the original deterministic case-generation prefix, not its old
# provider build orchestration. This keeps one mathematical oracle implementation.
original=(reference/'karatsuba-check.py').read_text();prefix=original[:original.index('commands=[];results=[]')];ns={'__file__':str(reference/'karatsuba-check.py')};exec(compile(prefix,str(reference/'karatsuba-check.py'),'exec'),ns)
cases=[c for c in ns['cases']if c[3]in [0,8,32]and max(c[:2])<=129][:180]
request=[str(len(cases))]
for c in cases:request.append(' '.join(map(str,[*c[:5],*c[5],*c[6]])))
result=run('values',[w/'check'],'\n'.join(request)+'\n');lines=result.stdout.splitlines();assert len(lines)==len(cases)
checks=0;maxObjects=0;maxBytes=0;maxWorkspace=0
for c,line in zip(cases,lines):
 nw,objects,allocated,queryObjects,queryBytes,*got=map(int,line.split());assert got==c[-1],c[:5];checks+=len(got);maxObjects=max(maxObjects,objects);maxBytes=max(maxBytes,allocated);maxWorkspace=max(maxWorkspace,nw)
run('assembly',['/usr/bin/otool','-tvV','check'])
summary=dict(kind=a.kind,q=a.q,contracts=len(cases),checks=checks,maxObjects=maxObjects,maxAllocatedBytes=maxBytes,maxWorkspaceDigits=maxWorkspace,sourceSHA256=hashlib.sha256(src.read_bytes()).hexdigest(),libraryAOsha256=hashlib.sha256((root/'lib/libaldorstd.al').read_bytes()).hexdigest(),qualification='Diagnostic mathematical/guard agreement; allocation retained, not silently waived as production readiness')
(w/'results.json').write_text(json.dumps(summary,indent=2)+'\n');print('PASS relocated experiment',json.dumps(summary))
