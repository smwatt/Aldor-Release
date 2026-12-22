#!/usr/bin/env python3
# record-call-word.py: Typed local record returns retain their address
# through abstract Word stores.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Typed local record returns retain their address through abstract Word stores."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from native_test_toolchain import cc_command,cxx_command


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='record-call-word-',dir=scratch))
    results={};commands=[];env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='')
    def run(label,argv,work):
        p=subprocess.run(list(map(str,argv)),cwd=work,env=env,capture_output=True,timeout=120)
        (work/(label+'.out')).write_bytes(p.stdout);(work/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=list(map(str,argv)),cwd=str(work),exit=p.returncode));return p
    def check(label,p):
        okay=p.returncode==0 and not p.stdout and not p.stderr
        results[label]=dict(passed=int(okay),failed=int(not okay),skipped=0,incomplete=0)
        return okay
    for profile,flags in [('modern',[]),('historical',['-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new'])]:
        for q in (0,1,3):
            label=profile+'/Q'+str(q);work=out/profile/('Q'+str(q));work.mkdir(parents=True)
            shutil.copyfile(src/'modernization/tests/record-call-word.as',work/'smoke.as')
            p=run('generate',[root/'bin/aldor','-Q'+str(q),*flags,'-Qno-musttail','-Fao','-Ffm','-Fc','smoke.as'],work)
            if not check(label+'/generation',p):continue
            code=(work/'smoke.c').read_text();entry=re.search(r'extern FiClos (G_\w+_smoke);',code)
            if not entry:raise ValueError('Missing real initializer closure')
            (work/'driver.c').write_text('#include "smoke.c"\nint main(void){fiInitialiseFpu();INIT__0_smoke();fiCall0(void,'+entry[1]+');return 0;}\n')
            p=run('C99',[*cc_command(),'-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work)
            if not check(label+'/strict-C99',p):continue
            p=run('link',[*cxx_command(),'driver.o',root/'lib/libaxllib.a',root/'lib/libfoamlib.a',root/'lib/libfoam.a','-lm','-o','program'],work)
            if check(label+'/link',p):check(label+'/identity-values-effects',run('execute',[work/'program'],work))
            # Generate interpreter input independently from source; importing
            # a previously optimized AO would not test the original Q0/Q1 path.
            interpreted=work/'interpreted';interpreted.mkdir()
            shutil.copyfile(work/'smoke.as',interpreted/'smoke.as')
            p=run('interpreter',[root/'bin/aldor','-Q'+str(q),*flags,'-Ginterp','smoke.as'],interpreted)
            check(label+'/interpreter',p)
    counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
    text=json.dumps(dict(results=results,counts=counts,commands=commands,artifact_dir=str(out)),indent=2)+'\n'
    (out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Record call/Word transport: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
