#!/usr/bin/env python3
# late-loop-expansion.py: Compact separate-compilation bodies, record
# elimination and native expansion.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Compact separate-compilation bodies, record elimination and native expansion."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    root=args.root.resolve(); source=args.source.resolve()
    fixtures=source/'modernization/tests/late-loop-expansion'
    out=args.output.resolve() if args.output else Path(tempfile.mkdtemp(
        prefix='late-loop-expansion-',dir=os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')))
    out.mkdir(parents=True,exist_ok=True)
    profile=dict(line.split('=',1) for line in
                 (root/'.aldor-build-profile').read_text().splitlines() if '=' in line)
    env=dict(os.environ,ALDORROOT=str(root))
    cc=shlex.split(os.environ.get('HOST_CC',profile['cc']))
    commands=[]; results={}

    def check(name,ok,count=1):
        results[name]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0)

    def run(work,label,argv,required=True):
        argv=list(map(str,argv))
        process=subprocess.run(argv,cwd=work,env=env,capture_output=True,text=True,timeout=90)
        commands.append(dict(cwd=str(work),argv=argv,exit=process.returncode))
        (work/(label+'.out')).write_text(process.stdout)
        (work/(label+'.err')).write_text(process.stderr)
        if required and process.returncode:
            raise RuntimeError(label+': '+process.stdout+process.stderr)
        return process

    try:
        for mode,options in [('default',[]),('explicit',['-Qunroll','-Qunroll-factor=8']),
                             ('scalar',['-Qno-unroll'])]:
            work=out/mode;work.mkdir()
            for name in ('probe','client'):
                shutil.copy2(fixtures/(name+'.as'),work/(name+'.as'))
                # A deliberately small, unchanged caller budget reproduces the
                # phase interaction without a large mathematical library client.
                run(work,name,[root/'bin/aldor','-Q3','-Qinline-size=1',*options,
                    '-laldorstd','-laxllib','-Fao','-Ffm','-Fc',name+'.as'])
            generated=(work/'client.c').read_text()
            check(mode+'/descriptor-eliminated','fi0RecNew' not in generated)
            check(mode+'/constant-numerals','fiARR_TO_SINT' not in generated)
            # Requesting a native output must not alter the exported AO body.
            before=hashlib.sha256((work/'probe.ao').read_bytes()).hexdigest()
            run(work,'ao-only',[root/'bin/aldor','-Q3','-Qinline-size=1',*options,
                '-laldorstd','-laxllib','-Fao','probe.as'])
            check(mode+'/output-independent-AO',before==hashlib.sha256(
                (work/'probe.ao').read_bytes()).hexdigest())
            init=re.search(r'\b(INIT__0_\w+)\(void\)',generated)[1]
            closure=re.search(r'extern FiClos (G_\w+);',generated)[1]
            driver=(fixtures/'driver.c.in').read_text().replace('@INIT@',init).replace('@CLOSURE@',closure)
            (work/'driver.c').write_text(driver)
            native=['-std=c99','-O2','-fno-builtin','-DFOAM_BOX_REP='+profile['boxing'],
                    '-I'+str(root/'include')]
            run(work,'provider-native',cc+native+['-Dfi0RecAlloc=probeRecAlloc','-c','probe.c','-o','probe.o'])
            # The wrapper is compiled without interposition; only generated
            # allocations are redirected to it, preserving the real allocator.
            # Define the hook while including generated code, then restore the
            # real allocator name for the wrapper body.
            driver=driver.replace('#include "client.c"',
                '#define fi0RecAlloc probeRecAlloc\n#include "client.c"\n#undef fi0RecAlloc')
            (work/'driver.c').write_text(driver)
            run(work,'link',cc+native+['driver.c','probe.o','-L'+str(root/'lib'),
                '-laldorstd','-laxllib','-lfoam','-lm','-o','check'])
            process=run(work,'execute',[work/'check'],required=False)
            match=re.fullmatch(r'CHECKS (\d+) FAIL (\d+) RECORDS (\d+) BYTES (\d+)\n',process.stdout)
            ok=process.returncode==0 and match and match.group(2,3,4)==('0','0','0') and not process.stderr
            check(mode+'/native-GC-values-guards-allocation',bool(ok),int(match[1]) if match else 1)
    except Exception as error:
        check('harness',False)
        print('FAIL',error,flush=True)
    totals={key:sum(row[key] for row in results.values()) for key in ('passed','failed','skipped')}
    report=dict(results=results,commands=commands,totals=totals)
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Late loop expansion:',totals,'artifacts='+str(out),flush=True)
    return int(bool(totals['failed']))


if __name__=='__main__':
    raise SystemExit(main())
