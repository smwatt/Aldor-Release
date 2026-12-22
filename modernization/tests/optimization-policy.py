#!/usr/bin/env python3
# optimization-policy.py: Q3+ arithmetic policy and order-independent
# explicit option precedence.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Q3+ arithmetic policy and order-independent explicit option precedence.

Link the actual compiler option parser, rather than reimplementing its selection
rules in a mock. Native code-generation equivalence is qualified separately with
the existing arithmetic/chain gates; this small gate belongs to routine builds.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    root, source = args.root.resolve(), args.source.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='optimization-policy-', dir=scratch))
    commands, results = [], {}
    env = dict(os.environ, ALDORROOT=str(root))

    def check(name, ok):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0)
        if not ok:
            raise AssertionError(name)

    def run(argv):
        argv = list(map(str, argv))
        run = subprocess.run(argv, cwd=out, env=env, capture_output=True,
                             text=True, timeout=120)
        commands.append(dict(argv=argv, exit=run.returncode,
                             stdout=run.stdout, stderr=run.stderr))
        if run.returncode:
            raise RuntimeError(run.stderr or 'command failed')
        return run.stdout

    def policy(*options):
        return {name: int(value) for name, value in re.findall(
            r'^\s*([\w-]+)\s+(-?\d+)\s*$', run([out / 'policy', *options]), re.M)}

    flags = ('unroll', 'arithmetic-coalesce', 'memory-schedule', 'native-chain',
             'native-loop-chain')
    try:
        box = re.search(r'^boxing=([12])$',
                        (root / '.aldor-build-profile').read_text(), re.M)[1]
        compiler = shlex.split(os.environ.get('HOST_CXX', 'c++'))
        run(compiler + ['-std=c++20', '-DFOAM_BOX_REP=' + box,
                        '-I' + str(source / 'aldor/src'), '-I' + str(root / 'include'),
                        source / 'modernization/tests/optimization-policy.cpp',
                        root / 'lib/libascomp.a', '-lm', '-lz', '-o', out / 'policy'])
        check('default-is-Q1', policy() == policy('1'))
        check('O-is-Q2', policy('O') == policy('2'))
        for level in range(10):
            selected = policy(str(level))
            for flag in flags:
                expected = int(level >= 3 and flag != 'arithmetic-coalesce')
                check(f'Q{level}/{flag}', selected[flag] == expected)
            check(f'Q{level}/factor', selected['unroll-factor'] == (8 if level >= 3 else 4))
        for level in (0, 1, 2, 3, 5):
            for flag in flags:
                for value, prefix in ((0, 'no-'), (1, '')):
                    option = prefix + flag
                    first, last = policy(option, str(level)), policy(str(level), option)
                    check(f'Q{level}/{option}/ordering', first == last and first[flag] == value)
        for factor in (2, 4, 8):
            option = f'unroll-factor={factor}'
            check(option, policy(option, '3') == policy('3', option)
                  and policy(option, '3')['unroll-factor'] == factor)
        check('last-level', policy('3', '2') == policy('2'))
        check('first-level', policy('2', '3') == policy('3'))
        check('last-explicit-control', policy('no-unroll', '3', 'unroll')['unroll'] == 1)
        check('numeric-explicit-control', policy('inline-limit=1.25', '3')['inline-limit'] == 125)
        check('ordinary-explicit-control', policy('no-cprop', '3')['cprop'] == 0)
        selected = policy('inline-all', '0')
        check('inline-all-dependency', selected['inline-all'] == selected['inline'] == 1)
        check('reset-clears-overrides', policy('unroll', 'unroll-factor=2', 'reset') == policy())
        check('no-all-is-explicit', all(policy('no-all', '3')[flag] == 0 for flag in flags))
        check('Algebra-Q2-workaround',
              policy('5', 'inline-all', '2', 'no-inline-all') == policy('2'))
        check('Algebra-Q1-workaround',
              policy('5', 'inline-all', '1', 'no-inline-all', 'no-inline') == policy('1'))
        basic = (source / 'lib/algebra/src/basic/build.sh').read_text()
        series = (source / 'lib/algebra/src/series/build.sh').read_text()
        for module in ('sit_interp', 'sit_shell'):
            check(module + '/build-workaround', bool(re.search(
                rf'compileAldorIntoLib\s+{module}\s+"\$@" -Q2 -Qno-inline-all', basic)))
        check('sit_duts/build-workaround', bool(re.search(
            r'compileAldorIntoLib\s+sit_duts\s+"\$@" -Q1 -Qno-inline-all -Qno-inline', series)))

        # Root the existing counted-loop fixture through an exported closure.
        # The original fixture's C driver calls a private function directly;
        # at Q3 an otherwise unreachable private function is correctly removed.
        fixture_path = source / 'modernization/tests/foam-chain-loop.py'
        spec = importlib.util.spec_from_file_location('chain_loop', fixture_path)
        fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture)
        program = fixture.fixture('AddCarry').replace(
            '(GDecl Bits1 "carry" -1 4 0 Foam)',
            '(GDecl Bits1 "carry" -1 4 0 Foam) (GDecl Clos "kernelEntry" -1 4 0 Foam)'
        ).replace('(Def (Glo 0) (Clos (Env 0) (Const 0)))',
                  '(Def (Glo 0) (Clos (Env 0) (Const 0))) '
                  '(Def (Glo 2) (Clos (Env 0) (Const 1)))')
        explicit = ['-Qunroll', '-Qunroll-factor=8', '-Qmemory-schedule',
                    '-Qnative-chain', '-Qnative-loop-chain', '-Qno-arithmetic-coalesce']
        disabled = ['-Qno-' + flag for flag in flags]
        variants = [('default', ['-Q3'], True),
                    ('explicit', ['-Q3', *explicit], True),
                    ('disabled-first', [*disabled, '-Q3'], False),
                    ('disabled-last', ['-Q3', *disabled], False)]
        variants += [(f'Q{q}', [f'-Q{q}'], False) for q in range(3)]
        variants += [(f'no-{flag}', [f'-Qno-{flag}', '-Q3'], False)
                     for flag in flags if flag != 'arithmetic-coalesce']
        generated = {}
        for name, options, selected in variants:
            work = out / name
            work.mkdir()
            (work / 'smoke.fm').write_text(program)
            run([root / 'bin/aldor', *options, '-R' + str(work),
                 '-Fc', work / 'smoke.fm'])
            generated[name] = (work / 'smoke.c').read_text()
            check(name + '/native-loop-selection',
                  ('FOAMC_CHAIN64_LOOP_BEGIN' in generated[name]) == selected)
        check('default/explicit-C-equivalence', generated['default'] == generated['explicit'])
        check('disable-order-C-equivalence', generated['disabled-first'] == generated['disabled-last'])
        cc = shlex.split(os.environ.get('HOST_CC', 'cc'))
        # Reuse the independent overlap/remainder oracle, including a forced
        # portable execution of precisely the same generated program.
        for name in ('default', 'explicit', 'disabled-first'):
            work = out / name
            (work / 'driver.c').write_text(fixture.driver(
                generated[name], 'AddCarry', 8, False, False))
            for mode, extra in [('native', []), ('portable', ['-DFOAMC_PORTABLE_CHAIN=1'])]:
                binary = work / mode
                run(cc + ['-std=c99', '-O2', '-fno-builtin', '-DFOAM_BOX_REP=' + box,
                          *extra, '-I' + str(root / 'include'), work / 'driver.c',
                          root / 'lib/libaxllib.a', root / 'lib/libfoam.a',
                          root / 'lib/libfoamlib.a', '-lm', '-o', binary])
                check(name + '/' + mode + '-oracle',
                      'PASS ' in run([binary]))
    except Exception as error:
        if not any(row['failed'] for row in results.values()):
            results['harness'] = dict(passed=0, failed=1, skipped=0)
        (out / 'failure.txt').write_text(str(error) + '\n')
        print('FAIL', error)
    report = dict(results=results, commands=commands, artifact_dir=str(out))
    encoded = json.dumps(report, indent=2) + '\n'
    (out / 'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {key: sum(row[key] for row in results.values())
              for key in ('passed', 'failed', 'skipped')}
    print('Optimization policy: PASS={passed} FAIL={failed} SKIP={skipped}'.format(**totals))
    print('artifacts=' + str(out))
    return int(bool(totals['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
