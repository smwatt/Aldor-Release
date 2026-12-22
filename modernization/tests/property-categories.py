#!/usr/bin/env python3
# property-categories.py: Executable property-category semantic
# regressions, with preserved diagnostics.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Executable property-category semantic regressions, with preserved diagnostics."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from native_test_toolchain import source_calling_flag
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded


def crashed(result):
    text = result['stdout']+result['stderr']
    return (result['timeout'] or result['exit'] is None or result['exit'] < 0 or
            any(word in text for word in ['Program fault', 'Assertion failed', 'Internal error', '(Fatal Error)']))


def accepted(result):
    text = result['stdout']+result['stderr']
    return (not crashed(result) and result['exit'] == 0 and not result['stderr']
            and '(Warning)' not in text and '(Error)' not in text)


def rejected(result, diagnostic):
    text = result['stdout']+result['stderr']
    return (not crashed(result) and result['exit'] > 0 and '(Error)' in text and diagnostic in text)


def diagnostic_controls():
    error = dict(stdout='(Error) expected rejection', stderr='', exit=1, timeout=False)
    cases = [('ordinary-rejection', rejected(error, 'expected rejection'))]
    for name, change in [('fatal-after-rejection', dict(stderr='(Fatal Error) compiler failed')),
                         ('fault-after-rejection', dict(stdout=error['stdout']+'\nProgram fault')),
                         ('signal-after-rejection', dict(exit=-4)),
                         ('timeout-after-rejection', dict(timeout=True))]:
        cases.append((name, not rejected(dict(error, **change), 'expected rejection')))
    cases.append(('warning-on-success', not accepted(dict(error, exit=0, stdout='(Warning) unexpected'))))
    return [dict(case=name, mode='harness', passed=passed, failed=0 if passed else 1, skipped=0)
            for name, passed in cases]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('source', type=Path)
    parser.add_argument('--case', action='append', default=[])
    parser.add_argument('--stage', choices=['all', 'static-identity'], default='all')
    args = parser.parse_args()
    root, source = args.root.resolve(), args.source.resolve()
    fixture = source/'modernization/tests/property-categories'
    (root/'testout').mkdir(exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='property-categories-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='', ALDORTMP=str(out/'tmp'))
    env['PATH'] = str(root/'bin')+':'+str(root/'toolbin')+':'+env.get('PATH', '')
    (out/'tmp').mkdir()
    cases = json.loads((fixture/'manifest.json').read_text())
    if args.stage != 'all':
        cases = [case for case in cases if case['stage'] == args.stage]
    if args.case:
        if set(args.case)-{case['name'] for case in cases}:
            parser.error('unknown property-category case')
        cases = [case for case in cases if case['name'] in args.case]
    results, commands = diagnostic_controls(), []

    def command(label, argv, folder):
        argv = list(map(str, argv))
        try:
            process = run_bounded(argv, cwd=folder, env=env, text=True, timeout=90)
            result = dict(argv=argv, cwd=str(folder), exit=process.returncode,
                          stdout=process.stdout, stderr=process.stderr, timeout=False)
        except subprocess.TimeoutExpired as error:
            result = dict(argv=argv, cwd=str(folder), exit=None, timeout=True,
                          stdout=error.stdout if isinstance(error.stdout, str) else (error.stdout or b'').decode(errors='replace'),
                          stderr=error.stderr if isinstance(error.stderr, str) else (error.stderr or b'').decode(errors='replace'))
        (folder/(label+'.out')).write_text(result['stdout'])
        (folder/(label+'.err')).write_text(result['stderr'])
        commands.append(dict(label=label, **result))
        return result

    for case in cases:
        for q in [0, 3]:
            modes = ['reject'] if case['reject'] else ['interpreter', 'native']
            for mode in modes:
                folder = out/f'{case["name"]}-Q{q}-{mode}'
                folder.mkdir()
                shutil.copyfile(fixture/case['source'], folder/'probe.as')
                argv = [root/'bin/aldor', f'-Q{q}', source_calling_flag(), '-laxllib']
                if mode == 'native':
                    argv += ['-V']
                argv += ['-Fao'] if mode == 'reject' else ['-Ginterp'] if mode == 'interpreter' else ['-Fx=probe']
                generated = command('compile', [*argv, 'probe.as'], folder)
                if mode == 'reject':
                    passed = rejected(generated, case['expected_diagnostic'])
                else:
                    observed = command('execute', [folder/'probe'], folder) if mode == 'native' and generated['exit'] == 0 else generated
                    passed = (accepted(generated) and accepted(observed)
                              and observed['stdout'] == case['expected_stdout'])
                results.append(dict(case=case['name'], q=q, mode=mode, passed=bool(passed),
                                    failed=0 if passed else 1, skipped=0, artifact=str(folder)))
                if not passed:
                    print(f'FAIL {case["name"]} Q{q} {mode}: {folder}', flush=True)
    if not args.case:
        for q in [0, 3]:
            for archive in [False, True]:
                folder = out/f'separate-Q{q}-{"archive" if archive else "ao"}'
                folder.mkdir()
                shutil.copyfile(fixture/'provider.as', folder/'provider.as')
                flags = [root/'bin/aldor', f'-Q{q}', source_calling_flag(), '-laxllib']
                provider = command('provider', [*flags, '-Fao', 'provider.as'], folder)
                ready = accepted(provider)
                if ready and archive:
                    packed = command('archive', [root/'bin/uniar', 'r', 'provider.al', 'provider.ao'], folder)
                    ready = accepted(packed)
                    if ready:
                        (folder/'provider.ao').rename(folder/'provider.parked')
                for name, reject in [('separate-good', False), ('separate-wrong', True)]:
                    text = (fixture/(name+'.as')).read_text()
                    if archive:
                        text = text.replace('"provider.ao"', '"provider.al"')
                    (folder/(name+'.as')).write_text(text)
                    result = command(name, [*flags, '-Ginterp' if not reject else '-Fao', name+'.as'], folder) if ready else None
                    passed = bool(result and
                                  (rejected(result, 'did not match any possible parameter type') if reject
                                   else accepted(result) and result['stdout'] == 'PASS property separate 3\n'))
                    results.append(dict(case=name, q=q, mode='archive' if archive else 'ao',
                                        passed=passed, failed=0 if passed else 1, skipped=0, artifact=str(folder)))
                    if not passed:
                        print(f'FAIL {name} Q{q} separate: {folder}', flush=True)
    counts = dict(passed=sum(r['passed'] for r in results), failed=sum(r['failed'] for r in results), skipped=0)
    (out/'summary.json').write_text(json.dumps(dict(counts=counts, results=results, commands=commands,
                                                  harness_controls=sum(r['mode'] == 'harness' for r in results)), indent=2)+'\n')
    print(f'property-categories: PASS {counts["passed"]} FAIL {counts["failed"]} SKIP 0; artifacts {out}', flush=True)
    return 1 if counts['failed'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
