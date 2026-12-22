#!/usr/bin/env python3
# semantic-domain-arguments.py: Paired semantic domain-argument, separate-
# AO and native/interpreter checks.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Paired semantic domain-argument, separate-AO and native/interpreter checks."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from native_test_toolchain import cc_command, cxx_command, source_calling_flag


def function(code, name):
    start = re.search(r'(?m)^CF\d+_' + name + r'\([^;]*?\)\n\{', code)
    if not start:
        raise ValueError('missing fixture function ' + name)
    return code[start.start():code.index('\nstatic struct _FiProg', start.end())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('source', type=Path)
    parser.add_argument('--baseline-root', type=Path, help='optional old-reader/no-tail compatibility control')
    parser.add_argument('--math-only', action='store_true', help='qualify an uncorrected comparison compiler')
    args = parser.parse_args()
    root, source = args.root.resolve(), args.source.resolve()
    (root / 'testout').mkdir(exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='semantic-domain-', dir=scratch))
    env = os.environ | {'ALDORROOT': str(root), 'ALDORARGS': '', 'ALDORTMP': str(out)}
    profile = (root / '.aldor-build-profile').read_text()
    boxing = re.search(r'(?m)^boxing=([12])$', profile)[1]
    commands, results = [], []

    def check(label, ok, count=1):
        results.append(dict(label=label, passed=count if ok else 0,
                            failed=0 if ok else 1, skipped=0))

    def run(label, argv, folder, selected=root, expected_error=None):
        command = list(map(str, argv))
        proc = subprocess.run(command, cwd=folder, env=env | {'ALDORROOT': str(selected)},
                              capture_output=True, text=True, timeout=90)
        (folder / (label + '.out')).write_text(proc.stdout)
        (folder / (label + '.err')).write_text(proc.stderr)
        commands.append(dict(label=label, argv=command, cwd=str(folder),
                             root=str(selected), exit=proc.returncode, expected_error=expected_error))
        ok = (proc.returncode == 0 and not proc.stderr and
              not re.search(r'\((?:Warning|Error|Fatal Error)\)', proc.stdout))
        if expected_error:
            ok = proc.returncode != 0 and expected_error in proc.stdout + proc.stderr
        check(label, ok)
        if results[-1]['failed']:
            raise RuntimeError(label + ': ' + proc.stdout + proc.stderr)
        return proc

    def generate(folder, q, selected=root, copy_source=True):
        folder.mkdir()
        for stem in ['leaf', 'provider', 'client']:
            if copy_source:
                shutil.copyfile(source / ('modernization/tests/semantic-domain-' + stem + '.as'),
                                folder / (stem + '.as'))
            run(stem + '-generate', [selected / 'bin/aldor', '-Q' + str(q),
                source_calling_flag(), '-laxllib', '-Fc', '-Ffm', '-Fao', stem + '.as'], folder, selected)

    def execute(folder, selected=root):
        code = (folder / 'client.c').read_text()
        entry = re.search(r'extern FiClos (G_\w+_client);', code)[1]
        (folder / 'driver.c').write_text(
            '#include "client.c"\nint main(void){FiBool ok=0;FiWord exn=0;'
            'fiInitialiseFpu();INIT__0_client();fiVoidBlock(ok,exn,fiCall0(void,' + entry +
            '));return ok?0:1;}\n')
        for stem in ['leaf', 'provider', 'driver']:
            run(stem + '-C99', cc_command() + ['-std=c99', '-pedantic-errors', '-O1',
                '-ffp-contract=off', '-DFOAM_BOX_REP=' + boxing, '-I' + str(selected / 'include'),
                '-c', stem + '.c', '-o', stem + '.o'], folder, selected)
        run('link', cxx_command() + ['driver.o', 'provider.o', 'leaf.o', selected / 'lib/libaxllib.a',
            selected / 'lib/libfoam.a', '-lm', '-o', 'driver'], folder, selected)
        proc = run('native', [folder / 'driver'], folder, selected)
        check(str(folder.name) + '/mathematical-results', proc.stdout == 'SEMANTIC DOMAIN PASS 43\n', 43)

    try:
        for q in [0, 3]:
            folder = out / ('Q' + str(q))
            generate(folder, q)
            execute(folder)
            if q == 3 and not args.math_only:
                code = (folder / 'client.c').read_text()
                for name, operations in [('functionAdd', ['foamc_Flo64_Add']),
                                         ('crossAdd', ['foamc_Flo64_Add']),
                                         ('functionMad', ['foamc_Flo64_Mul', 'foamc_Flo64_Add'])]:
                    body = function(code, name)
                    check(name + '/resolved-arithmetic', all(op in body for op in operations))
                    check(name + '/escaping-result-only', body.count('fi0RecNew') == 1)
                for name in ['runtimeOp', 'rawRuntimeOp', 'selectedDomain']:
                    body = function(code, name)
                    check(name + '/dynamic-dispatch', bool(re.search(r'\bfiCall\w*\(', body)))
        interpreted = out / 'interpreter'
        interpreted.mkdir()
        for stem in ['leaf.ao', 'provider.ao', 'client.as']:
            shutil.copyfile(out / 'Q3' / stem, interpreted / stem)
        proc = run('interpreter', [root / 'bin/aldor', '-Q3', source_calling_flag(),
                                  '-Ginterp', '-laxllib', 'client.as'], interpreted)
        check('interpreter/mathematical-results', proc.stdout == 'SEMANTIC DOMAIN PASS 43\n', 43)

        # Backend transport of an already optimized AO needs its code, not its
        # semantic provider libraries. Hide only this run's private providers.
        code_only = out / 'code-only'
        code_only.mkdir()
        shutil.copyfile(out / 'Q3/client.ao', code_only / 'client.ao')
        parked = []
        try:
            for stem in ['leaf', 'provider']:
                original = out / 'Q3' / (stem + '.ao')
                saved = original.with_suffix('.parked')
                original.rename(saved)
                parked.append((saved, original))
            run('AO-to-C', [root / 'bin/aldor', '-Q0', source_calling_flag(),
                           '-Fc=transport.c', 'client.ao'], code_only)
        finally:
            for saved, original in parked:
                saved.rename(original)

        if not args.math_only:
            mutator = out / 'metadata-mutator'
            run('build-metadata-mutator', cxx_command() + ['-std=c++20',
                '-I' + str(source / 'aldor/src'), '-I' + str(root / 'include'),
                source / 'modernization/tests/semantic-domain-metadata.cpp',
                '-lz', '-o', mutator], out)
            for case in ['truncated', 'invalid-constant']:
                folder = out / case
                folder.mkdir()
                for name in ['leaf.ao', 'client.as']:
                    shutil.copyfile(out / 'Q3' / name, folder / name)
                run('mutate', [mutator, out / 'Q3/provider.ao', folder / 'provider.ao', case], folder)
                run('reject-invalid-metadata', [root / 'bin/aldor', '-Q3', source_calling_flag(),
                    '-laxllib', '-Fc', 'client.as'], folder,
                    expected_error='invalid or incompatible .ao library')

        if args.baseline_root:
            baseline = args.baseline_root.resolve()
            for name, provider_root, reader in [('new-provider-old-reader', root, baseline),
                                               ('old-provider-new-reader', baseline, root)]:
                folder = out / name
                folder.mkdir()
                for stem in ['leaf', 'provider', 'client']:
                    shutil.copyfile(source / ('modernization/tests/semantic-domain-' + stem + '.as'),
                                    folder / (stem + '.as'))
                for stem in ['leaf', 'provider']:
                    run(stem + '-generate', [provider_root / 'bin/aldor', '-Q3', '-Qno-musttail',
                        '-laxllib', '-Fc', '-Ffm', '-Fao', stem + '.as'], folder, provider_root)
                run('client-generate', [reader / 'bin/aldor', '-Q3', '-Qno-musttail',
                    '-laxllib', '-Fc', '-Ffm', '-Fao', 'client.as'], folder, reader)
                execute(folder, reader)
        else:
            results.append(dict(label='historical-reader-compatibility/not-requested',
                                passed=0, failed=0, skipped=2))
    except (RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        if not results or not results[-1]['failed']:
            check('runner/' + str(error), False)
    totals = {key: sum(row[key] for row in results) for key in ['passed', 'failed', 'skipped']}
    report = dict(results=results, totals=totals, commands=commands, artifact_dir=str(out))
    (out / 'results.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Semantic domain arguments: PASS={passed} FAIL={failed} SKIP={skipped}'.format(**totals))
    print(out)
    return int(bool(totals['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
