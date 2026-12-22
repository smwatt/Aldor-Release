#!/usr/bin/env python3
# packing-geometry-oracles.py: Exact packing geometry only; not a
# PackedExponentVector implementation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exact packing geometry only; not a PackedExponentVector implementation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root', type=Path, required=True)
args = parser.parse_args()
root = args.root.resolve()
library = Path(__file__).resolve().parent.parent
body = library/'src/exponents/packing-geometry.as'
out = Path(os.environ.get('ALDOR_TEST_OUTPUT_ROOT', root/'testout'))/'lib/aldormath/packing-geometry'
out.mkdir(parents=True, exist_ok=True)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
inputs = {str(path.relative_to(library)): sha(path) for path in (Path(__file__).resolve(), body)}
compiler = sha(root/'bin/aldor')
env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
           PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH'])
commands, rows = [], []


def geometry(n, d):
    b, g = d.bit_length(), (n*d).bit_length()
    return b, g, n*b+g


def run(work, name, argv):
    argv = list(map(str, argv))
    result = subprocess.run(argv, cwd=work, env=env, text=True,
                            capture_output=True, timeout=180)
    (work/(name+'.out')).write_text(result.stdout)
    (work/(name+'.err')).write_text(result.stderr)
    commands.append(dict(cwd=str(work), argv=argv, exit=result.returncode))
    if result.returncode or result.stderr or any(word in result.stdout for word in
        ('(Warning)', '(Error)', '(Fatal Error)', 'Compiler bug', 'Program fault')):
        raise RuntimeError(name+': '+result.stdout+result.stderr)
    return result.stdout


positive = [(0, 0, 0), (1, 0, 0), (0, 2**256, 8), (2**128, 0, 64),
            (3, 5, 13), (3, 6, 14), (1, 2**63-1, 128), (1, 2**63, 128)]
rng = random.Random(20261214)
pool = [(n, d, w) for n in range(9) for d in
        (0, 1, 2, 3, 4, 5, 7, 8, 15, 16, 31, 32, 63, 64, 127, 128, 255)
        for w in (8, 16, 32, 64, 128) if geometry(n, d)[2] <= w]
positive.extend(rng.sample([case for case in pool if case not in positive], 64))
negative = [(3, 5, 12), (3, 6, 13), (16, 15, 64), (8, 255, 64),
            (2**70, 1, 128), (1, 2**128, 128), (1, 255, 8), (1, 1, 1), (2, 1, 2)]
cases = [dict(n=str(n), d=str(d), width=w, expected=geometry(n,d)) for n,d,w in positive]
source = ['#include "aldorstd"', '#library PackingProbe "pgprov.ao"',
          'import from PackingProbe, GeometryProbe, Natural, Nat, SingleInteger;',
          'checks:SingleInteger:=0;',
          'verify(ok:Bool):()=={free checks;if not ok then error "Geometry verification failed";checks:=checks+1;}',
          'exercise(n:Natural,d:Natural,w:Nat,eb:Nat,eg:Nat,et:Nat):()=={',
          '(b,g,t):=derive(n,d,w)$GeometryProbe;',
          'verify(b=eb);verify(g=eg);verify(t=et);}',
          *['exercise('+','.join([f'{n}@Natural', f'{d}@Natural', f'{w}@Nat',
                                 *[f'{x}@Nat' for x in geometry(n,d)]])+');'
            for n,d,w in positive],
          'print << "Geometry PASS=" << checks << " FAIL=0 SKIP=0" << newline;']
try:
    for q in (0, 3):
        work = out/('Q'+str(q)); work.mkdir(exist_ok=True)
        flags = [root/'bin/aldor', '-laldorstd', '-laxllib', '-Q'+str(q), '-Qno-del-assert']
        provider = ('#include "aldorstd"\nGeometryProbe:with{'
                    'derive:(Natural,Natural,Nat)->(Nat,Nat,Nat); }==add{\n'
                    '#include "'+str(body)+'"\n'
                    'derive(n:Natural,d:Natural,w:Nat):(Nat,Nat,Nat)==packingGeometry(n,d,w);\n}\n')
        (work/'pgprov.as').write_text(provider)
        run(work, 'provider', [*flags, '-Fao', '-Fo', 'pgprov.as'])
        (work/'pgclient.as').write_text('\n'.join(source)+'\n')
        run(work, 'client', [*flags, '-Fao', '-Fx=pgclient', 'pgclient.as', 'pgprov.o'])
        interp = work/'interpreter'; interp.mkdir(exist_ok=True)
        for name in ('pgprov', 'pgclient'):
            shutil.copyfile(work/(name+'.ao'), interp/(name+'.ao'))
        for mode, cwd, argv in [('native', work, [work/'pgclient']),
                                ('interpreter', interp, [*flags, '-Ginterp', 'pgclient.ao'])]:
            expected = len(positive)*3
            text = run(cwd, 'positive-'+mode, argv)
            if text != f'Geometry PASS={expected} FAIL=0 SKIP=0\n':
                raise RuntimeError('positive '+mode+': '+repr(text))
            rows.append(dict(q=q, mode=mode, case='exact-geometry', passed=expected, failed=0))
        actions = [('error "Geometry forced failure";', 'Geometry forced failure')]
        actions += [(f'(b,g,t):=derive({n}@Natural,{d}@Natural,{w}@Nat)$GeometryProbe;'
                     'print << t << newline;', 'Packed exponent: geometry exceeds carrier')
                    for n,d,w in negative]
        for i, (action, message) in enumerate(actions):
            (work/'pginvalid.as').write_text('\n'.join(source[:3])+'\n'+action+'\n')
            run(work, f'invalid-{i}-compile', [*flags, '-Fao', '-Fx=pginvalid', 'pginvalid.as', 'pgprov.o'])
            shutil.copyfile(work/'pginvalid.ao', interp/'pginvalid.ao')
            for mode, cwd, argv in [('native', work, [work/'pginvalid']),
                                    ('interpreter', interp, [*flags, '-Ginterp', 'pginvalid.ao'])]:
                text = run(cwd, f'invalid-{i}-'+mode, argv)
                if text != message+'\nUnhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n':
                    raise RuntimeError(f'invalid {i}/{mode}: '+repr(text))
                rows.append(dict(q=q, mode=mode, case=f'invalid-{i}', passed=1, failed=0))
    if sha(root/'bin/aldor') != compiler or any(sha(library/p) != h for p,h in inputs.items()):
        raise RuntimeError('qualification inputs changed')
except Exception as error:
    rows.append(dict(case='qualification', passed=0, failed=1, error=str(error)))
result = dict(passed=sum(r['passed'] for r in rows), failed=sum(r['failed'] for r in rows),
              rows=rows, commands=commands, inputs=inputs, compilerSHA256=compiler,
              oracleCases=cases, negativeCases=[dict(n=str(n),d=str(d),width=w) for n,d,w in negative],
              scope='Private exact geometry only, ordinary Natural/Nat parameters; no PackedExponentVector carrier, operations or performance qualification.')
(out/'results.json').write_text(json.dumps(result, indent=2)+'\n')
print('Packing geometry PASS='+str(result['passed'])+' FAIL='+str(result['failed'])+' SKIP=0')
if result['failed']: print(rows[-1])
raise SystemExit(bool(result['failed']))
