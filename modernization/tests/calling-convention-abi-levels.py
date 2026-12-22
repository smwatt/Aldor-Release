#!/usr/bin/env python3
# calling-convention-abi-levels.py: An explicit calling ABI must survive
# optimization levels and -Qall.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""An explicit calling ABI must survive optimization levels and -Qall."""
import json
import os
from pathlib import Path
from musttail_support import native_profiles
from native_test_toolchain import cc_command, cxx_command
import subprocess
import sys
import tempfile

SOURCE='''#pile
#include "axllib.as"
import from SingleInteger
f(x: SingleInteger): SingleInteger == x + 1
print << f(41) << newline
'''


def main():
    root,distro=(Path(x).resolve() for x in sys.argv[1:3])
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='calling-convention-levels-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    profiles,capability=native_profiles(out)
    cases=[]
    for level in range(10):
        cases.extend([(f'Q{level}-default','',[f'-Q{level}'],False),
                      (f'Q{level}-environment','-Qmusttail',[f'-Q{level}'],True),
                      (f'Q{level}-explicit-first','',['-Qmusttail',f'-Q{level}'],True),
                      (f'Q{level}-explicit-last','',[f'-Q{level}','-Qmusttail'],True)])
    cases.extend([('all-default','',['-Qall'],False),
                  ('all-explicit','',['-Qmusttail','-Qall'],True),
                  ('no-all-explicit','',['-Qmusttail','-Qno-all'],True),
                  ('last-legacy','-Qmusttail',['-Q3','-Qno-musttail','-Q4'],False),
                  ('last-uniform','-Qno-musttail',['-Q3','-Qmusttail','-Q4'],True)])
    records=[]
    def run(work,label,argv,extra):
        p=subprocess.run(list(map(str,argv)),cwd=work,env=dict(env,ALDORARGS=extra),capture_output=True,text=True,timeout=180)
        (work/(label+'.out')).write_text(p.stdout);(work/(label+'.err')).write_text(p.stderr)
        return p
    for name,extra,args,want in cases:
        work=out/name;work.mkdir();(work/'probe.as').write_text(SOURCE)
        cmd=[root/'bin/aldor',*args,'-Fc','probe.as'];p=run(work,'generate',cmd,extra)
        c=(work/'probe.c').read_text() if (work/'probe.c').exists() else ''
        guard='fiMustTailAbiN3V2' in c;uniform='CFU' in c
        ok=p.returncode==0 and bool(c) and guard==want and uniform==want
        records.append(dict(name=name,argv=list(map(str,cmd)),ALDORARGS=extra,exit=p.returncode,guard=guard,uniform=uniform,want=want,ok=ok))
        print(name+': '+('PASS' if ok else 'FAIL'),flush=True)
    if capability['status']=='PASS':
        work=out/'Q3-environment'
        p=run(work,'build',[root/'bin/aldor','-Q3','-Fc','-Fo','-Fx=program','-laxllib','probe.as'],'-Qmusttail')
        ok=p.returncode==0
        if ok:
            p=run(work,'execute',[work/'program'],'-Qmusttail');ok=p.returncode==0 and p.stdout=='42\n' and not p.stderr
        records.append(dict(name='Q3-environment-executable',exit=p.returncode,ok=ok))
        print('Q3-environment-executable: '+('PASS' if ok else 'FAIL'),flush=True)
        obj=run(work,'object-abi',['/usr/bin/nm','-u','probe.o'],'') if (work/'probe.o').exists() else None
        object_ok=obj is not None and obj.returncode==0 and 'fiMustTailAbiN3V2' in obj.stdout
        records.append(dict(name='Q3-environment-object-ABI',exit=None if obj is None else obj.returncode,ok=object_ok))
        print('Q3-environment-object-ABI: '+('PASS' if object_ok else 'FAIL'),flush=True)
    else:
        records.extend([dict(name='Q3-environment-executable',ok=None,skip=capability['reason']),dict(name='Q3-environment-object-ABI',ok=None,skip=capability['reason'])])
        work=out/'fallback';work.mkdir();(work/'probe.as').write_text(SOURCE)
        p=run(work,'build',[root/'bin/aldor','-Q3','-Qno-musttail','-Fx=program','-laxllib','probe.as'],'')
        ok=p.returncode==0
        if ok:
            p=run(work,'execute',[work/'program'],'');ok=p.returncode==0 and p.stdout=='42\n' and not p.stderr
        records.append(dict(name='fallback-executable',exit=p.returncode,ok=ok))
    (out/'results.json').write_text(json.dumps(records,indent=2)+'\n')
    passed=sum(x['ok'] is True for x in records);failed=sum(x['ok'] is False for x in records);skipped=sum(x['ok'] is None for x in records)
    print(f'Calling-convention optimization levels: {passed} PASS / {failed} FAIL / {skipped} SKIP')
    print('Artifacts: '+str(out))
    return int(bool(failed))


if __name__=='__main__':
    raise SystemExit(main())
