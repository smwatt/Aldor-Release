# foundation-inspect.py: Inspect independently compiled scalar calls; no
# compiler/runtime changes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Inspect independently compiled scalar calls; no compiler/runtime changes."""
from pathlib import Path
import argparse,hashlib,json,os,re,shutil,subprocess
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--inline-generic',action='store_true');p.add_argument('--cc',default=os.environ.get('HOST_CC','cc'));a=p.parse_args();r=a.root.resolve();w=a.output.resolve();w.mkdir(parents=True,exist_ok=True);(w/'tmp').mkdir(exist_ok=True);base=Path(__file__).resolve().parent/'foundation'
env=dict(os.environ,ALDORROOT=str(r),PATH=str(r/'bin')+':'+str(r/'toolbin')+':'+os.environ['PATH'],TMPDIR=str(w/'tmp'),ALDORTMP=str(w/'tmp'));commands=[]
def run(label,args):
 x=subprocess.run(list(map(str,args)),cwd=w,env=env,text=True,capture_output=True,timeout=180);(w/(label+'.out')).write_text(x.stdout);(w/(label+'.err')).write_text(x.stderr);commands.append(dict(argv=list(map(str,args)),exit=x.returncode));(w/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert x.returncode==0,(label,x.stdout,x.stderr);return x
for f in base.glob('*.as'):shutil.copyfile(f,w/f.name)
for n in ['intrinsic-scalars','generic','code']:run(n,[r/'bin/aldor','-laxllib','-laldorstd','-Q3',*(['-DInlineGeneric']if a.inline_generic else[]),'-Fao','-Fc','-Ffm',n+'.as'])
code=(w/'code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1];glob=re.search(r'extern FiClos (G_\w+);',code)[1]
driver=(base/'code-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE','((void(*)(FiEnv))'+glob+'->prog->fun)('+glob+'->env)');(w/'driver.c').write_text(driver)
profile=dict(line.split('=',1) for line in (r/'.aldor-build-profile').read_text().splitlines() if '=' in line)
assert profile['boxing'] in ['1','2']
cc=[a.cc,'-std=c99','-O','-DFOAM_BOX_REP='+profile['boxing'],'-I'+str(r/'include')];hooks=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-Dfi0AllocScalar=storageScalarAlloc','-DfiClosMakeFun=storageClosMake']
for n in ['intrinsic-scalars','generic']:run(n+'-native',[*cc,*hooks,'-c',n+'.c','-o',n+'.o'])
shutil.copyfile(base.parent/'reference/storage-count.c',w/'storage-count.c');run('count',[*cc,'-c','storage-count.c','-o','storage-count.o'])
run('link',[*cc,*hooks,'driver.c','intrinsic-scalars.o','generic.o','storage-count.o','-L'+str(r/'lib'),'-laldorstd','-laxllib','-lfoam','-lm','-o','driver'])
x=run('execute',[w/'driver']);assert x.stdout.endswith('PASS foundation native 47\n')and not x.stderr,x.stdout
run('assembly',[*cc,'-S','code.c','-o','code.s']);run('disassembly',['otool','-tvV','driver'])
bodies={}
for name,body in re.findall(r'\n(CF\d+_as(?:21|22)\w+)\([^;]*?\n\{(.*?)\n\}',code,re.S):
 bodies[name]=dict(body=body,primitiveCalls=re.findall(r'(?:fi|foamc_)\w+\(',body),directAllocations=len(re.findall(r'fi(?:0New|0RecNew|ClosMake)',body)))
(w/'results.json').write_text(json.dumps(dict(stdout=x.stdout,checks=47,allocationPositiveControl=True,inlineGeneric=a.inline_generic,scope='Warmed allocation and generated-code inspection; generated hooks and runtime stoBytesAlloc, no timing measurements.',compilerSHA256=hashlib.sha256((r/'bin/aldor').read_bytes()).hexdigest(),bodies=bodies,commands=commands),indent=2)+'\n');print(x.stdout,end='')
