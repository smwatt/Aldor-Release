#!/usr/bin/env python3
# packed-map-embeddings.py: Nested packed maps preserve ordered raw/box
# effects and single evaluation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Nested packed maps preserve ordered raw/box effects and single evaluation."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root', type=Path)
    ap.add_argument('source', type=Path)
    ap.add_argument('--output', type=Path)
    variants = ap.add_mutually_exclusive_group()
    variants.add_argument('--wide', action='store_true', help='full128 raw result with explicit Generic storage')
    variants.add_argument('--floats', action='store_true', help='existing fixed-float packed signatures')
    variants.add_argument('--defaults', action='store_true', help='selected raw/box and packed method category defaults')
    args = ap.parse_args()
    root, source = args.root.resolve(), args.source.resolve()
    fixture = source / ('modernization/tests/packed-map-wide-results.as' if args.wide else
                        'modernization/tests/packed-map-fixed-floats.as' if args.floats else
                        'modernization/tests/packed-map-embeddings.as')
    value_count = 12 if args.wide else 24 if args.floats else 15
    (root / 'testout').mkdir(exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = (args.output or Path(tempfile.mkdtemp(prefix='packed-map-embeddings-', dir=scratch))).resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root / 'bin') + ':' + str(root / 'toolbin') + ':' + os.environ['PATH'])
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    paths = [Path(__file__).resolve(), fixture, root / 'bin/aldor',
             root / 'lib/libascomp.a', root / 'lib/libaxllib.al', root / 'lib/libaxllib.a',
             *[source / 'aldor/src' / name for name in
               ('genfoam.cpp', 'gf_imps.cpp', 'absyn.cpp', 'absyn.h',
                'tinfer.cpp', 'ti_tdn.cpp')],
             root / '.aldor-build-profile']
    if args.wide or args.floats:
        paths += [root / 'lib/libaldorstd.al', root / 'lib/libaldorstd.a']
    pins = {str(p): sha(p) for p in paths}
    records, commands, deferred = {}, [], []

    def check(name, ok, count=1, reason='', skip=False):
        records[name] = dict(passed=count if ok else 0, failed=int(not ok and not skip),
                             skipped=int(skip), reason=reason if not ok else '')
        if not ok:
            print(('SKIP ' if skip else 'FAIL ') + name + ': ' + reason, flush=True)
        return ok

    def run(work, label, argv):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, env=env, text=True, capture_output=True, timeout=90)
        except (OSError, subprocess.TimeoutExpired) as error:
            p = subprocess.CompletedProcess(argv, 125, '', str(error))
        (work / (label + '.out')).write_text(p.stdout)
        (work / (label + '.err')).write_text(p.stderr)
        commands.append(dict(label=label, argv=argv, cwd=str(work), exit=p.returncode))
        return p

    def clean(p):
        # The compiler announces the AS basename when an object is also linked.
        return p.returncode == 0 and p.stdout in ('', '\nclient.as:\n') and not p.stderr

    expected = f'PACKED EMBEDDINGS PASS={value_count} FAIL=0 SKIP=0\n'
    failure = 'Packed forced verification failure\nUnhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n'
    text = fixture.read_text()
    provider, client = text.split('-- CLIENT\n')
    hosted = []
    for q in (0, 3):
        for separated in (True, False):
            for layout in ('same-file', 'separate-AO'):
                label = f'Q{q}/' + ('control' if separated else 'nested') + '/' + layout
                work = out / label
                work.mkdir(parents=True, exist_ok=True)
                flags = [root / 'bin/aldor', '-Q' + str(q), '-laxllib']
                if args.wide or args.floats:
                    flags.append('-laldorstd')
                if args.defaults:
                    flags.append('-DDEFAULT_CALLBACKS')
                if separated:
                    flags.append('-DSEPARATED_CONTROL')
                objects = []
                if layout == 'same-file':
                    (work / 'client.as').write_text(text)
                else:
                    (work / 'provider.as').write_text(provider)
                    (work / 'client.as').write_text('#include "axllib"\n#library Provider "provider.ao"\nimport from Provider;\nmacro SI==SingleInteger;\nimport from SI,Boolean,String,TextWriter;\n' + client)
                    if not check(label + '/provider', clean(run(work, 'provider', [*flags, '-Fao', '-Fo', 'provider.as']))):
                        continue
                    objects.append('provider.o')
                p = run(work, 'compile', [*flags, '-Fao', '-Fc', '-Ffm', '-Fx=client', 'client.as', *objects])
                if not check(label + '/C99', clean(p), reason=p.stdout + p.stderr):
                    continue
                for mode in ('native', 'interpreter'):
                    target = work
                    argv = [work / 'client']
                    if mode == 'interpreter':
                        target = work / 'interpreter'
                        target.mkdir()
                        for name in ('client.ao', *(['provider.ao'] if objects else [])):
                            shutil.copyfile(work / name, target / name)
                        argv = [*flags, '-Ginterp', 'client.ao']
                    p = run(target, mode, argv)
                    check(label + '/' + mode, p.returncode == 0 and p.stdout == expected and p.stderr == '', value_count,
                          reason=p.stdout + p.stderr)
                if not separated and layout == 'same-file':
                    hosted.append((q, work / 'client.ao'))
                    fw = work / 'false'
                    fw.mkdir()
                    (fw / 'client.as').write_text(text)
                    p = run(fw, 'false-compile', [*flags, '-DFORCE_FALSE', '-Fao', '-Fx=client', 'client.as'])
                    if check(label + '/false-build', clean(p), reason=p.stdout + p.stderr):
                        for mode, argv in [('native', [fw / 'client']),
                                           ('interpreter', [*flags, '-Ginterp', 'client.ao'])]:
                            target = fw
                            if mode == 'interpreter':
                                target = fw / 'interpreter'
                                target.mkdir()
                                shutil.copyfile(fw / 'client.ao', target / 'client.ao')
                            p = run(target, 'false-' + mode, argv)
                            check(label + '/false-' + mode, p.returncode == 0 and p.stdout == failure and p.stderr == '',
                                  reason=p.stdout + p.stderr)
    if os.environ.get('ALDOR_TEST_SHARED_HOST', '1') == '1' and hosted and not args.floats:
        spec = importlib.util.spec_from_file_location('packed_hosted_link', source / 'hosted-link.py')
        hl = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hl)
        linker = hl.HostedLinker(root, source, cache=str(out / 'hosted-cache'))
        for q, ao in hosted:
            for host, binary, required in [('SBCL', 'sbcl', 'LISP'), ('Guile', 'guile', 'SCHEME')]:
                for mode in ('source', 'compiled'):
                    name = f'Q{q}/hosted/{host}/{mode}'
                    if not shutil.which(binary):
                        check(name, False, reason='runtime not on PATH',
                              skip=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_' + required) != '1')
                        continue
                    try:
                        work = out / name
                        work.mkdir(parents=True)
                        archives = [root / 'lib/libaxllib.al', root / 'lib/libaldorstd.al'] if args.wide else None
                        prepared = linker.prepare(linker.resolve(ao, archives=archives), host, work, execution=mode)
                        driver = linker.driver(prepared, work, check_void=True)
                        # Loading the wide library graph from source exhausted
                        # the 4 GiB SBCL heap during GC on Linux AArch64.
                        heap = 8192 if args.wide and mode == 'source' else 4096
                        output = linker.execute(prepared, driver, sbcl_heap_mb=heap)
                        check(name, output == (expected + 'HOSTED INIT PASS\n').encode(), value_count,
                              reason=output.decode(errors='replace'))
                    except Exception as error:
                        check(name, False, reason=str(error))
        commands.extend(linker.commands)
    elif hosted:
        deferred.append(dict(check='hosted-execution', reason=(
            'fixed-float library coverage is native/interpreter; Word/wide cases cover both generated hosts'
            if args.floats else 'shared hosted execution disabled for this world')))
    check('frozen-inputs', all(sha(p) == pins[str(p)] for p in paths))
    totals = {k: sum(r[k] for r in records.values()) for k in ('passed', 'failed', 'skipped')}
    result = dict(results=records, totals=totals, commands=commands, input_sha256=pins,
                  deferred=deferred, artifact_dir=str(out),
                  scope=('Full128 packed raw results with explicit Generic Type storage' if args.wide else
                         'Existing fixed-float packed ABI; no new floating arithmetic or environment contract' if args.floats else
                         'Ordered packed conversion callbacks; ordinary Type/SingleInteger raw values'))
    encoded = json.dumps(result, indent=2) + '\n'
    (out / 'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Packed map embeddings: ' + ' '.join(f'{k.upper()}={v}' for k, v in totals.items()))
    print('Artifacts: ' + str(out))
    return int(totals['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
