#!/usr/bin/env python3
# prepare-compiler-cohort.py: Build only AldorStd in an owned compiler
# copy, then match native options.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build only AldorStd in an owned compiler copy, then match native options.

No compiler/runtime is built or changed. Library sources are frozen once in
the output; use the same --source directory for all compiler cohorts.
"""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--source',type=Path,help='Previously frozen AldorStd src/ plus build.sh')
p.add_argument('--cc',default='/usr/bin/clang')
p.add_argument('--optimization',choices=['O1','O2','O3'],default='O3')
a=p.parse_args();src=a.root.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
if src==out or src in out.parents:p.error('Output must be outside the input installation')
rt=out/'ordinary/installation'
if rt.exists():p.error('Choose a fresh owned output; existing products are not silently reused')
rt.mkdir(parents=True)
for name in ['bin','toolbin','include','lib','share']:
    if(src/name).exists():shutil.copytree(src/name,rt/name,symlinks=True)
shutil.copyfile(src/'.aldor-build-profile',rt/'.aldor-build-profile')
library=Path(__file__).resolve().parent.parent
snapshot=out/'source'
if a.source:snapshot=a.source.resolve()
else:
    snapshot.mkdir();shutil.copytree(library/'src',snapshot/'src')
    shutil.copyfile(library/'build.sh',snapshot/'build.sh')
hashes={str(f.relative_to(snapshot)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(snapshot.rglob('*'))if f.is_file()}
profile=dict(line.split('=',1)for line in(src/'.aldor-build-profile').read_text().splitlines()if'='in line)
cc=profile['cc'];cxx=profile['cxx'];boxing=profile['boxing']
env=dict(os.environ,ALDORROOT=str(rt),PATH=str(rt/'bin')+':'+str(rt/'toolbin')+':/opt/local/bin:'+os.environ['PATH'],ALDOR_CC=cc,ALDOR_CXX=cxx,ALDOR_TOOLCHAIN='gcc'if'gcc'in cc else'clang',ALDOR_BOX_REP='NanBox'if boxing=='2'else'LoBox',PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(out/'tmp'))
Path(env['TMPDIR']).mkdir()
inputs=['bin/aldor','lib/libfoam.a','lib/libfoamlib.a','lib/libaxllib.al','lib/libaxllib.a']
before={s:hashlib.sha256((src/s).read_bytes()).hexdigest()for s in inputs}
with(out/'ordinary-build.log').open('w')as log:
    r=subprocess.run(['bash',snapshot/'build.sh','build'],cwd=snapshot,env=env,stdout=log,stderr=subprocess.STDOUT)
if r.returncode:raise RuntimeError('Ordinary library build failed; see '+str(out/'ordinary-build.log'))
with(out/'native-control.log').open('w')as log:
    r=subprocess.run([sys.executable,library/'bench/native-control.py','--root',rt,'--output',out/'matched','--cc',a.cc,'--optimization',a.optimization],env=env,stdout=log,stderr=subprocess.STDOUT)
if r.returncode:raise RuntimeError('Native control failed; see '+str(out/'native-control.log'))
for rel,h in before.items():
    assert hashlib.sha256((src/rel).read_bytes()).hexdigest()==h,rel
    assert hashlib.sha256((out/'matched/installation'/rel).read_bytes()).hexdigest()==h,rel
(out/'source.json').write_text(json.dumps(dict(inputInstallation=str(src),sourceDirectory=str(snapshot),sourceHashes=hashes,compilerRuntimeHashes=before,nativeCC=a.cc,nativeOptimization=a.optimization,scope='Only AldorStd rebuilt; unchanged mathematical sources; no compiler/runtime rebuild'),indent=2)+'\n')
print('PASS owned matched compiler cohort',out/'matched/installation')
