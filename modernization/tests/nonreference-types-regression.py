#!/usr/bin/env python3
# nonreference-types-regression.py: Build 36.3 non-reference scalar
# transport, operation and typed ABI acceptance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build 36.3 non-reference scalar transport, operation and typed ABI acceptance.

Run with ALDORROOT [distro-source-root]. Diagnostics and generated fixtures are
retained. A failed prerequisite fails its path; it is never an optional SKIP.
The companion vectors cover bit operations, optimizer passes, memory and typed floating ABI.
"""
import argparse
import base64
import hashlib
import collections
import ctypes
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile


def fixture(tag, octets, expected):
    literal = f'({tag} {" ".join(map(str, octets))})'
    # Keep a low-byte observation independent of BitsOp, alongside full-width
    # equality and distinct high-limb observations. C additionally checks both limbs.
    condition = f'(BCall SIntEQ (Cast SInt (Cast Byte (Glo 1))) (SInt {expected}))'
    if tag.startswith('Bits'):
        condition = f'(BCall BoolAnd {condition} (Cast Bool (BitsOp Bits1 4 (Glo 1) {literal})))'
        if tag == 'Bits128' and any(octets[8:]):
            low_only = '(Bits128 ' + ' '.join(map(str, octets[:8] + [0]*8)) + ')'
            condition = f'(BCall BoolAnd {condition} (BCall BoolNot (Cast Bool (BitsOp Bits1 4 (Glo 1) {low_only}))))'
    return f'''(Unit
 (DFmt
  (DDecl Globals
   (GDecl Clos "transport" -1 4 0 Init)
   (GDecl {tag} "observed" -1 4 0 Foam))
  (DDecl Consts (Decl Prog "transport" -1 4) (Decl Prog "echo" -1 4))
  (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
 (DDef
  (Def (Const 0)
   (Prog 0 1 NOp 0 8192 0 0 0
    (DDecl Params) (DDecl Locals (Decl {tag} "x" -1 4))
    (DFluid) (DEnv 4)
    (Seq
     (Set (Loc 0) (OCall {tag} (Const 1) (Env 0) {literal}))
     (Set (Glo 1) (Loc 0))
     (If {condition} 0)
     (BCall Halt (SInt 99))
     (Label 0) (Return (Values)))))
  (Def (Const 1)
   (Prog 0 0 {tag} 4 0 0 0 0
    (DDecl Params (Decl {tag} "arg" -1 4))
    (DDecl Locals (Decl {tag} "copy" -1 4))
    (DFluid) (DEnv 4)
    (Seq (Set (Loc 0) (Par 0)) (Return (Loc 0)))))
  (Def (Glo 0) (Clos (Env 0) (Const 0)))
  (Def (Glo 1) ({tag} {" ".join('0' for _ in octets)}))))
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_root', type=Path)
    parser.add_argument('source_root', type=Path, nargs='?',
                        default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    (root / 'testout').mkdir(parents=True, exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='nonreference-types-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root))
    aldor = root / 'bin/aldor'
    rows = collections.defaultdict(lambda: dict(passed=0, failed=0, skipped=0))
    commands = []

    def run(label, argv, cwd):
        try:
            proc = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                                  capture_output=True, text=True, timeout=30)
            (cwd / (label + '.out')).write_text(proc.stdout)
            (cwd / (label + '.err')).write_text(proc.stderr)
            # Historical compiler faults can return zero; a diagnostic still
            # makes acceptance fail. Never use file existence as success alone.
            ok = proc.returncode == 0 and not re.search(
                r'\((?:Fatal Error|Error|Bug)\)|Compiler bug|Program fault|assertion failed',
                proc.stdout + proc.stderr, re.I)
            commands.append(dict(label=label, argv=list(map(str, argv)),
                                 cwd=str(cwd), returncode=proc.returncode, passed=ok))
            return ok
        except (OSError, subprocess.TimeoutExpired) as exc:
            (cwd / (label + '.err')).write_text(str(exc) + '\n')
            commands.append(dict(label=label, argv=list(map(str, argv)),
                                 cwd=str(cwd), error=str(exc), passed=False))
            return False

    def record(path, ok):
        rows[path]['skipped' if ok is None else 'passed' if ok else 'failed'] += 1

    compatibility = out / 'legacy-archive'
    compatibility.mkdir()
    saved = json.loads((src / 'modernization/tests/nonreference-legacy-archive.json').read_text())
    legacy = base64.b64decode(saved['archive_base64'])
    record('serialization/fixture-integrity', hashlib.sha256(legacy).hexdigest() == saved['sha256'])
    (compatibility / 'transport.ao').write_bytes(legacy)
    ok = run('legacy-read', [aldor, '-Ffm=decoded.fm', 'transport.ao'], compatibility)
    record('serialization/reject-legacy-decode', not ok)
    record('serialization/reject-legacy-interpreter', not run('legacy-interpreter',
           [aldor, '-Ginterp', 'transport.ao'], compatibility))
    (compatibility / 'transport.fm').write_text(saved['decoded_foam'])
    ok = run('new-write', [aldor, '-Fao', 'transport.fm'], compatibility)
    encoded = (compatibility / 'transport.ao').read_bytes() if ok else b''
    record('serialization/new-discriminator', ok and encoded[:10] == b'ALDOAO\x02\x00\x12\x01'
           and legacy[8:10] == bytes((16, 1)))
    if encoded:
        future = bytearray(encoded); future[10] = 30
        (compatibility / 'future.ao').write_bytes(future)
        record('serialization/reject-unknown-version', not run('unknown-version',
               [aldor, '-Ffm=future.fm', 'future.ao'], compatibility))
    else:
        record('serialization/reject-unknown-version', False)

    abi = out / 'word-abi'
    abi.mkdir()
    cc = shlex.split(os.environ.get('HOST_CC', 'cc'))
    record('Word/host-ABI', run('host-ABI', cc + ['-std=c99', '-pedantic-errors',
           '-I' + str(root / 'include'),
           src / 'modernization/tests/nonreference-word-abi.c', '-o', abi / 'probe'], abi)
           and run('host-ABI-execution', [abi / 'probe'], abi))

    # Byte is an executed legacy control, not an inferred baseline success.
    for width in (None, 1, 2, 4, 8, 16, 32, 64, 128, 'Word'):
        tag = 'Byte' if width is None else 'Word' if width == 'Word' else f'Bits{width}'
        bits = ctypes.sizeof(ctypes.c_void_p) * 8 if width == 'Word' else width or 8
        mask = (1 << bits) - 1
        patterns = [('zero', 0), ('one', 1), ('ones', mask),
                    ('high', 1 << (bits - 1)), ('alternating', mask & int('aa' * 16, 16))]
        if bits in (1, 2, 4):
            patterns.append(('normalize-upper', 255))
        if bits == 128:
            patterns.append(('limb-order', 0xfedcba98765432100123456789abcdef))
        for name, value in patterns:
            work = out / (tag + '-' + name)
            work.mkdir()
            octets = list(value.to_bytes(max(1, bits // 8), 'little'))
            if tag == 'Word':
                # Historical textual Word payloads are signed machine integers.
                octets = [value if value < (1 << (bits - 1)) else value - (1 << bits)]
            fm = work / 'transport.fm'
            expected = value & mask
            fm.write_text(fixture(tag, octets, expected & 255))
            ok = run('generate', [aldor, '-q0', '-Fc', '-Fao', fm.name], work)
            if ok:
                cc = shlex.split(os.environ.get('HOST_CC', 'cc'))
                ok = run('strict-c99', cc + ['-std=c99', '-pedantic-errors',
                         '-I' + str(root / 'include'), '-c', 'transport.c',
                         '-o', 'transport.o'], work)
            record(tag + '/C99-object', ok)
            if ok:
                generated = (work / 'transport.c').read_text()
                observed = re.search(r'extern \w+ (G_\w+_observed);', generated)
                if not observed:
                    (work / 'driver.err').write_text('No exported observed scalar in generated C\n')
                    ok = False
                else:
                    symbol = observed.group(1)
                    check = (f'{symbol}.lo == UINT64_C({value & ((1 << 64) - 1)}) && '
                             f'{symbol}.hi == UINT64_C({value >> 64})' if bits == 128 else
                             f'{symbol} == UINT64_C({expected})')
                    # Include the generated translation unit so its static init
                    # entry can be called without guessing an exported hash.
                    (work / 'driver.c').write_text(
                        '#include "transport.c"\nint main(void) {\n'
                        ' INIT__0_transport();\n CF0_transport((FiEnv)0);\n'
                        f' return ({check}) ? 0 : 1;\n}}\n')
                    ok = run('driver-c99', cc + ['-std=c99', '-pedantic-errors',
                             '-I' + str(root / 'include'), '-c', 'driver.c',
                             '-o', 'driver.o'], work)
                    if ok:
                        cxx = shlex.split(os.environ.get('HOST_CXX', 'c++'))
                        ok = run('driver-link', cxx + ['driver.o',
                                 str(root / 'lib/libaxllib.a'),
                                 str(root / 'lib/libfoam.a'), str(root / 'lib/libfoamlib.a'),
                                 '-lm', '-o', 'driver'], work)
                    if ok:
                        ok = run('driver-run', [work / 'driver'], work)
            record(tag + '/C99-execution', ok)
            # This path re-enters the binary reader rather than merely emitting
            # text twice. A failed writer is a failed round trip, not a SKIP.
            ok = (work / 'transport.ao').is_file() and run('binary-read',
                 [aldor, '-q0', '-Ffm=roundtrip.fm', 'transport.ao'], work)
            if ok:
                original = fm.read_text()
                fm.write_text((work / 'roundtrip.fm').read_text())
                ok = run('roundtrip-interpreter',
                         [aldor, '-q0', '-Ginterp', 'transport.fm'], work)
                fm.write_text(original)
            record(tag + '/binary-roundtrip', bool(ok))
            record(tag + '/interpreter', run('interpreter',
                   [aldor, '-q0', '-Ginterp', fm.name], work))

    # Exercise the legacy nominal types too. The original failures remain
    # required checks. One-byte literals retain their historical arity so the
    # test reaches lowering instead of failing on a proposed literal grammar.
    for width in (8, 16, 32, 64, 128):
        tag = f'Int{width}'
        work = out / tag
        work.mkdir()
        (work / 'transport.fm').write_text(fixture(tag, [1], 1))
        record(tag + '/C-generation', run('generate',
               [aldor, '-q0', '-Fc', 'transport.fm'], work))
        record(tag + '/interpreter', run('interpreter',
               [aldor, '-q0', '-Ginterp', 'transport.fm'], work))

    # Separate file keeps the scalar-operation/ABI matrix reviewable.
    import importlib.util
    vector_path = src / 'modernization/tests/nonreference-scalar-vectors.py'
    spec = importlib.util.spec_from_file_location('nonreference_vectors', vector_path)
    vectors = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vectors)
    vectors.run_vectors(src, root, out, run, record)

    totals = {key: sum(row[field] for row in rows.values())
              for key, field in [('PASS', 'passed'), ('FAIL', 'failed'), ('SKIP', 'skipped')]}
    report = dict(results=dict(rows), totals=totals, commands=commands,
                  artifact_dir=str(out), scope='Build 36.3 scalar acceptance; legacy backend limitations are recorded in the implementation note')
    encoded = json.dumps(report, indent=2) + '\n'
    (out / 'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    for path, counts in rows.items():
        print(f'{path}: PASS={counts["passed"]} FAIL={counts["failed"]} SKIP={counts["skipped"]}')
    print('Nonreference transport totals: ' + ' '.join(f'{k}={v}' for k, v in totals.items()))
    print('Diagnostics: ' + str(out))
    return 1 if totals['FAIL'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
