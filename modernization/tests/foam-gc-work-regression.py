#!/usr/bin/env python3
# foam-gc-work-regression.py: B41.7b: bounded-segment GC work, actual
# mark/sweep and failure recovery.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.7b: bounded-segment GC work, actual mark/sweep and failure recovery."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path)
    ap.add_argument('source_root',type=Path)
    args=ap.parse_args();root=args.build_root.resolve();src=args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='gc-work-',dir=scratch))
    results={};commands=[];cxx=shlex.split(os.environ.get('HOST_CXX','c++'))

    def run(label,argv):
        argv=list(map(str,argv))
        try:
            p=subprocess.run(argv,cwd=out,capture_output=True,text=True,timeout=180)
            rc,stdout,stderr=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as e:
            rc,stdout,stderr=125,'',str(e)
        (out/(label+'.out')).write_text(stdout);(out/(label+'.err')).write_text(stderr)
        commands.append(dict(argv=argv,exit=rc))
        return rc,stdout

    if os.name!='posix':
        results['fixture-platform']=dict(passed=0,failed=0,skipped=1,
            reason='POSIX fault-injection fixture; Windows VirtualAlloc path requires independent execution')
    else:
        for rep,box in [(1,'LoBox'),(2,'NanBox')]:
            for capacity in [None,4096,16384,65536,262144]:
                for mode,flags in [('production',['-O','-DNDEBUG']),('O2',['-O2'])]:
                    label=box+'-'+mode+('-'+str(capacity) if capacity else '-default')
                    options=['-DALDOR_GC_WORK_TEST_BYTES='+str(capacity)] if capacity else []
                    rc,_=run(label+'-compile',cxx+['-std=c++20','-DFOAM_RTS',
                        '-DGC_WORK_TEST_SEGMENTS','-DFOAM_BOX_REP='+str(rep),*flags,*options,
                        '-I'+str(src/'aldor/src'),src/'modernization/tests/foam-gc-work.cpp',
                        root/'lib/libfoam.a','-lm','-o',label])
                    results[label+'/compile']=dict(passed=int(rc==0),failed=int(rc!=0),skipped=0)
                    if rc:continue
                    selected=capacity or 512000
                    # Each nonterminal chain level leaves a two-word RANGE;
                    # the final node has no child to descend into.
                    boundary=selected//16
                    cases=[(str(n),[str(n),kind]) for n in
                           sorted({64,boundary,boundary+1,boundary+2,2*boundary,4*boundary})
                           for kind in ['raw','box']]
                    cases +=[(kind,['65536'if kind in ['fail','once','late','auto']else'262144'if kind=='reverse'else'1024',kind])
                              for kind in ['fail','once','late','auto','reverse','never','atomic']]
                    cases +=[('fringe',[str(boundary),'fringe'])]
                    cases +=[(kind,['65536',kind])for kind in ['cycle','cycle-box']]
                    for _,argv in cases:
                        case=label+'-'+argv[0]+'-'+argv[1]
                        rc,stdout=run(case,[out/label,*argv])
                        m=re.search(r'GC WORK PASS (\d+) FAIL (\d+)',stdout)
                        passed,failed=map(int,m.groups())if m else(0,1)
                        work=re.search(r'WORK capacity=(\d+) depth=(\d+) peak=(\d+) restart=(\d+)',stdout)
                        if work:
                            actual,depth,peak,restarts=map(int,work.groups())
                            valid=actual==selected
                            if argv[1] in ['raw','box']:
                                valid=valid and peak==2*(depth-1) and restarts==0
                                maps=re.search(r'maps_last=(\d+)',stdout)
                                valid=valid and bool(maps) and (int(maps[1])>0)==(peak>selected//8)
                            passed+=int(valid);failed+=int(not valid)
                        elif argv[1] not in ['atomic','never']:
                            failed+=1
                        results[case]=dict(passed=passed,failed=failed+int(rc!=0 and failed==0),skipped=0,exit=rc)
        # Invalid settings are rejected at compile time, including a well-sized
        # override without the explicit white-box regression guard.
        for value,guard in [(0,True),(48,True),(4097,True),(4096,False)]:
            label='invalid-capacity-'+str(value)+'-'+str(guard)
            rc,_=run(label,cxx+['-std=c++20','-DFOAM_RTS','-fsyntax-only',
                '-DALDOR_GC_WORK_TEST_BYTES='+str(value),
                *(['-DGC_WORK_TEST_SEGMENTS'] if guard else []),
                '-I'+str(src/'aldor/src'),src/'modernization/tests/foam-gc-work.cpp'])
            results[label]=dict(passed=int(rc!=0),failed=int(rc==0),skipped=0)
    data=dict(results=results,commands=commands,artifact_dir=str(out),source_hashes={
        name:hashlib.sha256((src/name).read_bytes()).hexdigest() for name in
        ['aldor/src/store.cpp','aldor/src/sto_btree.c0','modernization/tests/foam-gc-work.cpp']})
    encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(r[k]for r in results.values())for k in ['passed','failed','skipped']}
    print('GC pending work:',totals);print('Artifacts:',out)
    return int(bool(totals['failed']))


if __name__=='__main__':
    raise SystemExit(main())
