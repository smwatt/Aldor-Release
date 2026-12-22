#!/usr/bin/env python3
# testaldor-log-boundaries.py: A failed test's unterminated output must not
# swallow the next status row.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""A failed test's unterminated output must not swallow the next status row."""
from pathlib import Path
import json
import os
import shlex
import subprocess
import sys
import tempfile


def main():
    src=Path(sys.argv[1]).resolve()
    out=Path(tempfile.mkdtemp(prefix='aldor-log-boundaries-'))
    runner=src/'aldor/subcmd/testaldor'
    (out/'unterminated.out').write_bytes(b'partial diagnostic')
    header=str(runner/'testaldor.c').replace('\\','\\\\').replace('"','\\"')
    (out/'driver.c').write_text('#define main original_testaldor_main\n#include "'+header+'"\n#undef main\n'
        'int main(int argc,char **argv){if(argc>1){InitDir=".";OutDir=".";RefDir="refs";puts(fframeAlloc("fixture.as","as",1,argv[1])->setv[0].nameInRef);return 0;}reportStart("failed.as","execution");'
        'reportResult("failed.as",1,"unused","unterminated.out");'
        'reportStart("next.as","execution");puts("OK");return 0;}\n')
    cmd=shlex.split(os.environ.get('HOST_CC','/usr/bin/clang'))+['-std=c99','-I'+str(src/'aldor/src'),str(out/'driver.c'),str(runner/'util.c'),'-o',str(out/'driver')]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
    (out/'compile.out').write_text(p.stdout);(out/'compile.err').write_text(p.stderr)
    checks={'compile-real-reporter':p.returncode==0}
    if p.returncode==0:
        r=subprocess.run([str(out/'driver')],cwd=out,capture_output=True,text=True,timeout=10)
        (out/'report.out').write_text(r.stdout);(out/'report.err').write_text(r.stderr)
        checks['anchored-result-rows']=r.returncode==0 and not r.stderr and '>> failed.as: (execution) ERROR' in r.stdout.splitlines() and '>> next.as: (execution) OK' in r.stdout.splitlines()
        checks['original-output-preserved']=(out/'unterminated.out').read_bytes()==b'partial diagnostic'
    if p.returncode==0:
        for relative in ('fixture.c','fixture.shR','profiles/n3v2/fixture.c','profiles/legacy/fixture.shR',
                         'profiles/historical/fixture.c','profiles/historical/fixture.shR',
                         'profiles/historical/n3v2/fixture.c'):
            path=out/'refs'/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(relative+'\n')
        for profile,ext,expected in [(None,'c','fixture.c'),('n3v2','c','profiles/n3v2/fixture.c'),
                ('legacy','c','fixture.c'),('legacy','shR','profiles/legacy/fixture.shR'),
                ('n3v2','shR','fixture.shR'),('unknown','c','fixture.c')]:
            env=dict(os.environ);env.pop('ALDOR_CALLING_CONVENTION',None)
            if profile is not None:env['ALDOR_CALLING_CONVENTION']=profile
            r=subprocess.run([str(out/'driver'),ext],cwd=out,env=env,capture_output=True,text=True,timeout=10)
            checks['profile-reference/'+str(profile)+'/'+ext]=r.returncode==0 and not r.stderr and r.stdout=='refs/'+expected+'\n'
        for profile,expected in [(None,'profiles/historical/fixture.c'),
                ('legacy','profiles/historical/fixture.c'),
                ('n3v2','profiles/historical/n3v2/fixture.c')]:
            env=dict(os.environ,ALDOR_TEST_OPTIMIZER_PROFILE='historical')
            env.pop('ALDOR_CALLING_CONVENTION',None)
            if profile:env['ALDOR_CALLING_CONVENTION']=profile
            r=subprocess.run([str(out/'driver'),'c'],cwd=out,env=env,capture_output=True,text=True,timeout=10)
            checks['historical-reference/'+str(profile)]=r.returncode==0 and not r.stderr and r.stdout=='refs/'+expected+'\n'
        env=dict(os.environ,ALDOR_TEST_OPTIMIZER_PROFILE='misspelled')
        r=subprocess.run([str(out/'driver'),'c'],cwd=out,env=env,capture_output=True,text=True,timeout=10)
        checks['invalid-optimizer-reference-rejected']=r.returncode!=0 and 'Unknown optimizer reference profile' in r.stderr
    (out/'results.json').write_text(json.dumps({'checks':checks,'compile_command':cmd},indent=2)+'\n')
    for name,ok in checks.items():print(name+': '+('PASS' if ok else 'FAIL'))
    print(f'Testaldor log boundaries: {sum(checks.values())} PASS / {sum(not v for v in checks.values())} FAIL / 0 SKIP')
    print('Artifacts: '+str(out))
    return int(not all(checks.values()))


if __name__=='__main__':
    raise SystemExit(main())
