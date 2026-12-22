"""Check exact positive output and explicitly report rounding characterizations."""
from pathlib import Path
import json
import os
import re
import subprocess
base=Path(__file__).resolve().parent.parent
build=Path(os.environ.get('LIBDEV_BUILD',base/'build'))
totals={}
only=os.environ.get('SCALAR_ONLY')
supported=bool(os.environ.get('SCALAR_SUPPORTED'))
for stem in ([only] if only else (['integer-test','float16-test'] if supported else ['integer-test','float-test'])):
    p=subprocess.run([str(build/stem)],text=True,capture_output=True,timeout=30)
    (build/(stem+'.out')).write_text(p.stdout)
    (build/(stem+'.err')).write_text(p.stderr)
    if p.returncode or p.stderr:
        raise SystemExit('FAIL '+stem+': '+repr(p.stdout+p.stderr))
    lines=p.stdout.splitlines()
    label='integers' if stem=='integer-test' else 'floats'
    matches=[re.fullmatch(r'PASS '+label+r': (\d+); FAIL 0; SKIP 0',l) for l in lines]
    matches=[m for m in matches if m]
    if len(matches)!=1:
        raise SystemExit('FAIL '+stem+': '+repr(p.stdout))
    totals[label]=int(matches[0][1])
    if stem=='integer-test':
        expected=['BEGIN integer streams']
        for width,signed in [(16,True),(32,True),(64,True),(16,False),(32,False),(64,False),(64,True),(64,False)]:
            expected.extend([str(-(1<<(width-1)) if signed else 0),str((1<<(width-1))-1 if signed else (1<<width)-1)])
        expected+=['END integer streams',matches[0][0]]
        if lines!=expected:raise SystemExit('FAIL integer stream output: '+repr(p.stdout))
        totals['streams']=16
    elif stem=='float16-test':
        expected=['KNOWN rounding limit: 15360 vs exact 15361',matches[0][0],'Known rounding limitations: 1']
        if lines!=expected:raise SystemExit('FAIL Float16 output: '+repr(p.stdout))
        totals['rounding_characterization']=dict(midpoint_cases=1)
    else:
        deltas=[]
        for line in lines:
            if line.startswith('ROUNDING128 '):
                lo,hi,elo,ehi=map(int,line.split()[1:])
                delta=abs((((hi%2**64)<<64)|(lo%2**64))-(((ehi%2**64)<<64)|(elo%2**64)))
                deltas.append(delta)
            elif not (line.startswith('PASS floats:') or line.startswith('KNOWN rounding limit:') or
                      line in ['Known rounding limitations: 3','Float128 general rounding discrepancies: 45']):
                raise SystemExit('FAIL unexpected float output: '+line)
        if len(deltas)!=45 or max(deltas)!=1 or sum(l.startswith('KNOWN rounding limit:') for l in lines)!=3:
            raise SystemExit('FAIL rounding characterization changed; inspect float output')
        totals['rounding_characterization']=dict(midpoint_cases=3,binary128_general_cases=45,max_observed_ulp=1)
    print(matches[0][0])
if only:
    (build/(only+'-results.json')).write_text(json.dumps(totals,indent=2)+'\n')
    raise SystemExit(0)
print('Float16: 1 documented midpoint rounding limitation (not a correctness pass).' if supported else 'Rounding limitations: 3 midpoint cases; 45 Float128 general cases differ by 1 ULP (not correctness passes).')
print('PASS integer streams: 16 exact encodings')
env=dict(os.environ,LIBDEV_BUILD=str(build))
p=subprocess.run(['python3',str(base/'test/scalar-errors.py')],env=env,text=True,capture_output=True)
print(p.stdout,end='')
if p.returncode or p.stderr: raise SystemExit(p.stderr or 'FAIL scalar errors')
m=re.fullmatch(r'Scalar errors: PASS (\d+); FAIL 0; SKIP 0\n',p.stdout)
if not m:raise SystemExit('FAIL error runner output')
totals['errors']=int(m[1])
(build/('supported-results.json' if supported else 'scalar-results.json')).write_text(json.dumps(totals,indent=2)+'\n')
