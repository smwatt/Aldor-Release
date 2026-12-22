#!/usr/bin/env python3
# foam-fluid-regression.py: Activation fluid cells: lexical identity,
# dynamic imports and diagnostics.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Activation fluid cells: lexical identity, dynamic imports and diagnostics."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path)
    ap.add_argument('source_root',type=Path)
    args=ap.parse_args()
    root,src=args.build_root.resolve(),args.source_root.resolve()
    fixtures=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='foam-fluids-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    results,commands={},[]
    aldor=root/'bin/aldor'
    def run(work,name,argv):
        start=time.monotonic()
        p=subprocess.run(list(map(str,argv)),cwd=work,env=env,capture_output=True,text=True,timeout=60)
        (work/(name+'.out')).write_text(p.stdout)
        (work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=list(map(str,argv)),cwd=str(work),rc=p.returncode,seconds=time.monotonic()-start))
        return p
    def clean(p):
        return p.returncode==0 and not p.stderr and not any(w in p.stdout for w in ('(Error)','(Warning)','(Fatal Error)','Program fault'))
    def record(name,passed):
        results[name]=bool(passed)
        print(name+': '+('PASS' if passed else 'FAIL'),flush=True)
    for stem,expected in [('foam-fluid-cells','12\n13\n14\n99\n14\n6\n8\n20\n22\n'),('foam-fluid-scalars','true\ntrue\n')]:
        work=out/stem;work.mkdir()
        shutil.copyfile(fixtures/(stem+'.as'),work/'test.as')
        p=run(work,'interp',[aldor,'-ginterp','test.as'])
        record(stem+'/interpreter',clean(p) and p.stdout==expected)
        p=run(work,'foam',[aldor,'-Ffm','test.as'])
        fm=(work/'test.fm').read_text() if (work/'test.fm').exists() else ''
        record(stem+'/ordinary-lexical-cell',clean(p) and 'fiFluidCell' in fm and '(RElt' in fm and '(Lex 1' in fm)
        shutil.copyfile(work/'test.as',work/'native.as')
        p=run(work,'native-build',[aldor,'-Q3','-Cargs=-O2','-Fx=native','-laxllib','native.as'])
        ok=clean(p)
        p=run(work,'native',[work/'native']) if ok else None
        record(stem+'/native',p is not None and clean(p) and p.stdout==expected)
    for stem in ('overload','inconsistent'):
        work=out/stem;work.mkdir()
        shutil.copyfile(fixtures/('foam-fluid-'+stem+'.as'),work/'test.as')
        p=run(work,'diagnostics',[aldor,'-Fao','test.as'])
        record(stem+'/reject', '(Error)' in p.stdout and 'Program fault' not in p.stdout and not (work/'test.ao').exists())
    for variant,expected in [('', '42\n'),('-output','CD\n')]:
      for mode in ('interpreter','native'):
          work=out/('import'+variant+'-'+mode);work.mkdir()
          for name in ('provider','client'):
              shutil.copyfile(fixtures/('foam-fluid'+variant+'-'+name+'.as'),work/(name+'.as'))
          p=run(work,'provider',[aldor,'-Fao','provider.as'] if mode=='interpreter' else [aldor,'-Fao','-Fo','provider.as'])
          ok=clean(p)
          if mode=='native':
              p=run(work,'archive',['ar','cr','libprovider.a','provider.o']);ok=ok and clean(p)
              p=run(work,'client-build',[aldor,'-Fx=client','-laxllib','-Clib=provider','-Y.','client.as']);ok=ok and clean(p)
              p=run(work,'client',[work/'client']) if ok else None
          else:
              p=run(work,'client',[aldor,'-ginterp','client.as'])
          record('imported-dynamic-fluid'+variant+'/'+mode,ok and p is not None and clean(p) and p.stdout==expected)
      # The interpreter's uniform closure bridge is selected by the same
      # musttail option that enables compiled N3V2 dispatch. Keep explicit
      # profile controls here: the ordinary interpreter command above is
      # option-off and otherwise misses regressions in imported-fluid bridge
      # execution.
      for option,label in (('-Qmusttail','n3v2'),('-Qno-musttail','legacy')):
          work=out/('import'+variant+'-interpreter-'+label)
          work.mkdir()
          for name in ('provider','client'):
              shutil.copyfile(fixtures/('foam-fluid'+variant+'-'+name+'.as'),work/(name+'.as'))
          p=run(work,'provider',[aldor,'-Fao','provider.as'])
          ok=clean(p)
          p=run(work,'client',[aldor,option,'-ginterp','client.as']) if ok else None
          record('imported-dynamic-fluid'+variant+'/interpreter-'+label,
                 p is not None and clean(p) and p.stdout==expected)
    report=dict(results=results,commands=commands,artifact_dir=str(out))
    encoded=json.dumps(report,indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_FLUID_RESULT_FILE'):
        Path(os.environ['ALDOR_FLUID_RESULT_FILE']).write_text(encoded)
    print(f'FOAM fluids: PASS={sum(results.values())} FAIL={sum(not v for v in results.values())} SKIP=0')
    print('Artifacts: '+str(out))
    return int(not all(results.values()))


if __name__=='__main__':
    raise SystemExit(main())
