#!/usr/bin/env python3
# memlay-regression.py: Compile and execute the real memory-layout
# diagnostic without suppression.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Compile and execute the real memory-layout diagnostic without suppression."""
import argparse,json,os,platform,re,subprocess,tempfile
from pathlib import Path
from native_test_toolchain import cc_command


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='memlay-',dir=scratch))
    results={};commands=[]
    def check(name,okay):results[name]=dict(passed=int(okay),failed=int(not okay),skipped=0,incomplete=0)
    def run(name,argv):
        p=subprocess.run(list(map(str,argv)),cwd=out,capture_output=True,timeout=60)
        (out/(name+'.out')).write_bytes(p.stdout);(out/(name+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=list(map(str,argv)),exit=p.returncode));return p
    p=run('compile',[*cc_command(),'-std=c99','-pedantic-errors','-I'+str(src/'aldor/src'),
                    src/'aldor/tools/unix/memlay.c','-o',out/'memlay'])
    check('actual-C99-tool',p.returncode==0 and not p.stderr)
    if not p.returncode:
        p=run('execute',[out/'memlay']);check('actual-execution',p.returncode==0 and not p.stderr)
        rows=dict((label,int(value,0)) for value,label in re.findall(r'^(0x[0-9a-f]+|[0-9]+) = (.+)$',p.stdout.decode(),re.M))
        check('actual-allocation',rows.get('malloc(100)',0)>0)
        check('actual-stack-and-data',rows.get('&l0',0)>0 and rows.get('&l1',0)>0 and
              rows.get('&l0')!=rows.get('&l1') and rows.get('zeros',0)>0 and rows.get('ones',0)>0)
        if platform.system()=='Darwin':
            check('actual-Darwin-allocator',rows.get('malloc zone',0)>0 and
                  rows.get('malloc usable bytes',0)>=100 and 'sbrk(0)' not in rows)
        else:check('legacy-break-probe','sbrk(0)' in rows)
    counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
    text=json.dumps(dict(results=results,counts=counts,commands=commands,artifact_dir=str(out)),indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Memory-layout diagnostic: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
