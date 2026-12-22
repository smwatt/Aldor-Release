#!/usr/bin/env python3
# check.py: AldorMath exact-source qualification, independent fractions and
# diagnostics.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""AldorMath exact-source qualification, independent fractions and diagnostics."""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--comprehensive', action='store_true')
    parser.add_argument('--case', choices=('all', 'exact', 'prime', 'complex', 'polynomial', 'matrix-source', 'vector-source', 'packing-geometry', 'packed-word', 'monoid'), default='all')
    args = parser.parse_args()
    root = args.root.resolve()
    library = Path(__file__).resolve().parent.parent
    modules=[line for line in (library/'src/modules.list').read_text().splitlines() if line]
    inputs=[Path(__file__).resolve(),library/'src/modules.list',
            library/'src/aldormath.as',library/'src/aldormath-internal.as',
            *[library/'src'/(module+'.as') for module in modules]]
    if args.case in ('all', 'monoid'):
        inputs += [library/'test'/name for name in ('mpowprov.as', 'mpow.as', 'mpoly.as')]
    if args.case in ('all','exact'):
        inputs += [library/'test'/name for name in ('generic.as','exact.as','matrix-fixture.as')]
    if args.case in ('all','prime'):
        inputs += [library/'test/prime.as',library/'test/native-prime-limit.as']
    if args.case=='complex':
        inputs += [library/'src/numbers/complex-values.as',library/'test/complex-client.as',library/'test/matrix-fixture.as']
    if args.case in ('all','polynomial'):
        inputs += [library/'src/polynomials'/name for name in ('polynomial-builder-body.as','polynomial-euclidean.as')]
        inputs += [library/'test'/name for name in (
            'math_test_source.py','polynomial-oracles.py','sparse-polynomial-oracles.py','algebraic-oracles.py',
            'generic.as','matrix-fixture.as','polynomials.as','polynomial-gc.as',
            'negative-polynomial-builder.as','negative-polynomial-gcd.as','builder-clients.as','coefficient-laws.as',
            'sparse-polynomials.as','polynomial-generic.as','sparse-polynomial-gc.as','negative-sparse-builder.as',
            'algebraic-laws.as','algebraic-check.as','extension-gc.as','algebraic-enumeration.as','field-client.as')]
    if args.case=='matrix-source':
        inputs += [library/'test/matrix-source-oracles.py',library/'experiments/linear-storage.as',
                   *sorted((library/'experiments/matrices').glob('*.as'))]
    if args.case=='vector-source':
        inputs += [library/'test/vector-source-oracles.py',library/'experiments/linear-storage.as',
                   *[library/'experiments/matrices'/name for name in ('vector-values.as','vector-probe.as','vbclient.as','vretain.as')]]
    if args.case=='packing-geometry':
        inputs += [library/'test/packing-geometry-oracles.py',library/'src/exponents/packing-geometry.as']
    if args.case=='packed-word':
        inputs += [library/'test/packed-word-oracles.py',library/'src/exponents/packed-word.as',
                   library/'src/exponents/packing-geometry.as']
    identity={str(p.relative_to(library)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    out = Path(os.environ.get('ALDOR_TEST_OUTPUT_ROOT', root/'testout'))/'lib/aldormath'
    out.mkdir(parents=True, exist_ok=True)
    for name in ('results.json', 'results.tsv', 'BLOCKED'):
        (out/name).unlink(missing_ok=True)
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=os.pathsep.join([str(root/'bin'), str(root/'toolbin'),
                                     os.environ['PATH']]))
    commands, rows = [], []
    passed, failed = 0, 0

    def run(work, name, argv, timeout=180):
        result = subprocess.run(list(map(str, argv)), cwd=work, env=env,
                                text=True, capture_output=True, timeout=timeout)
        (work/(name+'.out')).write_text(result.stdout)
        (work/(name+'.err')).write_text(result.stderr)
        commands.append(dict(cwd=str(work), argv=list(map(str, argv)), exit=result.returncode))
        if result.returncode or result.stderr:
            raise RuntimeError(name+' (exit '+str(result.returncode)+'): '+
                               (result.stdout+result.stderr)[-4000:])
        return result.stdout

    rng = random.Random(2901)
    oracle_source, expected = [], []
    for i in range(96 if args.comprehensive else 24):
        width = (1, 3, 17, 64, 127)[i % 5]
        a, b, c, d = [rng.getrandbits(width) for _ in range(4)]
        b, c, d = b or 1, c or 1, d or 1
        if i % 2: a = -a
        if i % 3: b = -b
        if i % 4: c = -c
        if i % 5: d = -d
        x, y = Fraction(a, b), Fraction(c, d)
        oracle_source += [f'p{i}: Q := fraction(({a})@Integer, ({b})@Integer);',
                          f'q{i}: Q := fraction(({c})@Integer, ({d})@Integer);',
                          f'emit(p{i} + q{i}); emit(p{i} - q{i});',
                          f'emit(p{i} * q{i}); emit(p{i} / q{i}); emit(p{i});']
        expected += [f'F {v.numerator} {v.denominator}' for v in (x+y, x-y, x*y, x/y, x)]

    for q in ((0, 3) if args.case in ('all', 'exact') else ()):
        work = out/('Q'+str(q))
        work.mkdir(exist_ok=True)
        try:
            for name in ('generic.as', 'exact.as', 'matrix-fixture.as'):
                shutil.copyfile(library/'test'/name, work/name)
            (work/'fraction-oracles.as').write_text('\n'.join(oracle_source)+'\n')
            flags = [root/'bin/aldor', '-laldormath', '-laldorstd', '-laxllib', '-Q'+str(q)]
            run(work, 'generic-compile', [*flags, '-Fao', '-Fo', 'generic.as'])
            run(work, 'matrix-fixture-compile', [*flags, '-Fao', '-Fo', 'matrix-fixture.as'])
            run(work, 'exact-compile', [*flags, '-Fao', '-Fc', '-Ffm', '-Fx=exact',
                                        'exact.as', 'generic.o', 'matrix-fixture.o'])
            interp = work/'interpreter'
            interp.mkdir(exist_ok=True)
            for name in ('exact.ao', 'generic.ao', 'matrix-fixture.ao'):
                shutil.copyfile(work/name, interp/name)
            for mode, cwd, argv in (
                ('native', work, [work/'exact']),
                ('interpreter', interp, [*flags, '-Ginterp', 'exact.ao']),
            ):
                lines = run(cwd, mode, argv).splitlines()
                if lines[:-1] != expected:
                    mismatch = next((i for i, (a, b) in enumerate(zip(lines, expected))
                                     if a != b), min(len(lines), len(expected)))
                    raise RuntimeError(f'{mode}: independent fraction oracle mismatch at row{mismatch}')
                match = re.fullmatch(r'AldorMath exact PASS=(\d+) FAIL=0 SKIP=0', lines[-1])
                if not match:
                    raise RuntimeError(mode+': missing assertion summary')
                checks = int(match[1]) + len(expected)
                passed += checks
                rows.append(dict(case='exact', variant='Q'+str(q), mode=mode,
                                 status='OK', checks=checks, oracleChecks=len(expected)))
            errors = [
                ('fraction(1@Integer, 0@Integer)', 'QuotientField: zero denominator'),
                ('inverse(0@Q)', 'QuotientField: inverse of zero'),
                ('exactDivide(3@Integer, 2@Integer)', 'Integer: inexact quotient'),
            ]
            for i, (expression, diagnostic) in enumerate(errors):
                name = 'error'+str(i)
                (work/(name+'.as')).write_text(
                    '#include "aldormath"\nimport from Integer;\n'
                    'Q == QuotientField Integer;\nimport from Q;\n'+expression+';\n')
                run(work, name+'-compile', [*flags, '-Fx='+name, name+'.as'])
                lines = run(work, name+'-execute', [work/name]).splitlines()
                if lines != [diagnostic, 'Unhandled Exception: RuntimeError(??)', '(Aldor error) Halt']:
                    raise RuntimeError(name+': unexpected diagnostic '+repr(lines))
                passed += 1
                rows.append(dict(case=name, variant='Q'+str(q), mode='diagnostic',
                                 status='OK', checks=1))
        except Exception as error:
            failed += 1
            rows.append(dict(case='exact', variant='Q'+str(q), mode='qualification',
                             status='ERROR', error=str(error), checks=0))
            print('FAIL AldorMath Q'+str(q)+': '+str(error), flush=True)

    if args.case in ('all', 'prime'):
        prime_source, prime_expected = [], []
        # Independently establish the large input with Lucas-Lehmer, rather
        # than reuse the implementation's Miller-Rabin decision as its oracle.
        exponent = 89
        large = (1 << exponent) - 1
        lucas = 4
        for _ in range(exponent - 2):
            lucas = (lucas * lucas - 2) % large
        if lucas != 0:
            raise RuntimeError('independent Lucas-Lehmer input oracle failed')
        moduli = [(2, 'Natural'), (211, 'Nat'), (65537, 'Nat'),
                  (281474976710339, 'Nat'), (65537, 'Natural'),
                  (281474976710339, 'Natural'), (large, 'Natural')]
        for i, (p, carrier) in enumerate(moduli):
            field = 'PF'+str(i)
            prime_source += [f'{field} == PrimeField({p}@{carrier});',
                f'import from {field};', f'check!()${field}; check(true);',
                f'check(cardinality${field} = {p}@Natural);',
                f'check(characteristic${field} = {p}@Natural);']
            for j in range(24 if args.comprehensive else 8):
                a, b = rng.randrange(-p*p, p*p), rng.randrange(1, p)
                var = f'v{i}x{j}'
                prime_source += [f'{var}: {field} := coerce(({a})@Integer)${field};',
                    f'w{i}x{j}: {field} := coerce({b}@Integer)${field};']
                exprs = [f'{var} + w{i}x{j}', f'{var} - w{i}x{j}',
                         f'{var} * w{i}x{j}', f'{var} / w{i}x{j}',
                         f'inverse(w{i}x{j})']
                inverse = pow(b, -1, p)
                results = [(a+b) % p, (a-b) % p, (a*b) % p,
                           (a*inverse) % p, inverse]
                for expression, expected_value in zip(exprs, results):
                    prime_source.append(f'print << "P " << lift({expression})${field} << newline;')
                    prime_expected.append('P '+str(expected_value))
        for q in (0, 3):
            work = out/('prime-Q'+str(q))
            work.mkdir(exist_ok=True)
            try:
                shutil.copyfile(library/'test/prime.as', work/'prime.as')
                (work/'prime-oracles.as').write_text('\n'.join(prime_source)+'\n')
                flags = [root/'bin/aldor', '-laldormath', '-laldorstd', '-laxllib', '-Q'+str(q)]
                run(work, 'compile', [*flags, '-Fao', '-Fc', '-Ffm', '-Fx=prime', 'prime.as'])
                interp = work/'interpreter'
                interp.mkdir(exist_ok=True)
                shutil.copyfile(work/'prime.ao', interp/'prime.ao')
                for mode, cwd, argv in (
                    ('native', work, [work/'prime']),
                    ('interpreter', interp, [*flags, '-Ginterp', 'prime.ao']),
                ):
                    lines = run(cwd, mode, argv).splitlines()
                    if lines[:-1] != prime_expected:
                        mismatch = next((i for i, (a, b) in enumerate(zip(lines, prime_expected))
                                         if a != b), min(len(lines), len(prime_expected)))
                        raise RuntimeError(f'{mode}: independent modular oracle mismatch at row{mismatch}: {lines[mismatch:mismatch+2]}')
                    match = re.fullmatch(r'AldorMath prime PASS=(\d+) FAIL=0 SKIP=0', lines[-1])
                    if not match:
                        raise RuntimeError(mode+': missing assertion summary')
                    checks = int(match[1]) + len(prime_expected)
                    passed += checks
                    rows.append(dict(case='prime', variant='Q'+str(q), mode=mode,
                                     status='OK', checks=checks, oracleChecks=len(prime_expected)))
                errors = [
                    ('check!()$PrimeField(341@Natural)', 'PrimeField: composite modulus'),
                    ('check!()$PrimeField(3825123056546413051@Natural)', 'PrimeField: composite modulus'),
                    ('check!()$PrimeField('+str(large*101)+'@Natural)', 'PrimeField: composite modulus'),
                    ('print << cardinality$PrimeField(1@Nat) << newline', 'PrimeField: modulus below two'),
                    ('inverse(0$PrimeField(211@Nat))$PrimeField(211@Nat)', 'PrimeField: inverse of zero'),
                    ('primeUniformBelow(0@Integer, badByte)', 'PrimeField: nonpositive sampling bound'),
                    ('primeUniformBelow(2@Integer, badByte)', 'PrimeField: invalid byte source'),
                ]
                for i, (expression, diagnostic) in enumerate(errors):
                    name = 'invalid'+str(i)
                    (work/(name+'.as')).write_text(
                        '#include "aldormath"\nimport from Integer, Natural, Nat;\n'
                        'badByte(): Nat == 256;\n'+expression+';\n')
                    run(work, name+'-compile', [*flags, '-Fx='+name, name+'.as'])
                    lines = run(work, name+'-execute', [work/name]).splitlines()
                    if lines != [diagnostic, 'Unhandled Exception: RuntimeError(??)', '(Aldor error) Halt']:
                        raise RuntimeError(name+': unexpected diagnostic '+repr(lines))
                    passed += 1
                    rows.append(dict(case='prime-'+name, variant='Q'+str(q), mode='diagnostic',
                                     status='OK', checks=1))
                limit = work/'native-limit'
                limit.mkdir(exist_ok=True)
                filename = 'native-prime-limit'
                shutil.copyfile(library/'test'/(filename+'.as'), limit/(filename+'.as'))
                run(limit, 'compile', [*flags, '-Fao', '-Fx='+filename, filename+'.as'])
                limit_interp = limit/'interpreter'
                limit_interp.mkdir(exist_ok=True)
                shutil.copyfile(limit/(filename+'.ao'), limit_interp/(filename+'.ao'))
                for mode, cwd, argv in (
                    ('native', limit, [limit/filename]),
                    ('interpreter', limit_interp, [*flags, '-Ginterp', filename+'.ao']),
                ):
                    stdout = run(cwd, mode, argv)
                    if stdout != 'Prime native limit PASS=4 FAIL=0 SKIP=0\n':
                        raise RuntimeError('native modulus limit: '+repr(stdout))
                    passed += 4
                    rows.append(dict(case='native-modulus-limit', variant='Q'+str(q),
                                     mode=mode, status='OK', checks=4))
            except Exception as error:
                failed += 1
                rows.append(dict(case='prime', variant='Q'+str(q), mode='qualification',
                                 status='ERROR', error=str(error), checks=0))
                print('FAIL AldorMath prime Q'+str(q)+': '+str(error), flush=True)

    if args.case in ('all', 'monoid'):
        for q in (0, 3):
            work = out/('monoid-Q'+str(q))
            work.mkdir(exist_ok=True)
            try:
                for name in ('mpowprov.as', 'mpow.as', 'mpoly.as'):
                    shutil.copyfile(library/'test'/name, work/name)
                flags = [root/'bin/aldor', '-laldormath', '-laldorstd', '-laxllib', '-Q'+str(q)]
                run(work, 'provider-compile', [*flags, '-Fao', '-Fo', 'mpowprov.as'])
                for name, title, objects in (
                    ('mpow', 'Monoid power', ['mpowprov.o']),
                    ('mpoly', 'Monoid polynomial', []),
                ):
                    run(work, name+'-compile', [*flags, '-Fao', '-Fx='+name, name+'.as', *objects])
                    interp = work/(name+'-interpreter')
                    interp.mkdir(exist_ok=True)
                    for member in (name+'.ao', 'mpowprov.ao'):
                        shutil.copyfile(work/member, interp/member)
                    for mode, cwd, argv in (
                        ('native', work, [work/name]),
                        ('interpreter', interp, [*flags, '-Ginterp', name+'.ao']),
                    ):
                        stdout = run(cwd, name+'-'+mode, argv)
                        match = re.fullmatch(r'AldorMath '+title+r' PASS=(\d+) FAIL=0 SKIP=0\n', stdout)
                        if not match or int(match[1]) <= 0:
                            raise RuntimeError(name+' '+mode+': missing positive check summary')
                        checks = int(match[1])
                        passed += checks
                        rows.append(dict(case=name, variant='Q'+str(q), mode=mode,
                                         status='OK', checks=checks))
                    false_name = name+'-false'
                    source = (work/(name+'.as')).read_text()
                    marker = 'print << "AldorMath '
                    if marker not in source:
                        raise RuntimeError(name+': forced-failure insertion point absent')
                    (work/(false_name+'.as')).write_text(source.replace(marker, 'verify(false);\n'+marker, 1))
                    run(work, false_name+'-compile', [*flags, '-Fao', '-Fx='+false_name,
                                                    false_name+'.as', *objects])
                    interp = work/(false_name+'-interpreter')
                    interp.mkdir(exist_ok=True)
                    for member in (false_name+'.ao', 'mpowprov.ao'):
                        shutil.copyfile(work/member, interp/member)
                    for mode, cwd, argv in (
                        ('native', work, [work/false_name]),
                        ('interpreter', interp, [*flags, '-Ginterp', false_name+'.ao']),
                    ):
                        stdout = run(cwd, false_name+'-'+mode, argv)
                        expected = ('AldorMath Monoid power assertion\n'
                                    'Unhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n')
                        if stdout != expected:
                            raise RuntimeError(false_name+' '+mode+': forced failure not observed exactly')
                        passed += 1
                        rows.append(dict(case=false_name, variant='Q'+str(q), mode=mode,
                                         status='OK', checks=1))
                negative = work/'monoid-negative.as'
                negative.write_text('#include "aldormath"\n'
                    '#library PowerFixture "mpowprov.ao"\n'
                    'import from PowerFixture, Integer;\n'
                    'M == PowerMatrix; import from M;\n'
                    'bad: M == (1@M)^(-1@Integer);\n')
                command = [*map(str, flags), '-Fao', negative.name]
                result = subprocess.run(command, cwd=work, env=env, text=True,
                                        capture_output=True, timeout=180)
                (work/'monoid-negative.out').write_text(result.stdout)
                (work/'monoid-negative.err').write_text(result.stderr)
                commands.append(dict(cwd=str(work), argv=command, exit=result.returncode))
                diagnostic = result.stdout+result.stderr
                if (result.returncode <= 0 or 'Error)' not in diagnostic
                        or "of `^'" not in diagnostic
                        or 'did not match any possible parameter type' not in diagnostic
                        or re.search(r'(?i)segmentation|assertion failed|fatal signal|internal error|not found', diagnostic)):
                    raise RuntimeError('negative exponent: required type-rejection diagnostic absent')
                passed += 1
                rows.append(dict(case='monoid-negative', variant='Q'+str(q), mode='compile',
                                 status='OK', checks=1))
            except Exception as error:
                failed += 1
                rows.append(dict(case='monoid', variant='Q'+str(q), mode='qualification',
                                 status='ERROR', error=str(error), checks=0))
                print('FAIL AldorMath Monoid Q'+str(q)+': '+str(error), flush=True)

    if args.case == 'complex':
        for q in (0, 3):
            work = out/('complex-Q'+str(q))
            work.mkdir(exist_ok=True)
            try:
                for name in ('complex-client.as', 'matrix-fixture.as'):
                    shutil.copyfile(library/'test'/name, work/name)
                shutil.copyfile(library/'src/numbers/complex-values.as', work/'complex-values.as')
                flags = [root/'bin/aldor', '-laldormath', '-laldorstd', '-laxllib', '-Q'+str(q)]
                run(work, 'provider-compile', [*flags, '-Fao', '-Fo', 'complex-values.as'])
                run(work, 'matrix-fixture-compile', [*flags, '-Fao', '-Fo', 'matrix-fixture.as'])
                run(work, 'client-compile', [*flags, '-Fx=complex', 'complex-client.as',
                                            'complex-values.o', 'matrix-fixture.o'])
                stdout = run(work, 'native', [work/'complex'])
                match = re.fullmatch(r'AldorMath complex PASS=(\d+) FAIL=0 SKIP=0\n', stdout)
                if not match:
                    raise RuntimeError('complex: missing summary')
                checks = int(match[1])
                passed += checks
                rows.append(dict(case='complex', variant='Q'+str(q), mode='native', status='OK', checks=checks))
            except Exception as error:
                failed += 1
                rows.append(dict(case='complex', variant='Q'+str(q), mode='qualification', status='ERROR', error=str(error), checks=0))
                print('FAIL AldorMath complex Q'+str(q)+': '+str(error), flush=True)

    if args.case in ('all','polynomial'):
        for name,script in (('dense','polynomial-oracles.py'),('sparse','sparse-polynomial-oracles.py'),('extension','algebraic-oracles.py')):
            work=out/('installed-'+name);work.mkdir(exist_ok=True)
            try:
                # Allow both interpreter runs and the remaining extension checks.
                timeout = 3000 if name == 'extension' and os.sys.platform == 'cygwin' else 900
                run(work,'oracles',['python3',library/'test'/script,'--installed','--root',root,'--output',work],timeout=timeout)
                data=json.loads((work/'results.json').read_text())
                if data['failed'] or data.get('skipped',0) or data['passed']<=0:
                    raise RuntimeError(name+': failed/incomplete installed oracle group')
                if data['compilerSha256']!=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest():
                    raise RuntimeError(name+': compiler changed')
                passed+=data['passed']
                rows.append(dict(case='installed-'+name,variant='Q0/Q3',mode='native/interpreter',status='OK',checks=data['passed']))
            except Exception as error:
                failed+=1
                rows.append(dict(case='installed-'+name,variant='Q0/Q3',mode='qualification',status='ERROR',checks=0,error=str(error)))
                print('FAIL AldorMath '+name+': '+str(error),flush=True)

    if args.case in ('matrix-source','vector-source','packing-geometry','packed-word'):
        case=args.case
        try:
            run(out,case+'-runner',
                ['python3',library/'test'/(case+'-oracles.py'),'--root',root],timeout=900)
            data=json.loads((out/case/'results.json').read_text())
            if data['failed']:
                raise RuntimeError(case+' runner reported failures')
            if data['compilerSHA256']!=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest():
                raise RuntimeError(case+' compiler changed')
            passed+=data['passed']
            mode='native/interpreter' if case in ('packing-geometry','packed-word') else 'native/interpreter/GC'
            rows.append(dict(case=case,variant='Q0/Q3',mode=mode,
                             status='OK',checks=data['passed']))
        except Exception as error:
            failed+=1
            rows.append(dict(case=case,variant='Q0/Q3',mode='qualification',
                             status='ERROR',checks=0,error=str(error)))
            print('FAIL AldorMath '+case+': '+str(error),flush=True)

    if any(hashlib.sha256(p.read_bytes()).hexdigest()!=identity[str(p.relative_to(library))] for p in inputs):
        failed += 1
        rows.append(dict(case='frozen-inputs',variant='registered',mode='qualification',status='ERROR',checks=0,error='Qualification inputs changed'))
    inventory={str(p.relative_to(library)):hashlib.sha256(p.read_bytes()).hexdigest()
               for directory in ('src','test') for p in (library/directory).rglob('*')
               if p.is_file() and p.suffix in ('.as','.py')}
    result = dict(passCount=passed, failCount=failed, skipCount=0, rows=rows,
                  commands=commands, sourceHashes=identity, sourceInventory=inventory,
                  unregisteredFacilities=['Complex: conditional abs detection', 'Integer self-module and mathematical builder extension views',
                    'Vector/Matrix and exponent constructors; distributed/recursive polynomial composition: not yet registered'],
                  compilerSha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest())
    (out/'results.json').write_text(json.dumps(result, indent=2)+'\n')
    reference='Python integers' if args.case in ('packing-geometry','packed-word') else 'Python fractions'
    (out/'results.tsv').write_text('suite\tvariant\ttest\tstatus\treference\tactual\n'+''.join(
        f"aldormath\t{r['variant']}\t{r['case']}-{r['mode']}\t{r['status']}\t{reference}\tresults.json\n"
        for r in rows))
    print(f'AldorMath: PASS={passed} FAIL={failed} SKIP=0; {out}', flush=True)
    return int(failed != 0)


if __name__ == '__main__':
    raise SystemExit(main())
