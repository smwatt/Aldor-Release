#!/usr/bin/env python3
# foundation-cold.py: Retain the isolated cold input-helper inlining
# failure and passing controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Retain the isolated cold input-helper inlining failure and passing controls.

These are compiler diagnostics, separate from the mathematical acceptance count.
Reuse qualified provider objects; no compiler or runtime implementation changes.
"""
from pathlib import Path
import argparse,json,os,shutil,subprocess
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--providers',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cc',default='/opt/local/bin/gcc-mp-15');a=p.parse_args()
root=a.root.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);source=Path(__file__).resolve().parent/'foundation/probes/cold-input.as';rows=[]
for variant in ['Q0','Q3','Q3-noinline']:
 w=out/variant;w.mkdir(exist_ok=True);(w/'tmp').mkdir(exist_ok=True)
 for n in ['intrinsic-scalars.ao','intrinsic-scalars.o']:shutil.copyfile(a.providers/variant/n,w/n)
 shutil.copyfile(source,w/'cold-input.as');env=dict(os.environ,ALDORROOT=str(root),TMPDIR=str(w/'tmp'),ALDORTMP=str(w/'tmp'))
 cmd=[root/'bin/aldor','-laldorstd','-laxllib','-Q'+('0'if variant=='Q0'else'3'),*(['-Qno-inline']if variant.endswith('noinline')else[]),'-Ccc='+a.cc,'-Fao','-Fc','-Ffm','-Fx=cold-input','cold-input.as','intrinsic-scalars.o']
 x=subprocess.run(list(map(str,cmd)),cwd=w,env=env,text=True,capture_output=True,timeout=60);(w/'compile.out').write_text(x.stdout);(w/'compile.err').write_text(x.stderr);assert x.returncode==0,(variant,x.stdout,x.stderr)
 y=subprocess.run([str(w/'cold-input')],cwd=w,env=env,text=True,capture_output=True,timeout=15);(w/'execute.out').write_text(y.stdout);(w/'execute.err').write_text(y.stderr)
 if variant=='Q3':
  assert y.returncode==-11 and not y.stdout and not y.stderr,(variant,y.returncode,y.stdout,y.stderr)
  result='EXPECTED_COMPILER_FAILURE';requirement='Initialize an exported input-helper closure before a devirtualized/inlined consumer calls it'
 else:
  assert y.returncode==0 and y.stdout=='PASS cold scalar input\n'and not y.stderr,(variant,y.returncode,y.stdout,y.stderr)
  result='POSITIVE_CONTROL';requirement=None
 rows.append(dict(variant=variant,result=result,requirement=requirement,compileCommand=list(map(str,cmd)),exit=y.returncode,stdout=y.stdout,stderr=y.stderr));print(variant,result,flush=True)
(out/'results.json').write_text(json.dumps(dict(rows=rows,scope='test-only input helper cold initialization; not a failed floating arithmetic oracle'),indent=2)+'\n')
