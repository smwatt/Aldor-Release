#!/usr/bin/env python3
# foam-metadata-regression.py: FOAM semantic flags must survive independent
# optimizer scratch writes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""FOAM semantic flags must survive independent optimizer scratch writes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from native_test_toolchain import cxx_command


PROBE = r'''
#include "foam.h"
int main() {
    union foam storage{};
    Foam node=Foam::fromPointer(&storage);
    foamPure(node)=false;foamFixed(node)=true;foamLazy(node)=false;
    node->hdr.info.defNo=25;
    if(foamPure(node) || !foamFixed(node) || foamLazy(node))return 1;
    foamPure(node)=true;foamFixed(node)=false;foamLazy(node)=true;
    node->hdr.info.opt=nullptr;
    if(!foamPure(node) || foamFixed(node) || !foamLazy(node))return 2;
    node->hdr.info.defNo=1024;
    if(!foamPure(node) || foamFixed(node) || !foamLazy(node))return 3;
    return 0;
}
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='foam-metadata-', dir=scratch))
    (out/'probe.cpp').write_text(PROBE)
    commands, results = [], {}
    for name, argv in [('compile', [*cxx_command(), '-std=c++20', '-O2',
            '-I'+str(src/'aldor/src'), '-I'+str(root/'include'),
            'probe.cpp', '-o', 'probe']), ('execute', [out/'probe'])]:
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=out, capture_output=True, timeout=120)
        (out/(name+'.out')).write_bytes(p.stdout)
        (out/(name+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, exit=p.returncode, cwd=str(out)))
        ok = p.returncode == 0 and not p.stdout and not p.stderr
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0, incomplete=0)
        if not ok:
            break
    encoded = json.dumps(dict(results=results, commands=commands, artifact_dir=str(out)), indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    failed = sum(row['failed'] for row in results.values())
    print('FOAM independent metadata: '+str(sum(row['passed'] for row in results.values()))+
          ' PASS / '+str(failed)+' FAIL; artifacts: '+str(out))
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
