#!/usr/bin/env python3
# foam-box-capability.py: M4 supported native managed-Box capability and
# real runtime GC checks.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""M4 supported native managed-Box capability and real runtime GC checks.

The M1 rejection runner is retained as foam-managed-box-gate.py for historical
roots. Current acceptance requires supported operations, never deferred SKIPs.
"""
from native_test_toolchain import NM_DEFINED, box_representation
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    tests = src / 'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='box-capability-', dir=scratch))
    results, commands = {}, []
    cc = shlex.split(os.getenv('HOST_CC', 'cc'))
    cxx = shlex.split(os.getenv('HOST_CXX', 'c++'))

    def run(key, argv, **kwargs):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=out, capture_output=True, text=True, timeout=180, **kwargs)
            rc, stdout, stderr = p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            rc, stdout, stderr = 125, '', str(e)
        (out / (key + '.out')).write_text(stdout)
        (out / (key + '.err')).write_text(stderr)
        commands.append(dict(argv=argv, exit=rc))
        return rc, stdout

    def check(key, rc, stdout='', pattern=None):
        match = re.search(pattern, stdout) if pattern else None
        ok = rc == 0 and (not pattern or bool(match))
        results[key] = dict(passed=int(match[1]) if ok and match else int(ok),
                            failed=int(not ok), skipped=0, exit=rc)
        return ok

    elf = '00001234 T fiBoxBits32_LoBox'
    mach = '00001234 T _fiBoxBits32_NanBoxU48'
    check('symbols/ELF', int(box_representation(elf) != 'LoBox'))
    check('symbols/Mach-O', int(box_representation(mach) != 'NanBox'))
    for label, sample in [('absent', ''), ('signed48', '00001234 T fiBoxBits32_NanBox'),
                          ('mixed48', mach + '\n00001234 T fiBoxBits32_NanBox'), ('undefined', '  U fiBoxBits32_LoBox'),
                          ('ambiguous', elf + '\n' + mach)]:
        try:
            box_representation(sample)
        except ValueError:
            check('symbols/reject-' + label, 0)
        else:
            check('symbols/reject-' + label, 1)

    rc, symbols = run('symbols', [*NM_DEFINED, root / 'lib/libfoam.a'])
    if rc:
        raise RuntimeError('nm failed for libfoam.a')
    rep = 1 if box_representation(symbols) == 'LoBox' else 2
    chosen, other = ('_LoBox', '_NanBoxU48') if rep == 1 else ('_NanBoxU48', '_LoBox')
    results['runtime-representation'] = dict(
        passed=int(rc == 0 and chosen in symbols and other not in symbols),
        failed=int(rc != 0 or chosen not in symbols or other in symbols), skipped=0)
    flags = ['-DFOAM_BOX_REP=' + str(rep), '-I' + str(root / 'include')]
    for fixture, pattern in [('foam-box-managed-capability', r'MANAGED BOX CAPABILITY PASS (\d+)'),
                             ('foam-historical-scanner', r'ORDINARY SCANNER PASS (\d+)'),
                             ('foam-box-pointers', r'BOX POINTERS PASS (\d+)')]:
        rc, _ = run(fixture + '-compile', cc + ['-std=c99', '-pedantic-errors', '-O2',
                    *flags, '-c', tests / (fixture + '.c'), '-o', fixture + '.o'])
        if not check(fixture + '-C99', rc):
            continue
        rc, _ = run(fixture + '-link', cxx + [fixture + '.o', root / 'lib/libfoam.a', '-lm', '-o', fixture])
        if check(fixture + '-link', rc):
            rc, stdout = run(fixture + '-execute', [out / fixture])
            check(fixture + '-values', rc, stdout, pattern)
            if fixture == 'foam-box-managed-capability':
                for case in ('wrong-type', 'misaligned-record', 'bad-cell', 'outside-array'):
                    rc, stdout = run('reject-' + case, [out / fixture, case])
                    results['reject-' + case] = dict(passed=int(rc == 2),
                                                     failed=int(rc != 2), skipped=0, exit=rc)

    # Match build-fns.sh when compiling the Cygwin OS layer directly.
    vm_flags = ['-D_POSIX_C_SOURCE=200809L'] if sys.platform == 'cygwin' else []
    for name, options in [('vm-default', []), ('vm-small', ['-DOS_ARENA_TEST_BYTES=16777216'])]:
        rc, _ = run(name + '-compile', cxx + ['-std=c++20', '-DFOAM_RTS', '-O2',
                    *flags, *vm_flags, *options, '-I' + str(src / 'aldor/src'),
                    tests / 'os-vm-arena.cpp', root / 'lib/libfoam.a', '-lm', '-o', name])
        if check(name + '-compile', rc):
            rc, stdout = run(name, [out / name])
            if not rc and stdout.strip() == 'VM ARENA SKIP legacy platform':
                results[name] = dict(passed=0, failed=0, skipped=1, exit=rc)
            else:
                check(name, rc, stdout, r'VM ARENA PASS (\d+)')

    # Actual public mark/sweep with a test-only explicit OS root map. This
    # proves survival and reclamation without accidental raw stack aliases.
    rc, _ = run('root-lifetimes-compile', cxx + ['-std=c++20', '-DFOAM_RTS',
                '-O', '-DNDEBUG', *flags, '-I' + str(src / 'aldor/src'),
                tests / 'foam-box-root-lifetimes.cpp', root / 'lib/libfoam.a',
                '-lm', '-o', 'root-lifetimes'])
    if check('root-lifetimes-compile', rc):
        rc, stdout = run('root-lifetimes-execute', [out / 'root-lifetimes'])
        check('root-lifetimes-values', rc, stdout, r'BOX ROOT LIFETIMES PASS (\d+)')

    # Initial backing capacity is an application-runtime contract. The compiler
    # exclusion and allocation-failure cases use the same authoritative Store.
    for mode, extra in (("runtime", ["-DFOAM_RTS"]), ("compiler", []),
                        ("failure", ["-DFOAM_RTS", "-DCAPACITY_FAIL"])):
        key = "initial-heap-" + mode
        rc, _ = run(key + "-compile", cxx + ["-std=c++20", "-O2", *extra,
                    *flags, "-I" + str(src / "aldor/src"),
                    tests / "runtime-initial-heap.cpp", root / "lib/libfoam.a",
                    "-lm", "-o", key])
        if check(key + "-compile", rc):
            rc, stdout = run(key + "-execute", [out / key])
            check(key + "-values", rc, stdout, r"INITIAL HEAP PASS (\d+)")

    # Keep the validated-candidate counter out of production calls. This second
    # control links a diagnostic Store only; its mark algorithm is identical.
    rc, _ = run('diagnostic-store', cxx + ['-std=c++20', '-DFOAM_RTS', '-O', '-DNDEBUG',
                '-DFOAM_BOX_GC_DIAGNOSTICS', *flags, '-I' + str(src / 'aldor/src'),
                '-c', src / 'aldor/src/store.cpp', '-o', 'diagnostic-store.o'])
    if check('diagnostic-store', rc):
        rc, _ = run('diagnostic-GC-C99', cc + ['-std=c99', '-pedantic-errors', '-O2',
                    *flags, '-c', tests / 'foam-box-gc.c', '-o', 'gc.o'])
        if check('diagnostic-GC-C99', rc):
            rc, _ = run('diagnostic-GC-link', cxx + ['gc.o', 'diagnostic-store.o',
                        root / 'lib/libfoam.a', '-lm', '-o', 'gc'])
            if check('diagnostic-GC-link', rc):
                rc, stdout = run('diagnostic-GC-execute', [out / 'gc'])
                results['diagnostic-GC-liveness'] = dict(passed=int(rc == 0 and 'foam-box-gc PASS' in stdout),
                                                        failed=int(rc != 0 or 'foam-box-gc PASS' not in stdout),
                                                        skipped=0, exit=rc)
    # Persistent-root, callback and generated-cache controls are portable.
    # The child reports the platform-specific VM geometry checks separately;
    # preserve its real PASS/FAIL/SKIP counts instead of hiding optional skips.
    child = out / 'persistent-roots.json'
    env = dict(os.environ, ALDOR_PRIMITIVE_RESULT_FILE=str(child))
    rc, stdout = run('persistent-roots', [sys.executable, tests / 'foam-darwin-roots.py', root, src], env=env)
    check('persistent-root-runner', rc)
    if child.exists():
        for key, value in json.loads(child.read_text())['results'].items():
            results['persistent-roots/' + key] = value
    else:
        results['persistent-root-receipt'] = dict(passed=0, failed=1, skipped=0)

    env = dict(os.environ, ALDOR_PRIMITIVE_RESULT_FILE=str(out / 'allocation-failure.json'))
    rc, stdout = run('allocation-failure', [sys.executable, tests / 'foam-allocation-failure.py', root, src], env=env)
    check('required-allocation', rc, stdout, r'ALLOCATION FAILURE PASS (\d+) FAIL 0 SKIP 0')

    data = dict(results=results, commands=commands, artifact_dir=str(out),
                source_hashes={f: hashlib.sha256((src / f).read_bytes()).hexdigest()
                               for f in ('aldor/src/store.cpp', 'aldor/src/sto_btree.c0',
                                         'aldor/src/os_vm_posix.c0', 'aldor/src/os_vm_arena.c0',
                                         'modernization/tests/os-vm-arena.cpp',
                                         'modernization/tests/foam-box-pointers.c',
                                         'modernization/tests/foam-box-managed-capability.c',
                                         'modernization/tests/foam-box-root-lifetimes.cpp',
                                         'modernization/tests/runtime-initial-heap.cpp',
                                         'modernization/tests/foam-darwin-roots.py',
                                         'modernization/tests/foam-darwin-roots.cpp',
                                         'modernization/tests/foam-darwin-root-intervals.cpp',
                                         'modernization/tests/foam-stack-map.cpp',
                                         'modernization/tests/pgc1-storage.as',
                                         'modernization/tests/pgc1-storage.c',
                                         'modernization/tests/pgc1-foreign-callbacks.as',
                                         'modernization/tests/pgc1-foreign-callbacks.c',
                                         'modernization/tests/pgc1-private-globals.fm',
                                         'modernization/tests/pgc1-private-globals.cpp',
                                         'doc/whats-new-1.6.md',
                                         'modernization/tests/foam-allocation-failure.py',
                                         'modernization/tests/foam-allocation-failure.cpp')})
    encoded = json.dumps(data, indent=2) + '\n'
    (out / 'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {k: sum(v[k] for v in results.values()) for k in ('passed', 'failed', 'skipped')}
    print('Native managed Box capability:', totals)
    print('Artifacts:', out)
    return int(bool(totals['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
