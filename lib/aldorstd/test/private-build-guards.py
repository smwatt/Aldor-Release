#!/usr/bin/env python3
# private-build-guards.py: Exercise private-library output guards without
# compiling any library.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise private-library output guards without compiling any library."""
from pathlib import Path
import argparse, hashlib, json, subprocess, sys, tempfile

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--helper',type=Path,default=Path(__file__).resolve().parents[1]/'build-private.py')
    a=p.parse_args();root=a.root.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    rows=[];checks=0
    # The guarded helper forbids outputs inside its input installation. Keep
    # adversarial cases outside it so each reaches the alias guard under test.
    cases=out
    if out==root or root in out.parents:
        cases=Path(tempfile.mkdtemp(prefix='aldorstd-private-guard-cases-',dir=root.parent))
    for alias in ['installation','installation/include','installation/lib','installation/include/aldorstd-internal','installation/lib/libaldorstd.a','installation/include/axllib.as','installation/include/aldorstd-internal/storage.as','installation/.aldor-build-profile']:
        case=Path(tempfile.mkdtemp(prefix=alias.replace('/','-')+'-',dir=cases))
        sentinel=case/'sentinel';sentinel.mkdir();(sentinel/'keep').write_text('unchanged\n')
        owned=case/'owned';owned.mkdir();(owned/'aldorstd-private.json').write_text(json.dumps(dict(compilerRoot=str(root))))
        target=owned/alias;target.parent.mkdir(parents=True,exist_ok=True)
        target.symlink_to(sentinel if not alias.endswith(('.a','.as','profile')) else sentinel/'escaped')
        command=[sys.executable,str(a.helper.resolve()),'--compiler-root',str(root),'--output',str(owned)]
        proc=subprocess.run(command,text=True,capture_output=True,timeout=30)
        (case/'stdout').write_text(proc.stdout);(case/'stderr').write_text(proc.stderr)
        (out/(case.name+'.stdout')).write_text(proc.stdout);(out/(case.name+'.stderr')).write_text(proc.stderr)
        after={str(f.relative_to(sentinel)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sentinel.rglob('*') if f.is_file()}
        expected={'keep':hashlib.sha256(b'unchanged\n').hexdigest()}
        okay=proc.returncode!=0 and 'aliased' in proc.stderr and after==expected and not (owned/'build.log').exists()
        rows.append(dict(alias=alias,caseDirectory=str(case),stdout=case.name+'.stdout',stderr=case.name+'.stderr',sentinelHashes=after,argv=command,exit=proc.returncode,externalUnchanged=after==expected,buildNotStarted=not (owned/'build.log').exists(),passCount=3 if okay else 0))
        if okay:checks+=3
    result=dict(caseRoot=str(cases),passCount=checks,failCount=sum(r['passCount']==0 for r in rows),skipCount=0,rows=rows)
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Private build guards: PASS',checks,'FAIL',result['failCount'],'SKIP 0')
    return int(result['failCount']!=0)
if __name__=='__main__':raise SystemExit(main())
