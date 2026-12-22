# distribution.py: Local orchestration contracts for the actual
# distribution library driver.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Local orchestration contracts for the actual distribution library driver.

Child builders are diagnostic controls. Actual AldorStd compilation/installation
is qualified separately through distro/lib/build.sh build/test aldorstd.
"""
from pathlib import Path
import argparse,json,os,shutil,subprocess

p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
library=Path(__file__).resolve().parent.parent;w=a.output.resolve();w.mkdir(parents=True,exist_ok=True)
root=w/'root';(root/'toolbin').mkdir(parents=True,exist_ok=True)
(root/'toolbin/build-fns.sh').write_text('doMain() { local action=${1:-build}; shift; case "$action" in build) doBuild "$@";; test) doTest "$@";; esac; }\n')
shutil.copyfile(library.parent/'build.sh',w/'build.sh')
stub='''#!/bin/bash
name=NAME
printf '%s %s\\n' "$name" "$*" >> "$TRACE"
if [ "${FAIL_CHILD:-}" = "$name" ]; then exit 7; fi
if [ "${1:-}" = test ]; then
  case "$name" in
    axllib) status='x\\tx\\tx\\tx\\tOK';;
    *) status='x\\tx\\tx\\tOK';;
  esac
  group=$name; [ "$group" != libaldor ] || group=aldor
  mkdir -p "$ALDOR_TEST_OUTPUT_ROOT/lib/$group"
  touch "$ALDOR_TEST_OUTPUT_ROOT/lib/$group/driver"
  printf 'header\\n%b\\n' "$status" > "$ALDOR_TEST_OUTPUT_ROOT/lib/$group/results.tsv"
fi
'''
for name,directory in [('aldor','aldor'),('axllib','axllib'),('aldorstd','aldorstd'),('aldormath','aldormath'),('ax0','ax0'),('axldem','axldem'),('debuglib','debuglib'),('algebra','algebra'),('libaldor','aldor/test'),('algebra','algebra/test')]:
    d=w/directory;d.mkdir(parents=True,exist_ok=True);(d/'build.sh').write_text(stub.replace('NAME',name))
env=dict(os.environ,ALDORROOT=str(root),TRACE=str(w/'trace'),ALDOR_TEST_OUTPUT_ROOT=str(w/'testout'),ALDOR_TEST_LEVEL='full')
rows=[]
def run(name,args,extra=None):
    Path(env['TRACE']).write_text('');r=subprocess.run(['bash','build.sh',*args],cwd=w,env=dict(env,**(extra or{})),text=True,capture_output=True)
    (w/(name+'.out')).write_text(r.stdout);(w/(name+'.err')).write_text(r.stderr)
    trace=Path(env['TRACE']).read_text().splitlines();rows.append(dict(name=name,argv=args,exit=r.returncode,trace=trace));return r,trace
r,t=run('default-build',['build']);assert r.returncode==0 and t==[x+' build'for x in ['aldor','axllib','aldorstd','aldormath','ax0','axldem','debuglib','algebra']],(r,t)
r,t=run('failed-build',['build'],dict(FAIL_CHILD='aldorstd'));assert r.returncode==7 and len(t)==3,(r,t)
r,t=run('focused-build',['build','aldorstd','sentinel']);assert r.returncode==0 and t==['aldorstd build sentinel'],(r,t)
r,t=run('focused-test',['test','aldorstd','--comprehensive']);assert r.returncode==0 and t==['aldorstd test --comprehensive'],(r,t)
r,t=run('full-test',['test']);assert r.returncode==0 and t==[x+' test'for x in ['axllib','libaldor','algebra','aldorstd','aldormath']],(r,t)
r,t=run('routine-test',['test'],dict(ALDOR_TEST_LEVEL='routine'));assert r.returncode==0 and sorted(t)==sorted(x+' test'for x in ['axllib','libaldor','algebra','aldorstd','aldormath']) and t.index('libaldor test')<t.index('algebra test')<t.index('aldorstd test') and t[-1]=='aldormath test',(r,t)
logs = w/'testout/lib/primary-logs'
for group in ('aldorstd', 'aldormath'):
    assert (w/'testout/lib'/group/'results.tsv').is_file()
    if os.environ.get('ALDOR_KEEP_TEST_ARTIFACTS') != '1':
        assert not list(logs.glob(group+'.*/lib/'+group+'/driver'))
r,t=run('routine-retain',['test'],dict(ALDOR_TEST_LEVEL='routine',ALDOR_KEEP_TEST_ARTIFACTS='1'))
assert r.returncode == 0 and list(logs.glob('aldormath.*/lib/aldormath/driver'))
r,t=run('routine-failure',['test'],dict(ALDOR_TEST_LEVEL='routine',FAIL_CHILD='aldorstd'));assert r.returncode!=0 and 'aldorstd test'in t,(r,t)
r,t=run('brief-diffs',['test','-nodiff'],dict(ALDOR_TEST_LEVEL='routine'));assert r.returncode==0 and t[-1]=='aldormath test' and 'axllib test -nodiff'in t,(r,t)
r,t=run('full-failure',['test'],dict(FAIL_CHILD='aldorstd'));assert r.returncode!=0 and t[-1]=='aldormath test',(r,t)
r,t=run('blocked-test',['test'],dict(ALDOR_RUNTIME_BLOCKED='1'));assert r.returncode==0 and t==['axllib test'] and(w/'testout/lib/aldorstd/BLOCKED').exists() and(w/'testout/lib/aldormath/BLOCKED').exists(),(r,t)
r,t=run('focused-math-build',['build','aldormath','sentinel']);assert r.returncode==0 and t==['aldormath build sentinel'],(r,t)
r,t=run('focused-math-test',['test','aldormath','--comprehensive']);assert r.returncode==0 and t==['aldormath test --comprehensive'],(r,t)
r,t=run('full-math-failure',['test'],dict(FAIL_CHILD='aldormath'));assert r.returncode!=0 and t[-1]=='aldormath test',(r,t)
r,t=run('routine-math-failure',['test'],dict(ALDOR_TEST_LEVEL='routine',FAIL_CHILD='aldormath'));assert r.returncode!=0 and t[-1]=='aldormath test',(r,t)
(w/'results.json').write_text(json.dumps(dict(passCount=len(rows),failCount=0,rows=rows),indent=2)+'\n')
print('PASS distribution AldorStd orchestration:',len(rows),'contracts')
