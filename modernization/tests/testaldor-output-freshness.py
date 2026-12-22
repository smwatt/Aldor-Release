#!/usr/bin/env python3
# testaldor-output-freshness.py: Exercise real generation comparisons,
# retained output and stale/missing output.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise real generation comparisons, retained output and stale/missing output."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


def main():
    src = Path(sys.argv[1]).resolve()
    out = Path(tempfile.mkdtemp(prefix='testaldor-freshness-'))
    tools = src/'aldor/subcmd/testaldor'
    command = [*shlex.split(os.environ.get('HOST_CC', 'cc')), '-std=c99', '-pedantic-errors',
               '-I'+str(src/'aldor/src'), str(tools/'testaldor.c'), str(tools/'util.c'),
               '-o', str(out/'testaldor')]
    p = subprocess.run(command, capture_output=True, text=True)
    (out/'compile.out').write_text(p.stdout)
    (out/'compile.err').write_text(p.stderr)
    checks = {'compile': p.returncode == 0 and not p.stderr}
    if not checks['compile']:
        print(p.stderr)
        return 1
    for name in ['bin', 'actual', 'refs']:
        (out/name).mkdir()
    (out/'a.as').write_text('--> testgen c\n')
    reference = out/'refs/a.c'
    reference.write_text('verified product\n')
    fake = out/'bin/aldor'
    fake.write_text('#!'+sys.executable+'\n'+'''import os, pathlib, sys
if os.environ.get('PRODUCE') == '1':
    directory = pathlib.Path(sys.argv[sys.argv.index('-R')+1])
    (directory/'a.c').write_text('verified product\\n')
sys.exit(int(os.environ.get('COMPILER_EXIT', '0')))
''')
    fake.chmod(0o755)
    def run(name, produce, rc=0, actual='actual'):
        argv = [str(out/'testaldor'), '-keep', '-only', 'testgen', '-outdir', actual,
                '-refdir', 'refs', 'a.as']
        env = dict(os.environ, PATH=str(out/'bin')+os.pathsep+os.environ['PATH'],
                   PRODUCE=str(produce), COMPILER_EXIT=str(rc), ALDORARGS='')
        p = subprocess.run(argv, cwd=out, env=env, capture_output=True, text=True)
        (out/(name+'.out')).write_text(p.stdout)
        (out/(name+'.err')).write_text(p.stderr)
        return p
    (out/'actual/a').mkdir()
    (out/'actual/a/evidence').write_text('unrelated directory evidence\n')
    p = run('keep', 1)
    checks['same-basename-directory-preserved']=(out/'actual/a/evidence').read_text()=='unrelated directory evidence\n'
    checks['keep-real-output'] = p.returncode == 0 and (out/'actual/a.c').is_file()
    (out/'actual/a.c').write_bytes(reference.read_bytes())
    p = run('stale', 0)
    checks['stale-cannot-pass'] = p.returncode != 0 and 'ERROR' in p.stdout
    checks['missing-current-output'] = not (out/'actual/a.c').exists()
    p = run('compiler-fails', 1, rc=9)
    checks['matching-file-cannot-hide-failed-compiler'] = p.returncode != 0 and 'ERROR' in p.stdout
    before = reference.read_bytes()
    p = run('reference-alias', 0, actual='refs')
    checks['reference-alias-rejected'] = p.returncode != 0
    checks['reference-preserved'] = reference.is_file() and reference.read_bytes() == before
    for name, body in [('one', 'echo data > "$TMPDIR/marker"\necho ok\n'),
                       ('two', '[ ! -e "$TMPDIR/marker" ] || exit 9\necho ok\n')]:
        (out/(name+'.sh')).write_text('#!/bin/sh\n'+body)
        (out/'refs'/(name+'.shR')).write_text('ok\n')
    p = subprocess.run([str(out/'testaldor'), '-keep', '-only', 'testscript',
                        '-outdir', 'actual', '-refdir', 'refs', 'one.sh', 'two.sh'],
                       cwd=out, capture_output=True, text=True)
    (out/'script-isolation.out').write_text(p.stdout)
    (out/'script-isolation.err').write_text(p.stderr)
    checks['isolated-script-products'] = p.returncode == 0 and p.stdout.count('(script) OK') == 2
    # Keeping a generation result must not make later execution/error phases
    # consume or diagnose its same-basename intermediate products.
    fake.write_text('#!'+sys.executable+'\n'+"""import pathlib,sys
work=pathlib.Path(sys.argv[sys.argv.index('-R')+1])
if '-grun' in sys.argv:
 if any((work/('a.'+ext)).exists() for ext in ('ao','fm','c')):
  print('unexpected stale compiler product');sys.exit(8)
 print('ran')
else:
 (work/'a.c').write_text('verified product\\n')
 (work/'a.ao').write_bytes(b'prior AO evidence')
 (work/'a.fm').write_text('prior FM evidence')
""")
    (out/'a.as').write_text('--> testgen c\n--> testrun\n--> testrun -Q3\n')
    (out/'refs/a.out').write_text('ran\n')
    p=subprocess.run([str(out/'testaldor'),'-keep','-outdir','actual','-refdir','refs','a.as'],
                     cwd=out,env=dict(os.environ,PATH=str(out/'bin')+os.pathsep+os.environ['PATH'],ALDORARGS=''),
                     capture_output=True,text=True)
    (out/'kept-phase-isolation.out').write_text(p.stdout)
    (out/'kept-phase-isolation.err').write_text(p.stderr)
    checks['kept-generation-independent-from-execution']=p.returncode==0 and p.stdout.count(' OK')==3
    retained=list((out/'actual').glob('retained-*'))
    checks['prior-AO-and-FM-evidence-preserved']=any((p/'a.ao').is_file() and
        (p/'a.ao').read_bytes()==b'prior AO evidence' and
        (p/'a.fm').read_text()=='prior FM evidence' for p in retained)
    checks['each-execution-output-retained']=len(list((out/'actual').rglob('a.out')))==2
    executions=list((out/'actual').glob('execution-*'))
    checks['exact-execution-evidence-retained']=len(executions)==2 and all((p/'command.txt').read_text().startswith('exit=0\n') and '-grun' in (p/'command.txt').read_text() and (p/'stdout-stderr.log').read_bytes()==b'ran\n' for p in executions)
    (out/'io-probe.c').write_text('#include <stdio.h>\n#include <string.h>\n#include "util.h"\nint main(int argc,char **argv){if(argc!=4)return 99;return strcmp(argv[1],"copy")==0 ? osFileCopy(argv[2],argv[3])==0 : osFileEqual(argv[2],argv[3])!=0;}\n')
    io_command=[*shlex.split(os.environ.get('HOST_CC','cc')),'-std=c99','-pedantic-errors',
        '-I'+str(tools),'-I'+str(src/'aldor/src'),str(out/'io-probe.c'),str(tools/'util.c'),'-o',str(out/'io-probe')]
    p=subprocess.run(io_command,capture_output=True,text=True)
    (out/'io-compile.out').write_text(p.stdout);(out/'io-compile.err').write_text(p.stderr)
    checks['I/O-probe-compilation']=p.returncode==0 and not p.stderr
    if p.returncode==0:
        for mode in ('copy','compare'):
            args=[str(out/'io-probe'),mode,str(out/'actual'),str(out/'bad-copy' if mode=='copy' else out/'actual')]
            p=subprocess.run(args,capture_output=True,text=True)
            (out/('I-O-'+mode+'.out')).write_text(p.stdout);(out/('I-O-'+mode+'.err')).write_text(p.stderr)
            checks[mode+'-read-error-cannot-succeed']=p.returncode==0 and not p.stdout+p.stderr
    (out/'results.json').write_text(json.dumps(dict(checks=checks, compile_command=command), indent=2)+'\n')
    print(f'Testaldor freshness: {sum(checks.values())} PASS / {sum(not x for x in checks.values())} FAIL; artifacts: {out}')
    return int(not all(checks.values()))


if __name__ == '__main__':
    raise SystemExit(main())
