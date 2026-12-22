# installed-algorithms.py: Generic MultiplyAlgorithm oracles against the
# INSTALLED archive.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Generic MultiplyAlgorithm oracles against the INSTALLED archive.

Reuse the frozen Python integer cases and C guard driver. Provider compilation
is removed: all mathematical code comes from libaldorstd.al/libaldorstd.a.
An optional counted archive is rebuilt from those very same installed AO
members, changing only native allocation instrumentation.
"""
from pathlib import Path
import argparse,hashlib,json,os,re,shutil,subprocess,sys

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
library=Path(__file__).resolve().parent.parent;root=a.root.resolve();w=a.output.resolve()
for name in ['src','test','build','bench','counted']:(w/name).mkdir(parents=True,exist_ok=True)
env=dict(os.environ,ALDOR_ROOT=str(root),ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1')
for line in [*library.joinpath('src/modules.list').read_text().splitlines(),*library.joinpath('src/headers.list').read_text().splitlines()]:
    src=library/'src'/(line if line.endswith('.as')else line+'.as')
    (w/'src'/src.name).write_text(src.read_text().replace('aldorstd-internal/',''))
for name in ['karatsuba-code.as','karatsuba-driver.c','storage-count.c','field_parameters.py']:
    shutil.copyfile(library/'test/reference'/name,w/'test'/name)
commands=[]
def run(cwd,label,args):
    args=list(map(str,args));r=subprocess.run(args,cwd=cwd,env=env,text=True,capture_output=True,timeout=180)
    (cwd/(label+'.out')).write_text(r.stdout);(cwd/(label+'.err')).write_text(r.stderr)
    commands.append(dict(cwd=str(cwd),argv=args,exit=r.returncode))
    (w/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if r.returncode:raise RuntimeError(label+': '+r.stdout+r.stderr)
    return r
count=w/'counted'
run(count,'extract',['ar','x',root/'lib/libaldorstd.al'])
profile=dict(line.split('=',1)for line in (root/'.aldor-build-profile').read_text().splitlines()if'='in line)
cc=[os.environ.get('AS1_NATIVE_CC',os.environ.get('HOST_CC',profile['cc'])),'-std=c99','-O3','-DFOAM_BOX_REP='+profile['boxing'],'-I'+str(root/'include')]
inst=['-Dfi0Alloc=storageAlloc','-Dfi0AllocScalar=storageScalarAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
objects=[];members=[]
for ao in sorted(count.glob('*.ao')):
    members.append(dict(name=ao.name,sha256=hashlib.sha256(ao.read_bytes()).hexdigest()))
    run(count,ao.stem+'-decode',[root/'bin/aldor','-laldorstd','-laxllib','-Fc','-Ffm',ao.name])
    obj=ao.with_suffix('.o').name;objects.append(obj)
    run(count,ao.stem+'-native',[*cc,*inst,'-c',ao.with_suffix('.c').name,'-o',obj])
run(count,'archive',['ar','rcs','libaldorstd-count.a',*objects])
source=(library/'test/reference/karatsuba-check.py').read_text()
compile_provider=" for s in providers:run(w,s,[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm',s+'.as'])"
native_provider=" for s in providers:run(w,s+'-c',[*cc,*inst,'-c',s+'.c','-o',s+'.o'])"
assert compile_provider in source and native_provider in source
source=source.replace(compile_provider,' # Installed provider: no recompilation.').replace(native_provider,' # Native code comes from the installed archive.')
source=source.replace("[root/'bin/aldor','-laxllib'","[root/'bin/aldor','-laldorstd','-laxllib'")
source=source.replace("*[s+'.o' for s in providers]","*archiveLink")
source=source.replace("'algorithm-error.as',*archiveLink,'count.o'","'algorithm-error.as','count.o'")
source=source.replace("commands=[];results=[]","archiveLink=os.environ['AS1_ARCHIVE_LINK'].split('\\n')\ncommands=[];results=[]")
(w/'test/karatsuba-check.py').write_text(source)
rows=[]
for boundary,link in [('installed',['-laldorstd']),('counted',['-L'+str(count),'-laldorstd-count'])]:
    env['AS1_ARCHIVE_LINK']='\n'.join(link)
    for kind,flags in [('karatsuba',[]),('ntt',['--ntt']),('hybrid',['--hybrid'])]:
        r=run(w,boundary+'-'+kind,[sys.executable,w/'test/karatsuba-check.py','--all','--tag='+boundary,*flags])
        rows.append(dict(boundary=boundary,kind=kind,result=json.loads((w/'build'/(kind+'-'+boundary+'-results.json')).read_text())['results']))
        print(r.stdout.strip(),flush=True)
(w/'results.json').write_text(json.dumps(dict(installedArchiveSHA256=hashlib.sha256((root/'lib/libaldorstd.al').read_bytes()).hexdigest(),members=members,rows=rows,qualification='Actual installed native archive, plus counted native archive decoded from identical installed AO members; Q0/Q3 clients'),indent=2)+'\n')
print('PASS installed AldorStd generic algorithms and counted-archive controls',flush=True)
