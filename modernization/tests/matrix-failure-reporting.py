#!/usr/bin/env python3
# matrix-failure-reporting.py: Report real row categories separately from
# their one failed gate wrapper.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Report real row categories separately from their one failed gate wrapper."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).resolve()
script = (source/'rebuild.sh').read_text()
start = script.index("import datetime,hashlib,importlib.util,json,pathlib,re,shutil,sys,tempfile\n")
end = script.index('\nPY\n', start)
reporter = script[start:end]
out = Path(tempfile.mkdtemp(prefix='matrix-failure-reporting-'))
work = out/'source'
(work/'modernization').mkdir(parents=True)
shutil.copyfile(source/'modernization/test-census.py',
                work/'modernization/test-census.py')
root = out/'synthetic-root'
for name in ('aldor', 'lib/axllib', 'lib/aldor', 'lib/algebra'):
    (root/'testout'/name).mkdir(parents=True)
(root/'testout/aldor/tout-ok.log').write_text(
    '>> success.sh: (script) OK\n>> failed.sh: (script) ERROR\n')
(root/'testout/aldor/tout-diff.log').write_text('')
(root/'testout/lib/axllib/results.tsv').write_text(
    'suite\tclass\ttest\tkind\tstatus\n'
    'axllib\tok\tstale.as\tcompilation\tDIFFERENT\n')
for suite, directory in (('libaldor', 'aldor'), ('algebra', 'algebra')):
    (root/'testout/lib'/directory/'results.tsv').write_text(
        'suite\tvariant\ttest\tstatus\treference\tactual\n'
        +suite+'\tregular\tvalue\tOK\t\t\n')
validation = root/'modernization-validation'
primitive = validation/'primitive-regressions'
primitive.mkdir(parents=True)
(validation/'test-level').write_text('routine\n')
(validation/'primitive-regressions.status').write_text('1\n')
rows = [dict(suite='packed', name='missing-interface', passed=0, failed=16,
             skipped=0, incomplete=0),
        dict(suite='condition', name='if4', passed=0, failed=2,
             skipped=0, incomplete=0),
        dict(suite='other', name='pending', passed=0, failed=0,
             skipped=0, incomplete=1)]
(primitive/'routine-results.json').write_text(json.dumps(dict(
    totals=dict(PASS=20, FAIL=18, SKIP=9, INCOMPLETE=1), rows=rows)))
# A later focused success must not erase the routine run's failures.
(primitive/'focused-results.json').write_text(json.dumps(dict(
    totals=dict(PASS=99, FAIL=0, SKIP=0, INCOMPLETE=0), rows=[])))
checks = 0
for name, missing in (('failed', False), ('missing-results', True)):
    if missing:
        (primitive/'routine-results.json').unlink()
    destination = out/name
    destination.mkdir()
    env = dict(os.environ)
    env.pop('ALDOR_TEST_OUTPUT_ROOT', None)
    proc = subprocess.run([sys.executable, '-c', reporter, str(destination),
        '0', '0', '0', str(out), 'synthetic-version', 'test-os', 'test-arch',
        str(root)], cwd=work, env=env, text=True, capture_output=True)
    (destination/'stdout').write_text(proc.stdout)
    (destination/'stderr').write_text(proc.stderr)
    assert proc.returncode == 0 and not proc.stderr, (proc.stdout, proc.stderr)
    checks += 1
    text = (destination/'four-world-summary.txt').read_text()
    assert 'Primary P/D/E/I/recorded' in text
    checks += 1
    assert '| 3/1/1/0/5 | 0/1/0/0/0 |' in text, text
    checks += 1
    if missing:
        assert '| INCOMPLETE | INCOMPLETE |' in text, text
        checks += 1
        assert 'INCOMPLETE primitive results' in text
        checks += 1
    else:
        assert '| 20/18/9/1 | 3 |' in text, text
        checks += 1
        assert 'packed: failed assertions=16, incomplete=0, exceptional rows=1' in text
        checks += 1
        assert 'condition: failed assertions=2, incomplete=0, exceptional rows=1' in text
        checks += 1
        assert 'other: failed assertions=0, incomplete=1, exceptional rows=1' in text
        checks += 1
    assert 'Wrapper statuses and primitive assertion totals are separate' in text
    checks += 1
print(f'Matrix failure categories: {checks} PASS / 0 FAIL / 0 SKIP; evidence: {out}')
