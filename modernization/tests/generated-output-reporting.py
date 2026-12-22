#!/usr/bin/env python3
# generated-output-reporting.py: Exercise real reference reporting with
# deterministic synthetic compiler products.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise real reference reporting with deterministic synthetic compiler products."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

src=Path(sys.argv[1]).resolve()
out=Path(tempfile.mkdtemp(prefix='generated-output-reporting-'))
root=out/'root';source=out/'source'
for p in (root/'bin',root/'testout',source/'lib/axllib/test',source/'lib/axllib/testout',source/'modernization/tests'):
    p.mkdir(parents=True)
(source/'lib/axllib/test/probe.as').write_text('-- synthetic reporting fixture\n')
(source/'modernization/tests/build43-4-output-contract.json').write_text(json.dumps(dict(cases=[
    dict(source='probe.as',output='probe.c',kind='c',options=[],accepted=True)])))
compiler=root/'bin/aldor'
compiler.write_text('''#!/usr/bin/env python3
import os,pathlib,sys
if os.environ.get('SYN_GENERATION_FAIL'):
    print('synthetic generation error: unsupported input',file=sys.stderr)
    raise SystemExit(7)
path=pathlib.Path(sys.argv[sys.argv.index('-R')+1])/'probe.c'
path.write_text('int answer = 17;\\n')
''')
compiler.chmod(0o755)
checks=0
for name,expected,fail in [('difference',42,False),('success',17,False),('generation',17,True)]:
    (source/'lib/axllib/testout/probe.c').write_text(f'int answer = {expected};\n')
    result=out/(name+'.json');env=dict(os.environ,ALDOR_PRIMITIVE_RESULT_FILE=str(result),PYTHONDONTWRITEBYTECODE='1')
    if fail:env['SYN_GENERATION_FAIL']='1'
    p=subprocess.run([sys.executable,str(src/'modernization/tests/generated-output-reference-regression.py'),
                      str(root),str(source)],env=env,capture_output=True,text=True)
    (out/(name+'.out')).write_text(p.stdout);(out/(name+'.err')).write_text(p.stderr)
    data=json.loads(result.read_text())
    assert p.returncode==int(name!='success'),(name,p.stdout,p.stderr);checks+=1
    assert not p.stderr,(name,p.stderr);checks+=1
    if name=='success':
        assert data['counts']==dict(passed=4,failed=0,skipped=0,incomplete=0);checks+=1
        assert len(p.stdout.splitlines())==1 and 'exact-reference' not in p.stdout;checks+=1
    else:
        for profile in ('modern','historical'):
            reason=data['results'][profile+'/probe.c/exact-reference']['reason']
            if name=='difference':
                assert '-int answer = 42;' in reason and '+int answer = 17;' in reason;checks+=1
                comparison=next(r for r in data['comparisons'] if r['mode']==profile)
                assert Path(comparison['difference']).is_file();checks+=1
            else:
                assert 'exit=7' in reason and 'synthetic generation error' in reason;checks+=1
                assert next(c for c in data['commands'] if c['exit']==7);checks+=1
print(f'Generated-output inline diagnostics: {checks} PASS / 0 FAIL / 0 SKIP; evidence: {out}')
