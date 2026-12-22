#!/usr/bin/env python3
# fixed-bit-conversions.py: Registry-selected fixed-width wrappers:
# independent integers and no helpers.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Registry-selected fixed-width wrappers: independent integers and no helpers."""
from native_test_toolchain import LINUX, SHARED_FLAGS
import argparse,ctypes as C,json,os,random,re,shlex,subprocess,tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('source',type=Path);p.add_argument('--include',type=Path);a=p.parse_args()
 root=a.root.resolve();src=a.source.resolve()
 scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
 out=Path(tempfile.mkdtemp(prefix='fixed-bit-conversions-',dir=scratch))
 cc=shlex.split(os.environ.get('HOST_CC','cc'));cxx=shlex.split(os.environ.get('HOST_CXX','c++'));commands=[];results={}
 def run(label,argv):
  argv=list(map(str,argv));r=subprocess.run(argv,cwd=out,capture_output=True,text=True,timeout=180)
  (out/(label+'.out')).write_text(r.stdout);(out/(label+'.err')).write_text(r.stderr);commands.append(dict(argv=argv,exit=r.returncode));return r
 def check(name,ok,n=1):results[name]=dict(passed=n if ok else 0,failed=int(not ok),skipped=0)
 registry=out/'registry';r=run('registry-build',cxx+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/foam-primitive-registry.cpp',root/'lib/libascomp.a','-lm','-lz','-o',registry]);check('registry/build',r.returncode==0)
 if r.returncode:raise RuntimeError(r.stderr)
 r=run('registry',[registry]);check('registry/read',r.returncode==0)
 rows=[x for line in r.stdout.splitlines()if (x:=json.loads(line))['namespace']=='scalar'and x['family']==8 and
       re.fullmatch(r'(Convert\d+_(Sign|Zero)Extend\d+|Bits\d+_Trunc\d+|(Int|Nat)\d+To(Int|Nat)\d+)',x['name'])]
 code=['#include "foamc_adapter.h"']
 for i,row in enumerate(rows):
  sw=row['arguments'][0]['width'];dw=row['results'][0]['width'];at='FiBits'+str(sw);rt='FiBits'+str(dw)
  arg='FiBits128 a={lo,hi};'if sw==128 else at+' a=('+at+')lo;(void)hi;'
  result='return value;'if dw==128 else'FiBits128 r={(uint64_t)value,0};return r;'
  code.append('FiBits128 probe%d(uint64_t lo,uint64_t hi){%s%s value=foamc_%s(a);%s}'%(i,arg,rt,row['name'],result))
 (out/'wrappers.c').write_text('\n'.join(code)+'\n')
 include=a.include or src/'aldor/src';flags=['-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(include),'-I'+str(root/'include')]
 r=run('native',cc+flags+[*(['-fPIC'] if LINUX else []),'-c','wrappers.c','-o','wrappers.o']);check('wrappers/build',r.returncode==0)
 if r.returncode:raise RuntimeError(r.stderr)
 r=run('undefined',['nm','-u','wrappers.o']);check('wrappers/no-runtime-helpers',not re.search(r'\b_?foamc_\w+',r.stdout))
 shared=out/'wrappers.dylib';r=run('shared',cc+[*SHARED_FLAGS,'wrappers.o',root/'lib/libfoam.a','-lm','-o',shared]);check('wrappers/link',r.returncode==0)
 if r.returncode:raise RuntimeError(r.stderr)
 lib=C.CDLL(str(shared));rng=random.Random(0xb5021)
 class Bits128(C.Structure):_fields_=[('lo',C.c_uint64),('hi',C.c_uint64)]
 for i,row in enumerate(rows):
  sw=row['arguments'][0]['width'];dw=row['results'][0]['width'];f=getattr(lib,'probe'+str(i));f.argtypes=[C.c_uint64,C.c_uint64];f.restype=Bits128
  # Narrow native carriers may contain noncanonical high bits. In particular
  # raw Bits1 value 2 must truncate to zero, not normalize as Boolean true.
  physical=8 if sw<8 else sw;values=list(range(1<<physical))if physical<=8 else [0,1,2,3,(1<<physical)-1,1<<(sw-1),(1<<(sw-1))-1]+[rng.getrandbits(physical)for _ in range(500)]
  count=0;ok=True
  for raw in values:
   x=raw&((1<<sw)-1)
   signed=('SignExtend'in row['name']or row['name'].startswith('Int'))and sw<dw
   if signed and x>>(sw-1):x-=1<<sw
   expected=x&((1<<dw)-1);actual=f(raw&((1<<64)-1),raw>>64);actual=actual.lo|(actual.hi<<64)
   if actual!=expected:ok=False;print('FAIL',row['name'],raw,actual,expected,flush=True);break
   count+=1
  check(row['name'],ok,count)
 report=dict(results=results,commands=commands,artifact_dir=str(out),selected_operations=[r['name']for r in rows]);encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
 if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
 totals={k:sum(v[k]for v in results.values())for k in ['passed','failed','skipped']}
 print('Fixed bit conversions:',totals,'operations='+str(len(rows)),'artifacts='+str(out),flush=True)
 return int(totals['failed']!=0)

if __name__=='__main__':raise SystemExit(main())
