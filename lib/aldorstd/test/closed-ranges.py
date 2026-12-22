#!/usr/bin/env python3
# closed-ranges.py: Closed native bounds through separate generic clients
# and installed archives.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Closed native bounds through separate generic clients and installed archives."""
import argparse, hashlib, json, os, re, shutil, subprocess
from pathlib import Path


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--private-provider',action='store_true',help='Unregistered source experiment only')
    a=ap.parse_args();root,out=a.root.resolve(),a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    base=Path(__file__).resolve().parent.parent
    inputs=[Path(__file__).resolve(),base/'src/base/closed-range.as',base/'test/closed-ranges.as',base/'test/range-traversal.as']
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();hashes={str(p.relative_to(base)):sha(p) for p in inputs};compiler=sha(root/'bin/aldor')
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH']);rows=[];commands=[]
    def run(w,name,args):
        args=list(map(str,args));r=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=120)
        (w/(name+'.out')).write_text(r.stdout);(w/(name+'.err')).write_text(r.stderr);commands.append(dict(cwd=str(w),argv=args,exit=r.returncode))
        if r.returncode or r.stderr or any(x in r.stdout for x in ('(Error)','(Fatal Error)','Compiler bug','Program fault')):raise RuntimeError(name+': '+r.stdout+r.stderr)
        return r.stdout
    try:
        for q in (0,3):
            w=out/('Q'+str(q));w.mkdir(exist_ok=True);flags=[root/'bin/aldor','-laldorstd','-laxllib','-Q'+str(q)];objects=[]
            if a.private_provider:
                run(w,'provider',[*flags,'-Fao','-Fo',base/'src/base/closed-range.as']);objects+=['closed-range.o']
            for n in ('range-traversal','closed-ranges'):
                text=(base/'test'/(n+'.as')).read_text()
                if a.private_provider:text=text.replace('#include "aldorstd"','#include "aldorstd"\n#library RangeValues "closed-range.ao"\nimport from RangeValues;')
                (w/(n+'.as')).write_text(text)
            run(w,'generic',[*flags,'-Fao','-Fo','range-traversal.as'])
            run(w,'client',[*flags,'-Fao','-Fc','-Fx=closed-ranges','closed-ranges.as','range-traversal.o',*objects])
            iw=w/'interpreter';iw.mkdir(exist_ok=True)
            for n in ('closed-ranges.ao','range-traversal.ao')+(('closed-range.ao',) if a.private_provider else ()):shutil.copyfile(w/n,iw/n)
            for mode,cwd,args in [('native',w,[w/'closed-ranges']),('interpreter',iw,[*flags,'-Ginterp','closed-ranges.ao'])]:
                stdout=run(cwd,mode,args);m=re.fullmatch(r'ClosedRange PASS=(\d+) FAIL=0 SKIP=0\n',stdout)
                if not m or int(m[1])!=30:raise RuntimeError('Missing exact unconditional range observations: '+stdout)
                rows.append(dict(q=q,case=mode,passed=int(m[1]),failed=0))
        if hashes!={str(p.relative_to(base)):sha(p) for p in inputs} or compiler!=sha(root/'bin/aldor'):raise RuntimeError('Qualification inputs changed')
    except (RuntimeError,OSError,subprocess.TimeoutExpired) as e:rows.append(dict(passed=0,failed=1,error=str(e)))
    d=dict(passCount=sum(r['passed'] for r in rows),failCount=sum(r['failed'] for r in rows),skipCount=0,rows=rows,commands=commands,sourceHashes=hashes,compilerSha256=compiler,scope='Unregistered private source' if a.private_provider else 'Installed archive/separate client')
    (out/'results.json').write_text(json.dumps(d,indent=2)+'\n');print('ClosedRange:',d['passCount'],d['failCount'],out)
    if d['failCount']:print(rows[-1]['error'])
    return int(d['failCount']!=0)


if __name__=='__main__':raise SystemExit(main())
