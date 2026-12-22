#!/usr/bin/env python3
# edge-controls.py: Focused historical carry-boundary and batch/GC
# controls; reuse built clients.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused historical carry-boundary and batch/GC controls; reuse built clients."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--cohort',type=Path,required=True)
p.add_argument('--reference',type=Path,help='Earlier cohort containing the same deterministic control operands')
p.add_argument('--output',type=Path,required=True)
p.add_argument('--ambient',action='store_true',help='Explicitly label observations as affected by ambient load')
p.add_argument('--check',action='store_true',help='Untimed acceptance: boundary values/allocation only; discard all clock readings')
p.add_argument('--max-load',type=float,help='Explicit diagnostic ceiling; never changes the quiet qualification')
a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
limit=a.max_load if a.max_load is not None else(20 if a.ambient else 6)
env=json.loads((a.cohort/'environment.json').read_text())
cases=[]
for x,y in [(65534,1),(65535,1),(65536,1),(456765,5),(-65535,-1)]:
    cases.append(('sum-'+str(x),[x,y,1,x+y,0,0],0,1 if a.check else 100000))
for label in ([]if a.check else['polynomial-allocated','common-mul-promotion-1']):
    original=(a.reference or a.cohort)/'extended'/label/'input.txt'
    values=[int(s,16)for s in original.read_text().split()]
    for batch in [10,100,1000,10000]:cases.append((label+'-'+str(batch),values,13 if label.startswith('polynomial')else 2,batch))
rows=[]
for name,values,op,batch in cases:
    w=a.output/name;w.mkdir(exist_ok=True);data=w/'input.txt';data.write_text('\n'.join(format(v,'x')for v in values)+'\n')
    for repetition in range(1 if a.check else 5):
        providers=['standard','historical']if repetition%2 else['historical','standard']
        for provider in providers:
            before=os.getloadavg()
            if not a.check and before[0]>limit:raise SystemExit('Control deferred: host load '+str(before))
            exe=(a.cohort/provider/'bench').resolve()
            args=[str(exe),'public','own',str(op),'0','1',str(batch),'4',str(data.resolve())]
            rt=env['installations'][provider]['root']
            r=subprocess.run(args,text=True,capture_output=True,env=dict(os.environ,ALDORROOT=rt),timeout=30)
            stem=provider+'-r'+str(repetition)
            (w/(stem+'.out')).write_text(r.stdout);(w/(stem+'.err')).write_text(r.stderr)
            after=os.getloadavg()
            sample=[v.split()for v in r.stdout.splitlines()if v.startswith('SAMPLE ')]
            if r.returncode or len(sample)!=1:raise RuntimeError(name+' '+provider+': '+r.stderr+r.stdout)
            s=sample[0]
            rows.append(dict(case=name,provider=provider,round=repetition,batch=batch,ns=None if a.check else int(s[3])/batch,allocatedBytes=int(s[4])/batch,collections=int(s[5]),objects=int(s[-1])if int(s[-1])>=0 else None,loadBefore=before,loadAfter=after,quiet=not a.check and not a.ambient and max(before[0],after[0])<=6,argv=args,executableSHA256=hashlib.sha256(exe.read_bytes()).hexdigest()))
            (a.output/'samples.json').write_text(json.dumps(rows,indent=2)+'\n')
            print('PASS',name,provider,repetition,flush=True)
(a.output/'qualification.json').write_text(json.dumps(dict(ambient=a.ambient,correctnessOnly=a.check,limit=limit,source='Existing verified competitive clients, unchanged binaries; boundary controls do not modify arithmetic.'),indent=2)+'\n')
