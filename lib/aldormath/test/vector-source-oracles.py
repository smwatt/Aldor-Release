#!/usr/bin/env python3
# vector-source-oracles.py: Unregistered Vector value checks;
# builder/module completion is not implied.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Unregistered Vector value checks; builder/module completion is not implied."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root', type=Path, required=True)
args = parser.parse_args()
root = args.root.resolve()
lib = Path(__file__).resolve().parent.parent
src = lib/'experiments/matrices'
out = Path(os.environ.get('ALDOR_TEST_OUTPUT_ROOT', root/'testout'))/'lib/aldormath/vector-source'
out.mkdir(parents=True, exist_ok=True)
inputs = [Path(__file__).resolve(), lib/'experiments/linear-storage.as',
          *[src/name for name in ('vector-values.as', 'vector-probe.as', 'vbclient.as', 'vretain.as')]]
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
identity = {str(path.relative_to(lib)): sha(path) for path in inputs}
compiler = sha(root/'bin/aldor')
env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
           PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH'])
commands, rows = [], []


def run(work, name, argv):
    argv = list(map(str, argv))
    result = subprocess.run(argv, cwd=work, env=env, text=True,
                            capture_output=True, timeout=180)
    (work/(name+'.out')).write_text(result.stdout)
    (work/(name+'.err')).write_text(result.stderr)
    commands.append(dict(cwd=str(work), argv=argv, exit=result.returncode))
    if result.returncode or result.stderr or any(text in result.stdout for text in
        ('(Error)', '(Warning)', '(Fatal Error)', 'Compiler bug', 'Program fault')):
        raise RuntimeError(name+': '+result.stdout+result.stderr)
    return result.stdout


errors = [
    ('if false then () else error "Vector forced verification failure";',
     'Vector forced verification failure'),
    ('elt(v,-2)$V;', 'Vector: index outside bounds'),
    ('elt(v,2)$V;', 'Vector: index outside bounds'),
    ('all:ClosedRange==min$Int..max$Int;H==Vector(all,Integer);'
     'print << elt(vector((i:Int):Integer+->0)$H,0)$H << newline;',
     'Integer: not representable as Nat'),
    ('all:ClosedRange==(0@Int)..max$Int;H==Vector(all,Integer);'
     'print << elt(vector((i:Int):Integer+->0)$H,0)$H << newline;',
     'NewArray: capacity too large'),
    ('B==Builder$V;import from B;b:B:=new()$B;'
     'print << elt(build! b,0)$V << newline;', 'Linear storage: incomplete value'),
    ('B==Builder$V;import from B;b:B:=new()$B;'
     'print << elt(b,0)$B << newline;', 'Linear storage: uninitialized entry'),
    ('B==Builder$V;import from B;b:B:=new()$B;set!(b,2,7@Integer);'
     'print << elt(b,0)$B << newline;', 'Vector: index outside bounds'),
    ('B==Builder$V;import from B;b:B:=new()$B;set!(b,-1,7@Integer);'
     'set!(b,0,8@Integer);print << elt(build! b,0)$V << newline;',
     'Linear storage: incomplete value'),
    ('B==Builder$V;import from B;b:B:=new()$B;set!(b,0,7@Integer);'
     'set!(b,0,8@Integer);set!(b,0,9@Integer);'
     'print << elt(build! b,0)$V << newline;', 'Linear storage: incomplete value'),
    ('B==Builder$V;import from B;b:B:=fromValue(v)$B;clear! b;'
     'print << elt(b,0)$B << newline;', 'Linear storage: uninitialized entry'),
    ('import from String;all:ClosedRange==(0@Int)..max$Int;H==Vector(all,String);'
     'HB==Builder$H;import from HB;hb:HB:=new()$HB;'
     'print << "Vector capacity builder created" << newline;set!(hb,0,"entry");'
     'print << elt(hb,0)$HB << newline;',
     'Vector capacity builder created\nNewArray: capacity too large'),
]
try:
    for q in (0, 3):
        work = out/('Q'+str(q))
        work.mkdir(exist_ok=True)
        flags = [root/'bin/aldor', '-laldormath', '-laldorstd', '-laxllib',
                 '-Q'+str(q), '-Qno-del-assert']
        for name, path in [('linear-storage', lib/'experiments/linear-storage.as'),
                           ('vector-values', src/'vector-values.as'),
                           ('vbclient', src/'vbclient.as')]:
            run(work, name+'-compile', [*flags, '-Fao', '-Fo', path])
        objects = ['linear-storage.o', 'vector-values.o', 'vbclient.o']
        shutil.copyfile(src/'vector-probe.as', work/'vbuild.as')
        run(work, 'vbuild-compile', [*flags, '-Fao', '-Fx=vbuild', 'vbuild.as', *objects])
        interp = work/'interpreter'
        interp.mkdir(exist_ok=True)
        for name in ('linear-storage', 'vector-values', 'vbclient', 'vbuild'):
            shutil.copyfile(work/(name+'.ao'), interp/(name+'.ao'))
        for mode, cwd, argv in [('native', work, [work/'vbuild']),
                                ('interpreter', interp, [*flags, '-Ginterp', 'vbuild.ao'])]:
            text = run(cwd, 'vbuild-'+mode, argv)
            if text != 'Vector PASS=34 FAIL=0 SKIP=0\n':
                raise RuntimeError('vbuild/'+mode+': '+repr(text))
            rows.append(dict(q=q, case='values-and-builders', mode=mode, passed=34, failed=0))
        shutil.copyfile(src/'vretain.as', work/'vretain.as')
        (work/'collect.c').write_text('#include "foam_c.h"\nvoid as1Collect(void){fiStoForceGC();}\n')
        profile = '2' if 'boxing=2' in (root/'.aldor-build-profile').read_text() else '1'
        run(work, 'collect-compile', [env.get('HOST_CC', 'cc'), '-std=c99',
            '-DFOAM_BOX_REP='+profile, '-I'+str(root/'include'), '-c', 'collect.c', '-o', 'collect.o'])
        run(work, 'vretain-compile', [*flags, '-Fx=vretain', 'vretain.as', *objects, 'collect.o'])
        text = run(work, 'vretain', [work/'vretain'])
        if text != 'Vector managed PASS=65 FAIL=0 SKIP=0\n':
            raise RuntimeError('vretain: '+repr(text))
        rows.append(dict(q=q, case='nested-values-and-builder-GC', mode='native', passed=65, failed=0))
        header = ('#include "aldormath"\n#library VectorValues "vector-values.ao"\n'
            'import from VectorValues,Int,Integer,ClosedRange;\n'
            'r:ClosedRange==(-1@Int)..(1@Int);V==Vector(r,Integer);import from V;'
            'v:V:=vector((i:Int):Integer+->0)$V;\n')
        for k, (action, message) in enumerate(errors):
            (work/'vinvalid.as').write_text(header+action+'\n')
            run(work, 'invalid-'+str(k)+'-compile',
                [*flags, '-Fao', '-Fx=vinvalid', 'vinvalid.as', *objects])
            shutil.copyfile(work/'vinvalid.ao', interp/'vinvalid.ao')
            for mode, cwd, argv in [('native', work, [work/'vinvalid']),
                                    ('interpreter', interp, [*flags, '-Ginterp', 'vinvalid.ao'])]:
                text = run(cwd, 'invalid-'+str(k)+'-'+mode, argv)
                if text != message+'\nUnhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n':
                    raise RuntimeError('invalid '+str(k)+'/'+mode+': '+repr(text))
                rows.append(dict(q=q, case='invalid-'+str(k), mode=mode, passed=1, failed=0))
    if sha(root/'bin/aldor') != compiler or any(sha(lib/path) != value for path, value in identity.items()):
        raise RuntimeError('qualification inputs changed')
except Exception as error:
    rows.append(dict(case='qualification', passed=0, failed=1, error=str(error)))
result = dict(passed=sum(row['passed'] for row in rows), failed=sum(row['failed'] for row in rows),
              rows=rows, commands=commands, inputs=identity, compilerSHA256=compiler,
              scope='Unregistered ordinary-Type immutable Vector values; builder/canonical module proof incomplete.')
(out/'results.json').write_text(json.dumps(result, indent=2)+'\n')
print('Vector values PASS='+str(result['passed'])+' FAIL='+str(result['failed'])+' SKIP=0')
if result['failed']:
    print(rows[-1])
raise SystemExit(bool(result['failed']))
