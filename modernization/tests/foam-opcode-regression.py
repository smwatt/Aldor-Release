#!/usr/bin/env python3
# foam-opcode-regression.py: Stage 0/1 selectors, legacy metadata/transport
# and frozen output acceptance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Stage 0/1 selectors, legacy metadata/transport and frozen output acceptance."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    tests = src/'modernization/tests'
    (root/'testout').mkdir(exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='foam-opcode-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root))
    commands, results = [], {}

    def record(name, ok, count=1):
        results[name] = dict(passed=count if ok else 0, failed=0 if ok else 1, skipped=0)

    def run(label, argv, cwd=out):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
            (cwd/(label+'.out')).write_text(p.stdout)
            (cwd/(label+'.err')).write_text(p.stderr)
            commands.append(dict(argv=argv, cwd=str(cwd), returncode=p.returncode))
            return p
        except (OSError, subprocess.TimeoutExpired) as exc:
            commands.append(dict(argv=argv, cwd=str(cwd), error=str(exc)))
            return subprocess.CompletedProcess(argv, 125, '', str(exc))

    driver = out/'opcode'
    p = run('build', shlex.split(os.environ.get('HOST_CXX', 'c++')) + [
        '-std=c++20', '-I'+str(src/'aldor/src'), '-I'+str(root/'include'),
        tests/'foam-opcode.cpp', root/'lib/libascomp.a', '-lm', '-lz', '-o', driver])
    record('driver-build-and-frozen-ordinals', p.returncode == 0)
    if p.returncode == 0:
        p = run('structural', [driver])
        record('structural-assertions', p.returncode == 0 and p.stdout.strip().isdigit(),
               int(p.stdout.strip()) if p.stdout.strip().isdigit() else 1)
        for mode in ('bad-read', 'bad-write'):
            for n in (320, 2047, 2048, 32768, 65535):
                p = run(mode+str(n), [driver, mode, n])
                record(mode+'/'+str(n), p.returncode == 1 and
                       'unsupported FOAM operation selector '+str(n) in p.stderr+p.stdout)
    aldor = root/'bin/aldor'
    for name in ('nonreference-legacy-archive.json', 'foam-opcode-0421-archive.json'):
        saved = json.loads((tests/name).read_text())
        data = base64.b64decode(saved['archive_base64'])
        record(name+'/integrity', hashlib.sha256(data).hexdigest() == saved['sha256'])
        work = out/name; work.mkdir(); (work/'transport.ao').write_bytes(data)
        for label,flags in [('decode',['-Ffm=decoded.fm']),('interpret',['-Ginterp'])]:
            p=run(label,[aldor,*flags,'transport.ao'],work)
            record(name+'/reject-old-'+label,p.returncode==1 and
                   'Program fault' not in p.stdout+p.stderr and 'Fatal Error' in p.stdout+p.stderr)
        (work/'decoded.fm').write_text(saved['decoded_foam'])
        for n in (320,2048,65535):
            p=run('bad-audit'+str(n),[driver,'bad-audit',n,work/'decoded.fm'],work)
            # BCall is now generic: 320/65535 are unassigned, while 2048
            # is assigned Bits1_Not with the wrong historical call signature.
            # All three must fail the uniform signature boundary; BVal's
            # separate historical selector diagnostics above are unchanged.
            record(name+'/reject-audit'+str(n),p.returncode==1 and
                   'invalid or unregistered scalar operation/signature' in p.stdout+p.stderr)
    baseline = json.loads((tests/'foam-opcode-generated-baseline.json').read_text())
    for key, hashes in baseline['outputs'].items():
        fixture, level = key.split('/')
        work = out/(fixture+'-'+level); work.mkdir()
        (work/'smoke.fm').write_bytes((tests/fixture).read_bytes())
        if 'generated.fm' in hashes:
            p = run('foam', [aldor, '-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new', '-Q'+level[1:], '-Ffm=generated.fm', 'smoke.fm'], work)
            record(key+'/foam-command', p.returncode == 0)
        p = run('c99', [aldor, '-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new', '-Q'+level[1:], '-Qno-musttail', '-Fc', 'smoke.fm'], work)
        record(key+'/c99-command', p.returncode == 0)
        for file, digest in hashes.items():
            record(key+'/'+file, (work/file).is_file() and
                   hashlib.sha256((work/file).read_bytes()).hexdigest() == digest)
    # Names from the node/protocol namespace must not be mistaken for builtins.
    for name in ('NOp', 'C', 'BitsOp', 'NoSuchOpcode'):
        work = out/('bad-name-'+name); work.mkdir()
        (work/'bad.fm').write_text('(BCall '+name+')\n')
        p = run('reject', [aldor, '-Ffm=out.fm', 'bad.fm'], work)
        record('reject-name/'+name, p.returncode == 1 and
               ('Fatal Error' in p.stdout+p.stderr) and 'Program fault' not in p.stdout+p.stderr)
    report = dict(results=results, commands=commands, artifact_dir=str(out))
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {k: sum(r[v] for r in results.values()) for k,v in
              [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]}
    print('FOAM opcode: '+' '.join(f'{k}={v}' for k,v in totals.items()))
    print('Artifacts: '+str(out))
    return int(bool(totals['FAIL']))


if __name__ == '__main__':
    raise SystemExit(main())
