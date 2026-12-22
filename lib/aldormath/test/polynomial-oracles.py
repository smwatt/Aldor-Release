#!/usr/bin/env python3
# polynomial-oracles.py: Independent Fraction coefficient oracles for the
# unregistered polynomial candidate.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent Fraction coefficient oracles for the unregistered polynomial candidate."""
from fractions import Fraction
from pathlib import Path
from math_test_source import public_source, copy_client
import argparse, hashlib, json, os, random, re, shlex, shutil, subprocess


def trim(a):
    a = list(a)
    while a and not a[-1]:
        a.pop()
    return a


def plus(a, b):
    return trim([(a[i] if i < len(a) else 0)+(b[i] if i < len(b) else 0)
                 for i in range(max(len(a), len(b)))])


def times(a, b):
    # Independent exact-language oracle, using coefficient diagonals.
    return trim([sum((a[i]*b[k-i] for i in range(len(a)) if 0 <= k-i < len(b)), Fraction())
                 for k in range(max(0, len(a)+len(b)-1))]) if a and b else []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument("--installed", action="store_true", help="Use only public installed Math archives")
    args = parser.parse_args()
    root, out = args.root.resolve(), args.output.resolve()
    base = Path(__file__).resolve().parent.parent
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH'])
    source_files = [base/'src/categories/polynomial-type.as',
                    base/'src/polynomials/univariate-values.as',
                    base/'src/polynomials/polynomial-builder-body.as',
                    base/'src/polynomials/polynomial-euclidean.as', Path(__file__), base/"test/math_test_source.py",
                    *[base/'test'/name for name in ('polynomials.as', 'polynomial-gc.as',
                       'negative-polynomial-builder.as', 'negative-polynomial-gcd.as',
                       'builder-clients.as','coefficient-laws.as')]]
    source_hashes = {str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in source_files}
    commands, rows = [], []
    rng = random.Random(20261214)
    body, oracle_assertions = [], 0

    def scalar(c):
        c = Fraction(c)
        return f'fraction(({c.numerator})@Integer, ({c.denominator})@Integer)'

    def polynomial(a):
        return ' + '.join(f'monom({scalar(c)}, {i}@Natural)' for i, c in enumerate(a) if c) or '0@P'

    def expect(expression, coefficients):
        nonlocal oracle_assertions
        a = trim(coefficients)
        body.append(f'actual := {expression};')
        if not a:
            body.append('check(zero? actual);')
            oracle_assertions += 1
        else:
            body.append(f'check(not zero? actual); check(degree(actual) = {len(a)-1}@Natural);')
            oracle_assertions += 2
            for i, c in enumerate(a):
                body.append(f'check(coeff(actual, {i}@Natural) = {scalar(c)});')
                oracle_assertions += 1
        body.append(f'check(coeff(actual, {len(a)+1}@Natural) = 0@Q);')
        oracle_assertions += 1

    # Generate coefficients independently, including zero, sparse, rational and
    # unrestricted-size values. Division inputs are built from independently
    # known quotient/remainder, rather than reproducing the production loop.
    for case in range(18):
        body += [f'oracleCase{case}():() == {{', 'actual:P := 0;']
        width = (1, 7, 31, 97, 127)[case % 5]
        def sample(n):
            return trim([Fraction(rng.getrandbits(width)*rng.choice((-1, 0, 1)),
                                  rng.randrange(1, 20)) for _ in range(n)])
        a, b = sample(case % 7), sample(1+case % 5)
        if not b:
            b = [Fraction(1)]
        body.append(f'p{case}:P := {polynomial(a)}; q{case}:P := {polynomial(b)};')
        p, q = f'p{case}', f'q{case}'
        expect(p, a)
        expect(f'{p}+{q}', plus(a, b))
        expect(f'{p}-{q}', plus(a, [-c for c in b]))
        expect(f'{p}*{q}', times(a, b))
        factor = Fraction(rng.randrange(-7, 8), rng.randrange(1, 9))
        expect(f'{scalar(factor)}*{p}', [factor*c for c in a])
        expect(f'{p}*{scalar(factor)}', [c*factor for c in a])
        remainder = sample(max(0, len(b)-1))
        dividend = plus(times(a, b), remainder)
        body.append(f'(quotient, remainder) := divide(({polynomial(dividend)}), {q});')
        expect('quotient', a)
        expect('remainder', remainder)
        # An independently known common factor with distinct remaining roots.
        k = case-9
        common = [Fraction(-k), Fraction(1)]
        f = times(times(common, common), [Fraction(-k-1), Fraction(1)])
        g = times(common, [Fraction(-k-2), Fraction(1)])
        body.append(f'f{case}:P := {polynomial(f)}; g{case}:P := {polynomial(g)};')
        expect(f'gcd(f{case}, g{case})', common)
        body.append(f'(d, u, v) := gcdex(f{case}, g{case});')
        expect('d', common)
        expect(f'u*f{case}+v*g{case}', common)
        # The builder publishes immutable values, empties, and can share an old
        # value safely before coefficient replacement and reuse through an alias.
        body.append(f'builder:B := new({p})$B; alias:B := builder; published:P := build!(builder);')
        expect('published', a)
        body.append(f'setCoeff!(alias, 1@Natural, {scalar(factor)});')
        expect('published', a)
        expect('build!(alias)', [Fraction(0), factor])
        expect('build!(builder)', [])
        body += ['}', f'oracleCase{case}();']
    driver = '''#include "aldormath"
#library PolynomialValues "univariate-values.ao"
import from PolynomialValues, SingleInteger, Natural, Integer;
Q == QuotientField Integer;
P == UnivariatePolynomial Q;
B == Builder$P;
import from Q, P;
checks:SingleInteger := 0;
check(ok:Bool):() == {
    free checks;
    if not ok then error "Independent polynomial oracle mismatch";
    checks := checks + 1;
}
'''+ '\n'.join(body)+ '\nprint << "Polynomial oracles PASS=" << checks << " FAIL=0 SKIP=0" << newline;\n'

    def run(work, name, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, cwd=work, env=env, text=True,
                                capture_output=True, timeout=180)
        (work/(name+'.out')).write_text(result.stdout)
        (work/(name+'.err')).write_text(result.stderr)
        commands.append(dict(cwd=str(work), argv=argv, exit=result.returncode))
        if result.returncode or result.stderr or '(Error)' in result.stdout or 'Compiler bug' in result.stdout:
            raise RuntimeError(name+': '+(result.stdout+result.stderr)[-3000:])
        return result.stdout

    try:
        for q in (0, 3):
            work = out/('Q'+str(q))
            work.mkdir(exist_ok=True)
            flags = [root/'bin/aldor', '-laldormath', '-laldorstd', '-laxllib', '-Q'+str(q)]
            provider_objects=[] if args.installed else ['polynomial-type.o','univariate-values.o']
            if not args.installed:
                run(work, 'category', [*flags, '-Fao', '-Fo', base/'src/categories/polynomial-type.as'])
                run(work, 'provider', [*flags, '-Fao', '-Fo', base/'src/polynomials/univariate-values.as'])
            if args.installed: driver=public_source(driver)
            (work/'oracle-client.as').write_text(driver)
            run(work, 'client', [*flags, '-Fao', '-Fc', '-Ffm', '-Fx=oracle-client',
                               'oracle-client.as', *provider_objects])
            # Complete frozen-contract client is separately compiled from the
            # production generic module/builder client and noncommutative ring.
            for name in ('generic.as', 'matrix-fixture.as', 'polynomials.as', 'polynomial-gc.as',
                         'builder-clients.as','coefficient-laws.as'):
                copy_client(base/'test'/name, work/name, args.installed)
            for name in ('generic', 'matrix-fixture','builder-clients'):
                run(work, name, [*flags, '-Fao', '-Fo', name+'.as'])
            objects = [*provider_objects, 'generic.o', 'matrix-fixture.o','builder-clients.o']
            run(work, 'contracts-client', [*flags, '-Fao', '-Fx=polynomials', 'polynomials.as', *objects])
            run(work,'named-builder-client', [*flags,'-Fao','-Fx=coefficient-laws','coefficient-laws.as',*objects])
            for name in ('negative-polynomial-builder', 'negative-polynomial-gcd'):
                copy_client(base/'test'/(name+'.as'), work/(name+'.as'), args.installed)
                argv = list(map(str, [*flags, '-Fao', name+'.as']))
                result = subprocess.run(argv, cwd=work, env=env, text=True, capture_output=True, timeout=180)
                (work/(name+'.out')).write_text(result.stdout)
                (work/(name+'.err')).write_text(result.stderr)
                commands.append(dict(cwd=str(work), argv=argv, exit=result.returncode))
                if not result.returncode or '(Error)' not in result.stdout or any(
                        token in result.stdout+result.stderr for token in ('Compiler bug','Program fault','(Fatal Error)')):
                    raise RuntimeError(name+': invalid constructor use was not rejected')
                rows.append(dict(q=q, case=name, passed=1, failed=0))
            # Native forced collection uses the existing runtime operation.
            (work/'gc-control.c').write_text('#include "foam_c.h"\nvoid as1Collect(void) { fiStoForceGC(); }\n')
            box = '2' if 'boxing=2' in (root/'.aldor-build-profile').read_text() else '1'
            cc = shlex.split(env.get('HOST_CC', 'cc'))
            run(work, 'gc-control', [*cc, '-std=c99', '-DFOAM_BOX_REP='+box,
                                    '-I'+str(root/'include'), '-c', 'gc-control.c', '-o', 'gc-control.o'])
            run(work, 'gc-client', [*flags, '-Fx=polynomial-gc', 'polynomial-gc.as',
                                   *provider_objects, 'gc-control.o'])
            output = run(work, 'gc-native', [work/'polynomial-gc'])
            if output != 'Polynomial GC PASS=20 FAIL=0 SKIP=0\n':
                raise RuntimeError('GC retention/reuse: '+output)
            rows.append(dict(q=q, case='native-GC', passed=20, failed=0))
            errors = (
                ('degree(0@P)', 'UnivariatePolynomial: degree of zero'),
                ('tdegree(0@P)', 'UnivariatePolynomial: trailing degree of zero'),
                ('(unusedQuotient,unusedRemainder):=divide(1@P,0@P)', 'UnivariatePolynomial: division by zero'),
                ('exactDivide(1@P,monom(1@Q,1@Natural))', 'UnivariatePolynomial: nonexact division'),
                ('monom(1@Q,coerce(max$Nat)$Natural)', 'UnivariatePolynomial: exponent too large'),
            )
            for i, (expression, message) in enumerate(errors):
                text = driver[:driver.index('checks:SingleInteger')].replace('SingleInteger, Natural','SingleInteger, Nat, Natural')
                (work/'error-client.as').write_text(text+expression+';\n')
                run(work, 'error-compile-'+str(i), [*flags, '-Fx=error-client', 'error-client.as',
                                                  *provider_objects])
                output = run(work, 'error-native-'+str(i), [work/'error-client'])
                if not output.splitlines() or output.splitlines()[0] != message or 'Unhandled Exception: RuntimeError' not in output:
                    raise RuntimeError('wrong invalid-input diagnostic: '+output)
                rows.append(dict(q=q, case='error-'+str(i), passed=1, failed=0))
            interpreter = work/'interpreter'
            interpreter.mkdir(exist_ok=True)
            for name in (*([] if args.installed else ['polynomial-type.ao','univariate-values.ao']), 'oracle-client.ao',
                         'generic.ao', 'matrix-fixture.ao', 'polynomials.ao','builder-clients.ao','coefficient-laws.ao'):
                shutil.copyfile(work/name, interpreter/name)
            for mode, cwd, argv in (
                ('native', work, [work/'oracle-client']),
                ('interpreter', interpreter, [*flags, '-Ginterp', 'oracle-client.ao']),
            ):
                output = run(cwd, mode, argv)
                match = re.fullmatch(r'Polynomial oracles PASS=(\d+) FAIL=0 SKIP=0\n', output)
                if not match or int(match[1]) != oracle_assertions:
                    raise RuntimeError(mode+': missing/excess oracle assertions: '+output[-1000:])
                rows.append(dict(q=q, mode=mode, case='oracles', passed=int(match[1]), failed=0))
                contract_argv = [work/'polynomials'] if mode == 'native' else [*flags, '-Ginterp', 'polynomials.ao']
                output = run(cwd, 'contracts-'+mode, contract_argv)
                if output != 'AldorMath polynomial PASS=41 FAIL=0 SKIP=0\n':
                    raise RuntimeError('complete polynomial contract: '+output)
                rows.append(dict(q=q, mode=mode, case='contracts', passed=41, failed=0))
                named_args=[work/'coefficient-laws'] if mode=='native' else [*flags,'-Ginterp','coefficient-laws.ao']
                output=run(cwd,'named-builders-'+mode,named_args)
                if output!='Named builders PASS=16 FAIL=0 SKIP=0\n':
                    raise RuntimeError('Named builder contracts: '+output)
                rows.append(dict(q=q,mode=mode,case='named-builder-contracts',passed=16,failed=0))
    except (RuntimeError, subprocess.TimeoutExpired, OSError) as error:
        rows.append(dict(passed=0, failed=1, reason=str(error)))
    if any(hashlib.sha256(p.read_bytes()).hexdigest() != source_hashes[str(p.relative_to(base))]
           for p in source_files):
        rows.append(dict(passed=0, failed=1, reason='Source changed during qualification'))
    payload = dict(status='INSTALLED public archives' if args.installed else 'SOURCE providers',
                   rows=rows, commands=commands, expectedAssertions=oracle_assertions,
                   passed=sum(r['passed'] for r in rows), failed=sum(r['failed'] for r in rows),
                   compilerSha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),
                   sourceHashes=source_hashes)
    (out/'results.json').write_text(json.dumps(payload, indent=2)+'\n')
    print(f"Polynomial candidate oracles PASS={payload['passed']} FAIL={payload['failed']}; {out}")
    if payload['failed']:
        print(rows[-1]['reason'])
    return int(payload['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
