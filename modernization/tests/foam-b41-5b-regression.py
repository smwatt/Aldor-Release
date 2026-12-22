#!/usr/bin/env python3
# foam-b41-5b-regression.py: B41.5b — Scalar Performance and Transition
# Acceptance; integrated gate.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.5b — Scalar Performance and Transition Acceptance; integrated gate."""
import argparse,json,os,re,subprocess,sys,tempfile
from pathlib import Path


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.5b-',dir=scratch))
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',ALDORROOT=str(root))
    env['ALDOR_PRIMITIVE_RESULT_FILE']=str(out/'backends.json')
    command=[sys.executable,str(src/'modernization/tests/foam-b41-0-regression.py'),str(root),str(src),
             '--case','scalar-lowering','--peep-new']
    # This stage's additional contract is direct C lowering (-fno-inline), not
    # another hosted arithmetic implementation. The scalar sweep exercises the
    # same operations on both hosts. Keep the complete old matrix in full/stress.
    if env.get('ALDOR_TEST_LEVEL','full')=='routine':command+=['--backend','native']
    p=subprocess.run(command,env=env,capture_output=True,text=True)
    (out/'backends.out').write_text(p.stdout);(out/'backends.err').write_text(p.stderr)
    data=json.loads((out/'backends.json').read_text()) if (out/'backends.json').exists() else {}
    results={'backends-runner':dict(passed=int(p.returncode==0),failed=int(p.returncode!=0),skipped=0)}
    results.update(data.get('results',{}));commands=[dict(argv=command,exit=p.returncode)]
    work=Path(data['artifact_dir']) if 'artifact_dir' in data else None
    if work:
        c=work/'scalar-lowering-Q0/generated.c'
        code=c.read_text() if c.exists() else ''
        # This is implementation selection, separate from the value assertions.
        for label,pattern in [('wrapping',r'foamc_(?:Int|Nat)(?:16|32|64)_(?:Add|Sub|Mul)\('),
                              ('bitwise',r'foamc_Bits(?:1|2|4|8|16|32|64)_(?:And|Or|Xor|Not)\('),
                              ('narrow-mask',r'fiBits[124]Value\(')]:
            ok=bool(code) and not re.search(pattern,code)
            results['C99-direct-'+label]=dict(passed=int(ok),failed=int(not ok),skipped=0)
    report=dict(step='B41.5b',artifact_dir=str(out),results=results,commands=commands,backend_artifacts=str(work))
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(x[k] for x in results.values()) for k in ('passed','failed','skipped')}
    print(json.dumps(totals));print('Artifacts: '+str(out));return int(totals['failed']!=0)

if __name__=='__main__':raise SystemExit(main())
