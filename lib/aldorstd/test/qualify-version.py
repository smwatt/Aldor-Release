#!/usr/bin/env python3
# qualify-version.py: Qualify an explicitly selected installed compiler
# without changing it.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Qualify an explicitly selected installed compiler without changing it.

The ordinary installed gate includes the exact AS1 cold-initialization
reproducer. Optional source qualification is separate from installed products.
All outputs must be outside the input installation.
"""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys, time

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--comprehensive',action='store_true')
a=p.parse_args();root=a.root.resolve();out=a.output.resolve()
if root==out or root in out.parents:p.error('Choose an owned output outside the sealed installation')
out.mkdir(parents=True,exist_ok=True);test=Path(__file__).resolve().parent
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+':/opt/local/bin:'+os.environ['PATH'],ALDOR_TEST_OUTPUT_ROOT=str(out/'routine'),PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(out/'tmp'))
Path(env['TMPDIR']).mkdir(exist_ok=True)
names=['bin/aldor','lib/libfoam.a','lib/libfoamlib.a','lib/libaxllib.al','lib/libaxllib.a','lib/libaldorstd.al','lib/libaldorstd.a','include/foam_c.h','.aldor-build-profile']
hashes=lambda:{name:hashlib.sha256((root/name).read_bytes()).hexdigest()for name in names if(root/name).is_file()}
before=hashes();runs=[];version=subprocess.run([root/'bin/aldor','-v'],env=env,text=True,capture_output=True)
record=dict(root=str(root),version=version.stdout+version.stderr,before=before,runs=runs,scope='Native installed clients of Q3-built providers; source comprehensive qualification separately identified')
try:
    stages=[('installed',[sys.executable,test/'check.py','--root',root])]
    if a.comprehensive:
        stages += [('source-comprehensive',[sys.executable,test/'comprehensive.py','--root',root,'--output',out/'comprehensive'])]
        # The inherited full test target already runs replacement readiness.
        record['replacementReadiness']='Included in source-comprehensive test target; no duplicate gate required'
    for name,argv in stages:
        started=time.monotonic()
        with(out/(name+'.log')).open('w')as log:
            r=subprocess.run(list(map(str,argv)),env=env,stdout=log,stderr=subprocess.STDOUT)
        runs.append(dict(stage=name,argv=list(map(str,argv)),exit=r.returncode,seconds=time.monotonic()-started,log=name+'.log'))
        print(('PASS'if r.returncode==0 else'FAIL'),name,flush=True)
        if r.returncode:raise RuntimeError(name+' failed; retained '+str(out/(name+'.log')))
    record['installedResults']=json.loads((out/'routine/lib/aldorstd/results.json').read_text())
    record['status']='PASS'
finally:
    record['after']=hashes();record['installationUnchanged']=record['after']==before
    (out/'qualification.json').write_text(json.dumps(record,indent=2)+'\n')
    if not record['installationUnchanged']:raise RuntimeError('Input installation changed during qualification')
