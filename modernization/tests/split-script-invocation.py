#!/usr/bin/env python3
# split-script-invocation.py: The real split-output script forwards
# profiles and fails at generation errors.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""The real split-output script forwards profiles and fails at generation errors."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    src = Path(sys.argv[1]).resolve()
    out = Path(tempfile.mkdtemp(prefix='split-script-invocation-'))
    binary = out/'bin'; binary.mkdir()
    compiler = binary/'aldor'
    compiler.write_text('#!'+sys.executable+'\n'+'''import json, os, pathlib, sys
pathlib.Path(os.environ['SPLIT_ARGUMENTS']).write_text(json.dumps(sys.argv[1:]))
if os.environ.get('SPLIT_FAIL'): sys.exit(9)
for name in ['mandel.c','mandel.h','mande001.c']:
    pathlib.Path(name).write_text('/* invocation control */\\n')
''')
    compiler.chmod(0o755)
    results = {}
    for profile, expected in [('', []), ('modern', ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new']),
                             ('historical', ['-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new'])]:
        work = out/(profile or 'default'); work.mkdir()
        args = work/'arguments.json'
        env = dict(os.environ, PATH=str(binary)+os.pathsep+os.environ['PATH'],
            TMPDIR=str(work), ALDOR_TEST_OPTIMIZER_PROFILE=profile, SPLIT_ARGUMENTS=str(args))
        p = subprocess.run(['sh', str(src/'lib/axllib/test/genc0.sh')],
                           cwd=src/'lib/axllib/test', env=env, capture_output=True)
        (work/'stdout').write_bytes(p.stdout); (work/'stderr').write_bytes(p.stderr)
        observed = json.loads(args.read_text())
        results[profile+'/success'] = p.returncode == 0 and not p.stderr
        results[profile+'/exact-options'] = observed == [*expected, '-Csmax=50', '-Fc', str(src/'lib/axllib/test/mandel.as')]
        env['SPLIT_FAIL'] = '1'
        p = subprocess.run(['sh', str(src/'lib/axllib/test/genc0.sh')],
                           cwd=src/'lib/axllib/test', env=env, capture_output=True)
        (work/'failed.stdout').write_bytes(p.stdout); (work/'failed.stderr').write_bytes(p.stderr)
        results[profile+'/failed-generation-propagates'] = p.returncode == 9 and b'-- The files are:' not in p.stdout
    (out/'results.json').write_text(json.dumps(results, indent=2)+'\n')
    print('Split script invocation: '+str(sum(results.values()))+' PASS / '+
          str(sum(not value for value in results.values()))+' FAIL; artifacts: '+str(out))
    return int(not all(results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
