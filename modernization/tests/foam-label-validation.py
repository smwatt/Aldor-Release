#!/usr/bin/env python3
# foam-label-validation.py: Exercise FOAM Prog label bounds before
# interpretation and Q3 processing.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise FOAM Prog label bounds before interpretation and Q3 processing."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time
import zlib
from types import SimpleNamespace
from native_box_support import deferred_native_execution, REASON as BOX_DEFERRED

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('build_root', type=Path)
ap.add_argument('source_root', type=Path)
a = ap.parse_args()
root, src = a.build_root.resolve(), a.source_root.resolve()
tests = src / 'modernization/tests'
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
out = Path(tempfile.mkdtemp(prefix='foam-label-validation-', dir=scratch))
env = dict(os.environ, ALDORROOT=str(root))
results = {}
failures = []
start = time.monotonic()

def run(argv, cwd):
    try:
        p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                           text=True, capture_output=True, timeout=120)
        return p.returncode, p.stdout, p.stderr
    except (OSError, subprocess.TimeoutExpired) as e:
        return 125, '', repr(e)

def record(name, passed, detail=''):
    results[name] = dict(passed=int(passed), failed=int(not passed), skipped=0,
                         reason=detail[-700:] if not passed else '')
    if not passed:
        failures.append((name, detail[-700:]))

aldor = root / 'bin/aldor'
cases = [
    ('valid-five', 'foam-label-valid-five.fm'),
    ('valid-holes', 'foam-label-valid-holes.fm'),
    ('array-control', 'foam-arr-bits128.fm'),
    ('ordinary-array-control', 'foam-label-valid-array.fm'),
]
for q in (0, 3):
    for name, fixture in cases:
        work = out / f'{name}-Q{q}'; work.mkdir()
        shutil.copyfile(tests / fixture, work / 'smoke.fm')
        rc, so, se = run([aldor, f'-Q{q}', '-Fao', 'smoke.fm'], work)
        record(f'{name}-Q{q}-AO-write', rc == 0, so + se)
        if rc:
            continue
        # AO29 input goes through the same validation path before it is decoded.
        rc, so, se = run([aldor, '-Ffm=decoded.fm', 'smoke.ao'], work)
        record(f'{name}-Q{q}-AO29-read', rc == 0, so + se)
        if q == 0:
            execution = work / 'interpreter'; execution.mkdir()
            shutil.copyfile(work / 'smoke.ao', execution / 'smoke.ao')
            rc, so, se = run([aldor, '-Ginterp', '-lfoamlib', '-laxllib', 'smoke.ao'], execution)
            key = f'{name}-Q0-interpreter'
            if name == 'array-control' and deferred_native_execution('Q0/interpreter',
                    SimpleNamespace(returncode=rc, stdout=so, stderr=se)):
                results[key] = dict(passed=0, failed=0, skipped=1, reason=BOX_DEFERRED)
            else:
                record(key, rc == 0 and 'Program fault' not in so + se, so + se)

invalids = [
    ('invalid-definition', 'foam-label-invalid-definition.fm',
     'invalid FOAM label 2: declared label range is [0, 2)'),
    ('invalid-reference', 'foam-label-invalid-reference.fm',
     'invalid FOAM label 2: declared label range is [0, 2)'),
]
for name, fixture, diagnostic in invalids:
    for q, mode in ((0, 'interpreter-input'), (3, 'Q3-AO-generation')):
        work = out / f'{name}-Q{q}'; work.mkdir()
        shutil.copyfile(tests / fixture, work / 'smoke.fm')
        argv = ([aldor, f'-Q{q}', '-Ginterp', '-lfoamlib', '-laxllib', 'smoke.fm']
                if q == 0 else [aldor, '-Q3', '-Fao', 'smoke.fm'])
        rc, so, se = run(argv, work)
        output = so + se
        passed = rc == 1 and diagnostic in output and 'Segmentation fault' not in output
        record(f'{name}-{mode}', passed, output)

# Corrupt only the encoded Prog label count in a valid AO29 FOAM section.
# Rebuild section offsets, compression lengths and CRC so the production AO
# reader reaches FOAM validation rather than rejecting the envelope.
work = out / 'invalid-AO29'; work.mkdir()
shutil.copyfile(tests / 'foam-label-valid-five.fm', work / 'smoke.fm')
rc, so, se = run([aldor, '-Fao', 'smoke.fm'], work)
if rc == 0:
    data = bytearray((work / 'smoke.ao').read_bytes())
    header = bytearray(data[8:536])
    section_count = struct.unpack_from('<H', header, 6)[0]
    sections = []
    patched = False
    for i in range(section_count):
        desc = 8 + 16 + i * 32
        codec = data[desc + 1]
        offset, stored, raw_len = struct.unpack_from('<QQQ', data, desc + 4)
        payload = bytes(data[8 + offset:8 + offset + stored])
        raw = zlib.decompress(payload) if codec else payload
        if not patched and codec and b'\x05\x00\x00\x00\x0f\x00\x00' in raw:
            raw = raw.replace(b'\x05\x00\x00\x00\x0f\x00\x00',
                              b'\x02\x00\x00\x00\x0f\x00\x00', 1)
            patched = True
        payload = zlib.compress(raw) if codec else raw
        struct.pack_into('<QQQ', header, 16 + i * 32 + 4,
                         528 + sum(len(s[1]) for s in sections), len(payload), len(raw))
        struct.pack_into('<I', header, 16 + i * 32 + 28, zlib.crc32(raw))
        sections.append((codec, payload))
    if patched:
        bad = bytes(data[:8]) + bytes(header) + b''.join(payload for _, payload in sections)
        (work / 'bad.ao').write_bytes(bad)
        rc, so, se = run([aldor, '-Ffm=bad.fm', 'bad.ao'], work)
        output = so + se
        record('invalid-AO29-label-count', rc == 1 and
               'invalid FOAM label 2: declared label range is [0, 2)' in output and
               'Segmentation fault' not in output, output)
    else:
        record('invalid-AO29-label-count', False, 'could not locate encoded label count')
else:
    record('invalid-AO29-label-count', False, so + se)

elapsed = time.monotonic() - start
report = dict(results=results,
              passed=sum(x['passed'] for x in results.values()),
              failed=sum(x['failed'] for x in results.values()),
              skipped=sum(x['skipped'] for x in results.values()),
              elapsed_seconds=round(elapsed, 3), artifact_dir=str(out))
encoded = json.dumps(report, indent=2) + '\n'
(out / 'results.json').write_text(encoded)
if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
    Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
print(f"FOAM labels: PASS={report['passed']} FAIL={report['failed']} SKIP={report['skipped']} elapsed={elapsed:.2f}s")
print(f"Artifacts: {out}")
for name, detail in failures:
    print(f"FAIL {name}: {detail}")
raise SystemExit(bool(report['failed']))
