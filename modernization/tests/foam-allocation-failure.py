#!/usr/bin/env python3
# foam-allocation-failure.py: Required allocation failures, real
# constructors, and fallible provider controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Required allocation failures, real constructors, and fallible provider controls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from native_test_toolchain import cxx_command


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    tests = src / 'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='allocation-failure-', dir=scratch))
    commands, results = [], {}
    cxx = cxx_command()
    profile = (root / '.aldor-build-profile').read_text()
    rep = re.search(r'^boxing=([12])$', profile, re.M)[1]
    flags = ['-std=c++20', '-DFOAM_RTS', '-DFOAM_BOX_REP=' + rep,
             '-O2', '-I' + str(src / 'aldor/src'), '-I' + str(root / 'include')]

    def run(name, argv):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=out, capture_output=True, text=True, timeout=60)
            rc, stdout, stderr = p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            rc, stdout, stderr = 125, '', str(e)
        (out / (name + '.out')).write_text(stdout)
        (out / (name + '.err')).write_text(stderr)
        commands.append(dict(name=name, argv=argv, exit=rc, stdout=stdout, stderr=stderr))
        return rc, stdout, stderr

    def check(name, ok, count=1):
        results[name] = dict(passed=count if ok else 0, failed=int(not ok), skipped=0)
        if not ok:
            print('FAIL allocation contract:', name)

    # Compile the actual existing capacity probe, not a parallel implementation.
    text = (src / 'aldor/src/store1_t.c').read_text()
    start = text.index('static StoErrorFun h0;')
    end = text.index('/*****************************************************************************', start)
    probe = out / 'capacity-probe.inc'
    probe.write_text(text[start:end])
    rc, _, err = run('debug-object', cxx + flags + ['-DSTO_DEBUG_ALLOCATOR', '-c',
        src / 'aldor/src/sto_debug.cpp', '-o', out / 'debug.o'])
    check('debug-object', rc == 0 and not err)
    if rc == 0:
        for manager, name in [(1, 'btree'), (2, 'once'), (3, 'malloc')]:
            binary = out / name
            argv = cxx + flags + ['-DSTO_USE=' + str(manager),
                '-DALDOR_ALLOCATION_PROBE_FILE="' + str(probe) + '"',
                tests / 'foam-allocation-failure.cpp', out / 'debug.o',
                root / 'lib/libfoam.a', '-lm', '-o', binary]
            rc, _, err = run(name + '-compile', argv)
            check(name + '-compile', rc == 0 and not err)
            if rc != 0:
                continue
            for mode in ('success', 'zero', 'backoff', 'capacity-probe',
                         'custom-recover', 'custom-replacement', 'custom-exit',
                         'initialization', 'fixed', 'mixed', 'resize', 'closure',
                         'debug-alloc', 'debug-resize', 'custom-null'):
                rc, stdout, stderr = run(name + '-' + mode, [binary, mode])
                if mode == 'custom-exit':
                    check(name + '-' + mode, rc == 17 and not stdout and not stderr)
                elif mode in ('success', 'zero', 'backoff', 'capacity-probe',
                              'custom-recover', 'custom-replacement'):
                    match = re.fullmatch(r'[A-Z ]+ PASS (\d+)\n', stdout)
                    check(name + '-' + mode, rc == 0 and not stderr and bool(match),
                          int(match[1]) if match else 1)
                else:
                    msg = "can't build internal structure" if manager == 1 and mode == 'initialization' else 'out of memory'
                    expected = 'Storage allocation error (' + msg + ').\n'
                    if mode == 'custom-null':
                        expected = 'CUSTOM NULL HANDLER\n' + expected
                    check(name + '-' + mode, rc == 1 and not stdout and stderr == expected, 3)

    # A private source copy rejects *every* subsequent managed request. This
    # catches recursive allocation in the actual installed compiler handler,
    # rather than relying on how much free space remains in a particular pool.
    btree = (src / 'aldor/src/sto_btree.c0').read_text()
    marker = 'allocate(unsigned code, ULong nbytes)\n{'
    assert btree.count(marker) == 1
    injected = out / 'injected-btree.c0'
    injected.write_text(btree.replace(marker, marker +
        '\n        if (rejectManaged) return (*stoError)(StoErr_OutOfMemory);', 1))
    store = out / 'injected-store.cpp'
    store.write_text((src / 'aldor/src/store.cpp').read_text().replace(
        '#  include "sto_btree.c0"', '#  include "' + str(injected) + '"'))
    binary = out / 'compiler-handler'
    rc, _, err = run('compiler-handler-compile', cxx + flags + [
        '-DSTO_USE=1', '-DALDOR_ALLOCATION_COMPILER',
        '-DALDOR_ALLOCATION_STORE_FILE="' + str(store) + '"',
        tests / 'foam-allocation-failure.cpp', out / 'debug.o',
        root / 'lib/libascomp.a', root / 'lib/libfoam.a', '-lm', '-lz', '-o', binary])
    check('compiler-handler-compile', rc == 0 and not err)
    if rc == 0:
        for mode, msg in [('compiler', 'out of memory'),
                          ('compiler-initialization', "can't build internal structure")]:
            rc, stdout, stderr = run(mode, [binary, mode])
            check(mode + '-nonallocating', rc == 1 and not stdout and
                  stderr == 'Storage allocation error (' + msg + ').\n', 3)

    totals = {k: sum(r[k] for r in results.values()) for k in ('passed', 'failed', 'skipped')}
    data = dict(results=results, commands=commands, artifact_dir=str(out),
                source_hashes={str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in [src / 'aldor/src/sto_btree.c0', src / 'aldor/src/sto_layer.c0',
                                         tests / 'foam-allocation-failure.cpp', Path(__file__)]})
    encoded = json.dumps(data, indent=2) + '\n'
    (out / 'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('ALLOCATION FAILURE PASS', totals['passed'], 'FAIL', totals['failed'], 'SKIP', totals['skipped'])
    if totals['failed']:
        print('Diagnostics:', out)
    return int(bool(totals['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
