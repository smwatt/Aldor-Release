#!/usr/bin/env python3
# foam-nonassoc-optimizer-regression.py: Direct NonAssoc production passes,
# structural invariants and substitution witnesses.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Direct NonAssoc production passes, structural invariants and substitution witnesses."""
import argparse, hashlib, json, os, re, shlex, subprocess, tempfile
from pathlib import Path
from optimizer_observers import enabled_passes
PASSES = (
    'deadv',
    'inline',
    'cfold',
    'cprop',
    'peep',
    'retype',
    'cse',
    'deada',
    'hfold',
    'rrfmt',
    'emerg',
    'env',
    'jflow',
    'patch',
    'summary',
    'selftail',
    'killp'
)


def unit(body, locals='', formats='', extra_consts='', extra_defs='', globals=''):
    labels = [int(n) for n in re.findall('\\(Label (\\d+)\\)', body)]
    return f'''(Unit (DFmt
 (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "answer" -1 4 0 Foam) {globals})
 (DDecl Consts (Decl Prog "smoke" -1 4) {extra_consts})
 (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {formats})
 (DDef (Def (Const 0) (Prog 0 {max(labels)+1 if labels else 0} NOp 0 8192 0 0 0
 (DDecl Params) (DDecl Locals {locals}) (DFluid) (DEnv 4)
 (Seq {body} (Return (Values))))) {extra_defs}
 (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SInt 0))))'''



def guard(n=42, index=1, label=0):
    return f'(If (BCall SIntEQ (Glo {index}) (SInt {n})) {label}) (BCall Halt (SInt 117)) (Label {label})'


def prog(params, ret, body, info=0, fmt=0):
    labels = [int(n) for n in re.findall('\\(Label (\\d+)\\)', body)]
    return (f'(Prog 0 {(max(labels) + 1 if labels else 0)} '
            f'{ret} {fmt} {info} 0 0 0 (DDecl Params {params}) '
            f'(DDecl Locals) (DFluid) (DEnv 4) (Seq {body}))')


def effect_fixture(twice=False):
    # Initializer calls caller, caller substitutes a protected side-effecting actual.
    # The source oracle catches both omission of an unused argument and duplication.
    ret = '(BCall SIntPlus (Par 0) (Par 0))' if twice else '(SInt 0)'
    defs = '(Def (Const 1) ' + prog(
        '',
        'SInt',
        '(Return (OCall SInt (Const 2) (Env 0) (NonAssoc (OCall SInt (Const 3) (Env 0)))))'
    ) + ')'
    defs += ' (Def (Const 2) ' + prog('(Decl SInt "actual" -1 4)', 'SInt', '(Return ' + ret + ')') + ')'
    defs += ' (Def (Const 3) ' + prog(
        '',
        'SInt',
        '(Set (Glo 2) (BCall SIntPlus (Glo 2) (SInt 1))) (Return (SInt 3))',
        1
    ) + ')'
    text = unit(
        '(Set (Glo 2) (SInt 0)) (Set (Glo 1) (OCall SInt (Const 1) (Env 0))) ' + guard(
            6 if twice else 0
        ) + guard(1, 2, 1),
        extra_consts='(Decl Prog "caller" -1 4) (Decl Prog "consumer" -1 4) (Decl Prog "effect" -1 4)',
        extra_defs=defs,
        globals='(GDecl SInt "effects" -1 4 0 Foam)'
    )
    # The initializer-owned global must have an explicit typed static default.
    return text[:-2] + ' (Def (Glo 2) (SInt 0))))'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    ap.add_argument('--pass', dest='passes', action='append', choices=PASSES + ('pipeline',))
    a = ap.parse_args()
    root = a.build_root.resolve()
    src = a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='nonassoc-optimizer-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root))
    results = {}
    commands = []
    compiler_hash = hashlib.sha256((root / 'bin/aldor').read_bytes()).hexdigest()

    def check(k, ok, n=1):
        results[k] = dict(passed=n if ok else 0, failed=0 if ok else 1, skipped=0)

    def run(k, args, work=out):
        try:
            p = subprocess.run(
                list(map(str, args)),
                cwd=work,
                env=env,
                input='',
                text=True,
                capture_output=True,
                timeout=120
            )
            rc, so, se = (p.returncode, p.stdout, p.stderr)
        except (OSError, subprocess.TimeoutExpired) as e:
            rc, so, se = (125, '', repr(e))
        (work / (k + '.out')).write_text(so)
        (work / (k + '.err')).write_text(se)
        commands.append(dict(argv=list(map(str, args)), cwd=str(work), returncode=rc))
        return (rc, so, se)

    driver = out / 'optimizer'
    rc, so, se = run(
        'build',
        shlex.split(os.environ.get('HOST_CXX', 'c++')) + [
            '-std=c++20',
            '-I' + str(src / 'aldor/src'),
            '-I' + str(root / 'include'),
            src / 'modernization/tests/foam-nonassoc-optimizer.cpp',
            root / 'lib/libascomp.a',
            '-lm',
            '-lz',
            '-o',
            driver
        ]
    )
    check('driver-build', rc == 0)
    if rc == 0:
        rc, so, se = run('properties', [driver, 'properties'])
        m = re.search('PROPERTIES (\\d+)', so)
        check('identity-type-format-copy-hash-effects', rc == 0 and bool(m), int(m[1]) if m else 1)
        for (i, (token, bits)) in enumerate(
            [
                ('18014398509481984.e0', '4350000000000000'),
                ('1.e0', '3ff0000000000000'),
                ('-0.e0', '8000000000000000'),
                ('.5e0', '3fe0000000000000'),
                ('1.e+2', '4059000000000000')
            ]
        ):
            frc, fso, fse = run('float-good-' + str(i), [driver, 'float-text', token])
            check('canonical-float-reader/' + token, frc == 0 and 'FLOAT_BITS ' + bits in fso)
        for (i, token) in enumerate(['.e0', '1.e', '1.e+', '1..e0']):
            frc, fso, fse = run('float-bad-' + str(i), [driver, 'float-text', token])
            check('malformed-float-reader/' + token, frc == 1 and 'Program fault' not in fso + fse)
        decls = '(Decl SInt "a" -1 4) (Decl SInt "b" -1 4) (Decl SInt "c" -1 4)'
        initial = '(Set (Loc 0) (SInt 19)) (Set (Loc 1) (SInt 20)) (Set (Loc 2) (SInt 3)) '
        protected = '(NonAssoc (BCall SIntPlus (Loc 0) (Loc 1)))'
        # File initializers are intentionally not inline targets. An ordinary
        # caller gives the inliner a real eligible protected-call substitution.
        call_def = '(Def (Const 1) ' + prog(
            '',
            'SInt',
            '(Return (NonAssoc (OCall SInt (Const 2) (Env 0) (SInt 19) (SInt 23))))'
        ) + ')'
        call_def += ' (Def (Const 2) ' + prog(
            '(Decl SInt "a" -1 4) (Decl SInt "b" -1 4)',
            'SInt',
            '(Return (BCall SIntPlus (Par 0) (Par 1)))'
        ) + ')'
        tuple_defs = '(Def (Const 1) ' + prog(
            '',
            'NOp',
            '(Return (NonAssoc (OCall NOp (Const 2) (Env 0) (SInt 19) (SInt 23))))',
            fmt=5
        ) + ')'
        tuple_defs += ' (Def (Const 2) ' + prog(
            '(Decl SInt "a" -1 4) (Decl SInt "b" -1 4)',
            'NOp',
            (
                '(If (BCall SIntLT (Par 0) (SInt 0)) 0) (Return (NonAssoc (Values '
                '(Par 0) (Par 1)))) (Label 0) (Return (NonAssoc (Values (Par 0) (Par '
                '1))))'
            ),
            fmt=5
        ) + ')'
        fixtures = {
            'reference': unit(
                '(Set (Loc 0) (SInt 42)) (Set (Glo 1) (NonAssoc (Loc 0))) ' + guard(),
                '(Decl SInt "a" -1 4)'
            ),
            'protected-query-copy': unit(
                '(Set (Loc 0) (NonAssoc (BCall SizeOfSInt))) (Set (Glo 1) (Loc 0))',
                '(Decl SInt "size" -1 4)'
            ),
            'protected-boolean-copy': unit(
                (
                    '(Set (Loc 0) (NonAssoc (Bool 1))) (If (Cast Bool (Cast Word '
                    '(NonAssoc (Loc 0)))) 0) (BCall Halt (SInt 119)) (Label 0)'
                ),
                '(Decl Bool "condition" -1 4)'
            ),
            'nested': unit(
                initial + '(Set (Glo 1) (BCall SIntPlus (NonAssoc ' + protected + ') (Loc 2))) ' + guard(),
                decls
            ),
            'protected-builtin': unit(
                initial + '(Set (Glo 1) (BCall SIntPlus ' + protected + ' (Loc 2))) ' + guard(),
                decls
            ),
            'cse-group': unit(
                initial
                + '(Set (Loc 3) (BCall SIntTimes ' + protected
                + ' (Loc 2))) (Set (Loc 4) (BCall SIntTimes ' + protected
                + ' (Loc 2))) (Set (Glo 1) (BCall SIntPlus (Loc 3) (Loc 4))) '
                + guard(234),
                decls + ' (Decl SInt "x" -1 4) (Decl SInt "y" -1 4)'
            ),
            'constant': unit(
                '(Set (Glo 1) (NonAssoc (BCall SIntPlus (SInt 19) (SInt 23)))) ' + guard()
            ),
            'cast-literal': unit(
                '(Set (Glo 1) (Cast SInt (NonAssoc (Cast Word (SInt 42))))) ' + guard()
            ),
            'cast-reference': unit(
                '(Set (Loc 0) (SInt 42)) (Set (Glo 1) (Cast SInt (NonAssoc (Cast Word (Loc 0))))) ' + guard(),
                '(Decl SInt "a" -1 4)'
            ),
            'call': unit(
                '(Set (Glo 1) (OCall SInt (Const 1) (Env 0))) ' + guard(),
                extra_consts='(Decl Prog "caller" -1 4) (Decl Prog "add" -1 4)',
                extra_defs=call_def
            ),
            'tuple-return': unit(
                (
                    '(Set (Values (Loc 0) (Loc 1)) (MFmt 5 (OCall NOp (Const 1) (Env '
                    '0)))) (Set (Glo 1) (BCall SIntPlus (Loc 0) (Loc 1))) '
                ) + guard(),
                '(Decl SInt "a" -1 4) (Decl SInt "b" -1 4)',
                '(DDecl Multis (Decl SInt "a" -1 4) (Decl SInt "b" -1 4))',
                extra_consts='(Decl Prog "caller" -1 4) (Decl Prog "pair" -1 4)',
                extra_defs=tuple_defs
            ),
            'tuple': unit(
                (
                    '(Set (Values (Loc 0) (Loc 1)) (MFmt 5 (NonAssoc (BCall Nat64_Div '
                    '(Bits64 42 0 0 0 0 0 0 0) (Bits64 5 0 0 0 0 0 0 0))))) (Set (Glo 1) '
                    '(Cast SInt (Loc 0))) '
                ) + guard(8),
                '(Decl Bits64 "q" -1 4) (Decl Bits64 "r" -1 4)',
                '(DDecl Multis (Decl Bits64 "q" -1 4) (Decl Bits64 "r" -1 4))'
            ),
            'word-transport': unit(
                (
                    '(Set (Loc 0) (Cast Word (SInt 19))) (Set (Glo 1) (BCall SIntPlus '
                    '(NonAssoc (Cast SInt (Loc 0))) (SInt 23))) '
                ) + guard(),
                '(Decl Word "a" -1 4)'
            ),
            'inline-unused': effect_fixture(False),
            'inline-twice': effect_fixture(True)
        }
        for (name, text) in fixtures.items():
            depth = 0
            for c in text:
                depth += (c == '(') - (c == ')')
                if depth < 0:
                    raise AssertionError('invalid fixture ' + name)
            if depth:
                raise AssertionError('invalid fixture ' + name)
            for passname in a.passes or PASSES + ('pipeline',):
                for q in (0, 1, 2, 3) if passname == 'pipeline' else (3,):
                    work = out / (name + '-' + passname + '-Q' + str(q))
                    work.mkdir()
                    (work / 'input.fm').write_text(text)
                    rc, so, se = run(
                        'execute',
                        [driver, passname, 'input.fm', 'output.fm', str(q)],
                        work
                    )
                    key = work.name
                    check(
                        key + '/entry-audit',
                        rc == 0 and 'AUDIT 1' in so and ('ENTER ' + passname in se) and ('LEAVE ' + passname in se)
                    )
                    if rc:
                        continue
                    changed = (work / 'output.fm').read_text()
                    n = len(re.findall('\\(NonAssoc\\b', changed))
                    bars = re.search('BARRIERS (\\d+) (\\d+)', so)
                    check(key + '/count-observation', bool(bars) and int(bars[2]) == n)
                    if passname == 'peep' and name in (
                        'reference',
                        'cast-reference',
                        'call',
                        'protected-builtin'
                    ):
                        check(key + '/reference-call-boundary-retained', n == 1)
                    if passname == 'peep' and name == 'cast-literal':
                        check(
                            key + '/literal-cast-does-not-force-dynamic-value',
                            n == 0 and '(SInt 42)' in changed
                        )
                    if passname == 'peep' and name == 'nested':
                        check(key + '/same-boundary-nesting-collapsed', n == 1)
                    if passname == 'cfold' and name == 'constant':
                        check(
                            key + '/fold-inside-boundary',
                            n == 1 and 'SIntPlus' not in changed and ('(SInt 42)' in changed)
                        )
                    if passname == 'cprop' and name == 'protected-query-copy':
                        check(
                            key + '/nonliteral-boundary-retained',
                            n == 1 and bool(
                                re.search(
                                    '\\(Set\\s+\\(Glo 1(?: [^)]*)?\\)\\s+\\(Loc 0(?: [^)]*)?\\)',
                                    changed
                                )
                            )
                        )
                    if passname == 'cprop' and name == 'protected-boolean-copy':
                        check(
                            key + '/protected-literal-propagated',
                            bool(
                                re.search(
                                    '\\(If\\s+\\(Cast Bool\\s+\\(Cast Word\\s+\\(NonAssoc\\s+\\(NonAssoc\\s+\\(Bool 1\\)',
                                    changed
                                )
                            )
                        )
                    if passname == 'cprop' and name == 'reference':
                        check(
                            key + '/substitution-below-boundary',
                            n == 1 and bool(re.search('\\(NonAssoc\\s+\\(SInt\\s+42\\)', changed))
                        )
                    if passname == 'inline' and name in ('call', 'tuple-return'):
                        calls = re.search('CALLS (\\d+) (\\d+)', so)
                        check(key + '/real-inlining', bool(calls) and int(calls[1]) > int(calls[2]))
                        check(
                            key + '/exposed-compound-still-protected',
                            n >= 1 and (
                                'Values' in changed if name == 'tuple-return' else 'SIntPlus' in changed
                            )
                        )
                    if name == 'cse-group' and passname == 'cse':
                        check(
                            key + '/whole-group-commoned',
                            len(re.findall('\\(BCall\\s+SIntTimes\\b', changed)) == 1
                        )
                        check(key + '/commoned-producer-retains-boundary', n >= 1)
                    if name == 'tuple':
                        check(
                            key + '/tuple-format-preserved',
                            'MFmt' in changed and 'Multis' in changed and ('Nat64_Div' in changed) and (n == 1)
                        )
                    if passname == 'pipeline':
                        observed = {x.split()[1] for x in so.splitlines() if x.startswith('PASS ')}
                        expected = enabled_passes(q)
                        check(key + '/actual-pass-observers', observed == expected, len(expected))
                    if name in (
                        'inline-unused',
                        'inline-twice',
                        'word-transport',
                        'tuple-return',
                        'cast-literal',
                        'cast-reference'
                    ) and passname in ('inline', 'retype', 'pipeline') or (name == 'cse-group' and passname == 'cse'):
                        # Interpreter links by the serialized initializer name, so execute the
                        # optimized bytes under that exact basename rather than resolving smoke.ao
                        # beside an unrelated output.fm file.
                        (work / 'smoke.fm').write_text(changed)
                        erc, eso, ese = run(
                            'interpret',
                            [root / 'bin/aldor', '-Q0', '-Ginterp', 'smoke.fm'],
                            work
                        )
                        check(
                            key + '/runtime-single-evaluation',
                            erc == 0 and 'Unhandled Exception' not in eso + ese and (
                                'Program fault' not in eso + ese
                            )
                        )
        # Actual cfold followed by peep: barrier disappears only after a value literal exists.
        work = out / 'fold-then-peep'
        work.mkdir()
        (work / 'input.fm').write_text(fixtures['constant'])
        rc, so, se = run('fold', [driver, 'cfold', 'input.fm', 'folded.fm', '3'], work)
        if rc == 0:
            rc, so, se = run('peep', [driver, 'peep', 'folded.fm', 'optimized.fm', '3'], work)
        optimized = (work / 'optimized.fm').read_text() if rc == 0 else ''
        check(
            'fold-then-peep/safely-redundant-barrier-eliminated',
            rc == 0 and 'NonAssoc' not in optimized and ('(SInt 42)' in optimized)
        )
    check(
        'compiler-stable',
        hashlib.sha256((root / 'bin/aldor').read_bytes()).hexdigest() == compiler_hash
    )
    report = dict(
        results=results,
        commands=commands,
        compiler_sha256=compiler_hash,
        artifact_dir=str(out)
    )
    encoded = json.dumps(report, indent=2) + '\n'
    (out / 'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {
        k: sum((r[v] for r in results.values())) for (k, v) in [('PASS', 'passed'), ('FAIL', 'failed'), ('SKIP', 'skipped')]
    }
    print('NonAssoc optimizer: ' + ' '.join((f'{k}={v}' for (k, v) in totals.items())))
    print('Artifacts: ' + str(out))
    return int(bool(totals['FAIL']))
if __name__ == '__main__':
    raise SystemExit(main())
