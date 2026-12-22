#!/usr/bin/env python3
# gate-failure-reporting.py: The existing gate function must expose an
# early failure after later passes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""The existing gate function must expose an early failure after later passes."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

source=Path(sys.argv[1]).resolve()
text=(source/'modernization/validate.sh').read_text()
body=text[text.index('run_core_gate() {'):text.index('\nprimitive_pid=')]
out=Path(tempfile.mkdtemp(prefix='gate-failure-reporting-'))
checks=0
for name,code,diagnostic in [('success',0,False),('failure',7,True),('incomplete',78,True),('stderr',0,True)]:
    work=out/name;work.mkdir()
    runner='''probe() {
    echo product > "$ALDOR_GATE_SCRATCH/driver"
    if [ "$CASE" != success ]; then echo 'FAIL original-check/Q0/SBCL expected42 actual17'; fi
    for n in {1..40}; do echo "PASS later-$n"; done
    if [ "$CASE" = stderr ]; then echo 'ERROR unexpected diagnostic' >&2; fi
    return "$CASE_EXIT"
}
'''
    script='OUT="$CASE_OUT"; ALDOR_TEST_LEVEL=full; core_progress=0; core_gate_status=0; print_group_counts(){ :; };\n'+body+'\n'+runner+'''
run_core_gate synthetic probe
printf 'aggregate=%s\n' "$core_gate_status" > "$OUT/aggregate"
'''
    env=dict(os.environ,CASE=name,CASE_EXIT=str(code),CASE_OUT=str(work))
    p=subprocess.run(['bash','-c',script],env=env,capture_output=True,text=True)
    (work/'stdout').write_text(p.stdout);(work/'stderr').write_text(p.stderr)
    assert p.returncode==0;(work/'aggregate').read_text();checks+=1
    assert (work/'aggregate').read_text()==('aggregate=1\n'if diagnostic else'aggregate=0\n');checks+=1
    assert (work/'synthetic.out').read_text().count('PASS later-')==40;checks+=1
    products = list(work.glob('synthetic.work.*/driver'))
    assert bool(products) == (diagnostic or env.get('ALDOR_KEEP_TEST_ARTIFACTS') == '1')
    checks += 1
    if diagnostic:
        assert 'original-check/Q0/SBCL expected42 actual17'in p.stdout;checks+=1
        assert 'diagnostic evidence:'in p.stdout;checks+=1
    else:
        assert p.stdout=='' and p.stderr=='';checks+=1
    assert (work/'synthetic.status').read_text().strip()==('INCOMPLETE'if code==78 else'1'if name=='stderr'else str(code));checks+=1
print(f'Gate early failure/quiet success/status controls: {checks} PASS / 0 FAIL / 0 SKIP; evidence: {out}')
