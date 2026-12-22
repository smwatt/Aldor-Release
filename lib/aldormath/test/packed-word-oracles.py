#!/usr/bin/env python3
# packed-word-oracles.py: Private packed-word source: independent tuple
# arithmetic and exact failures.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Private packed-word source: independent tuple arithmetic and exact failures."""
import argparse
import hashlib
import itertools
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
out = Path(os.environ.get('ALDOR_TEST_OUTPUT_ROOT', root/'testout'))/'lib/aldormath/packed-word'
out.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
sources = [Path(__file__).resolve(), library/'src/exponents/packed-word.as',
           library/'src/exponents/packing-geometry.as']
inputs = {str(p.relative_to(library)): sha(p) for p in sources}
products = [p for d in ('bin', 'toolbin', 'include', 'lib', 'share')
            for p in (root/d).rglob('*') if p.is_file()]
products += [p for p in root.glob('.aldor*') if p.is_file()]
identity = {str(p.relative_to(root)): sha(p) for p in sorted(products)}
env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
           PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH'])
commands, rows = [], []


def run(work, name, argv):
    argv = list(map(str, argv))
    p = subprocess.run(argv, cwd=work, env=env, text=True, capture_output=True, timeout=180)
    (work/(name+'.out')).write_text(p.stdout)
    (work/(name+'.err')).write_text(p.stderr)
    commands.append(dict(cwd=str(work), argv=argv, exit=p.returncode))
    if p.returncode or p.stderr or any(w in p.stdout for w in
        ('(Warning)', '(Error)', '(Fatal Error)', 'Compiler bug', 'Program fault')):
        raise RuntimeError(name+': '+(p.stdout+p.stderr)[-4000:])
    return p.stdout


def word(v, b):
    return sum(x << (b*i) for i, x in enumerate(v)) + (sum(v) << (b*len(v)))


def literal(x, domain='Natural'):
    return f'{x}@{domain}'


rng = random.Random(20261215)
geometries = [(1, 1), (2, 1), (3, 1), (2, 2), (3, 2), (3, 3),
              (3, 5), (5, 5), (7, 3), (9, 1), (4, 15), (3, 31), (2, 2**33-1)]
cases, lines, checks = [], [], 0
header = ['#include "aldorstd"', '#library PackedWords "pwkernel.ao"',
          'import from PackedWords, Natural, Nat, SingleInteger, Tuple Natural, Partial Natural;',
          'checks:SingleInteger:=0;',
          'verify(ok:Bool):()=={free checks;if not ok then error "Packed word verification failed";checks:=checks+1;}']
helper = '''exercise(n:Natural,d:Natural,w:Nat,x:Natural,y:Natural,lo:Natural,hi:Natural,
                   differenceExists:Bool,delta:Natural,sumExists:Bool,total:Natural):()=={
    K == PackedWordKernel(n,d,w);
    verify(valid?(x)$K);verify(valid?(y)$K);
    verify(inf(x,y)$K=lo);verify(sup(x,y)$K=hi);
    verify(inf(y,x)$K=lo);verify(sup(y,x)$K=hi);
    verify(divides?(lo,x)$K);verify(divides?(x,hi)$K);
    verify(inf(x,hi)$K=x);verify(sup(x,lo)$K=x);
    verify(grade(lo)$K+grade(hi)$K=grade(x)$K+grade(y)$K);
    p:=difference(x,y)$K;verify(defined?(p)=differenceExists);
    if differenceExists then {verify(retract(p)=delta);verify(sum(retract(p),y)$K=x);}
    if sumExists then verify(sum(x,y)$K=total);
}'''
for n, d in geometries:
    b, g = d.bit_length(), (n*d).bit_length()
    width = n*b+g
    zero, full = (0,)*n, (d,)*n
    pairs = [(zero, zero), (zero, full), (full, zero), (full, full),
             (tuple(d if i % 2 else 0 for i in range(n)),
              tuple(0 if i % 2 else d for i in range(n)))]
    if (d+1)**(2*n) <= 64:
        vectors = list(itertools.product(range(d+1), repeat=n))
        pairs += list(itertools.product(vectors, repeat=2))
    else:
        pairs += [(tuple(rng.randrange(d+1) for _ in range(n)),
                   tuple(rng.randrange(d+1) for _ in range(n))) for _ in range(27)]
    for a, c in dict.fromkeys(pairs):
        lo = tuple(min(x, y) for x, y in zip(a, c))
        hi = tuple(max(x, y) for x, y in zip(a, c))
        diff = all(x >= y for x, y in zip(a, c))
        added = all(x+y <= d for x, y in zip(a, c))
        delta = tuple(x-y for x, y in zip(a, c)) if diff else zero
        total = tuple(x+y for x, y in zip(a, c)) if added else zero
        values = [literal(n), literal(d), literal(width, 'Nat'), literal(word(a, b)),
                  literal(word(c, b)), literal(word(lo, b)), literal(word(hi, b)),
                  str(diff).lower(), literal(word(delta, b)), str(added).lower(), literal(word(total, b))]
        lines.append('exercise('+','.join(values)+');')
        checks += 12 + 2*diff + added
        cases.append(dict(n=n, d=str(d), width=width, x=list(map(str, a)), y=list(map(str, c))))
    # Construction/extraction uses the same independently encoded tuples.
    vector = tuple(rng.randrange(d+1) for _ in range(n))
    call = f'pack({",".join(literal(v) for v in vector)})$PackedWordKernel({n},{d},{width})'
    lines.append(f'verify({call}={literal(word(vector,b))});')
    checks += 1
    for i, v in enumerate(vector):
        lines.append(f'verify(component({literal(word(vector,b))},{i}@Nat)$PackedWordKernel({n},{d},{width})={literal(v)});')
        checks += 1

# Degenerate geometries must not narrow n or iterate over zero-width lanes.
for n, d, width in [(0, 31, 0), (5, 0, 0), (2**128, 0, 0)]:
    lines.append(f'exercise({literal(n)},{literal(d)},{width}@Nat,0,0,0,0,true,0,true,0);')
    checks += 15
lines += ['verify(pack()$PackedWordKernel(0,31,0)=0);',
          'verify(pack(0@Natural,0@Natural,0@Natural)$PackedWordKernel(3,0,0)=0);',
          'verify(not (valid?(1)$PackedWordKernel(0,31,0)));',
          'verify(not (valid?(1024)$PackedWordKernel(3,5,13)));',
          'verify(not (valid?(3078)$PackedWordKernel(3,5,13)));',
          'verify(not (valid?(8192)$PackedWordKernel(3,5,13)));',
          'print << "Packed word PASS=" << checks << " FAIL=0 SKIP=0" << newline;']
checks += 6
negative = [
    ('verify(false);', 'Packed word verification failed'),
    ('print << grade(0)$PackedWordKernel(3,5,12);', 'Packed exponent: geometry exceeds carrier'),
    ('print << pack(1@Natural,2@Natural)$PackedWordKernel(3,5,13);', 'Packed exponent: component count'),
    ('print << pack(6@Natural,0@Natural,0@Natural)$PackedWordKernel(3,5,13);', 'Packed exponent: component overflow'),
    ('print << component(0,3)$PackedWordKernel(3,5,13);', 'Packed exponent: component index'),
    ('print << grade(1024)$PackedWordKernel(3,5,13);', 'Packed exponent: invalid packed word'),
    ('print << inf(3078,0)$PackedWordKernel(3,5,13);', 'Packed exponent: invalid packed word'),
    ('print << sum(1026,2052)$PackedWordKernel(3,5,13);', 'Packed exponent: component overflow'),
    ('print << sum(2052,2052)$PackedWordKernel(3,5,13);', 'Packed exponent: component overflow'),
    ('print << grade(8192)$PackedWordKernel(3,5,13);', 'Packed exponent: invalid packed word')]
try:
    for q in (0, 3):
        work = out/('Q'+str(q)); work.mkdir(exist_ok=True)
        flags = [root/'bin/aldor', '-laldorstd', '-laxllib', '-Q'+str(q)]
        (work/'pwkernel.as').write_text('#include "'+str(sources[1])+'"\n')
        run(work, 'provider', [*flags, '-Fao', '-Fo', 'pwkernel.as'])
        (work/'pwclient.as').write_text('\n'.join(header+[helper]+lines)+'\n')
        run(work, 'client', [*flags, '-Fao', '-Fx=pwclient', 'pwclient.as', 'pwkernel.o'])
        interp = work/'interpreter'; interp.mkdir(exist_ok=True)
        for name in ('pwkernel', 'pwclient'):
            shutil.copyfile(work/(name+'.ao'), interp/(name+'.ao'))
        for mode, cwd, argv in [('native', work, [work/'pwclient']),
                                ('interpreter', interp, [*flags, '-Ginterp', 'pwclient.ao'])]:
            text = run(cwd, 'positive-'+mode, argv)
            if text != f'Packed word PASS={checks} FAIL=0 SKIP=0\n':
                raise RuntimeError('positive '+mode+': '+repr(text))
            rows.append(dict(q=q, mode=mode, case='tuple-oracles-and-laws', passed=checks, failed=0))
        for i, (action, message) in enumerate(negative):
            (work/'pwinvalid.as').write_text('\n'.join(header+[action])+'\n')
            run(work, f'invalid-{i}-compile', [*flags, '-Fao', '-Fx=pwinvalid', 'pwinvalid.as', 'pwkernel.o'])
            shutil.copyfile(work/'pwinvalid.ao', interp/'pwinvalid.ao')
            for mode, cwd, argv in [('native', work, [work/'pwinvalid']),
                                    ('interpreter', interp, [*flags, '-Ginterp', 'pwinvalid.ao'])]:
                text = run(cwd, f'invalid-{i}-'+mode, argv)
                if text != message+'\nUnhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n':
                    raise RuntimeError(f'invalid {i}/{mode}: '+repr(text))
                rows.append(dict(q=q, mode=mode, case=f'invalid-{i}', passed=1, failed=0))
    if any(sha(root/p) != h for p, h in identity.items()) or any(sha(library/p) != h for p, h in inputs.items()):
        raise RuntimeError('qualification input changed')
except Exception as error:
    rows.append(dict(case='qualification', passed=0, failed=1, error=str(error)))
result = dict(passed=sum(r['passed'] for r in rows), failed=sum(r['failed'] for r in rows),
              rows=rows, commands=commands, inputs=inputs, compilerSHA256=identity['bin/aldor'],
              productHashes=identity, oracleCases=cases, profile=(root/'.aldor-build-profile').read_text(),
              toolchain={k:env.get(k) for k in ('HOST_CC','ALDOR_UNICL_CC','ALDOR_UNICL_LINK')},
              scope='Private exact Natural reference word only; no finite carrier, public exponent constructor, specialization, allocation or performance admission.')
(out/'results.json').write_text(json.dumps(result, indent=2)+'\n')
print('Packed word PASS='+str(result['passed'])+' FAIL='+str(result['failed'])+' SKIP=0')
if result['failed']: print(rows[-1])
raise SystemExit(bool(result['failed']))
