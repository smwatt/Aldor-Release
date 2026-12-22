#!/usr/bin/env python3
# flo128-core-d061.py: Focused exact-bit validation for the four D061
# binary128 core operations.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused exact-bit validation for the four D061 binary128 core operations."""
import importlib.util, json, os, shlex, shutil, subprocess, tempfile, time
from pathlib import Path

MASK112=(1<<112)-1
SIGN=1<<127
QNAN=0x7fff8000000000000000000000000000

def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    spec=importlib.util.spec_from_file_location('flo128_exact_oracle',src/'modernization/tests/flo128-addsub-oracle.py')
    oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='flo128-d061-',dir=scratch))
    one=0x3fff000000000000<<64
    half_ulp=0x3f8e000000000000<<64
    one_half_ulp=0x3f8f800000000000<<64
    minnorm=1<<112
    maxfinite=(0x7ffeffffffffffff<<64)|((1<<64)-1)
    finite_words=[0,SIGN,1,SIGN|1,(1<<112)-1,minnorm,SIGN|minnorm,
                  one,SIGN|one,one|1,one|half_ulp,one|one_half_ulp,
                  0x4000000000000000<<64,SIGN|(0x4000000000000000<<64),
                  maxfinite,SIGN|maxfinite,0x0001<<112,(0x7ffe<<112)|MASK112]
    pairs=[]
    for x,y in [(0,0),(SIGN,SIGN),(0,SIGN),(SIGN,0),(one,one),(one,SIGN|one),
                (one,half_ulp),(one,one_half_ulp),(minnorm,1),(minnorm-1,1),
                (maxfinite,maxfinite),(maxfinite,SIGN|one),(1,SIGN|1),
                (one,1),(0x4000000000000000<<64,SIGN|one)]:
        pairs.append((x,y,oracle.oracle(x,y),oracle.oracle(x,y,True)))
    rng=__import__('random').Random(610128)
    for _ in range(256):
        x=rng.getrandbits(128);y=rng.getrandbits(128)
        if ((x>>112)&0x7fff)==0x7fff:x^=1<<112
        if ((y>>112)&0x7fff)==0x7fff:y^=1<<112
        pairs.append((x,y,oracle.oracle(x,y),oracle.oracle(x,y,True)))
    inf=0x7fff000000000000<<64;neginf=SIGN|inf
    exceptional=[(QNAN,one,QNAN,QNAN),(inf,neginf,QNAN,inf),
                 (inf,inf,inf,QNAN),(neginf,one,neginf,neginf),
                 (0x7fff0000000000000000000000000001,one,QNAN,QNAN)]
    pairs.extend(exceptional)
    unary=sorted(set(finite_words+[0x7fff000000000000<<64,SIGN|(0x7fff000000000000<<64),
        QNAN,QNAN|1,SIGN|QNAN|0x12345,SIGN|0x7fff0000000000000000000000000001]))
    c=['#include <stdio.h>','#include "foamc_float128_arith.h"',
       'struct pair{unsigned long long al,ah,bl,bh,el,eh,sl,sh;};',
       'struct unary{unsigned long long lo,hi,neglo,neghi,abslo,abshi;};',
       'static const struct pair pairs[]={']
    c += [f'{{{x&((1<<64)-1)}ULL,{x>>64}ULL,{y&((1<<64)-1)}ULL,{y>>64}ULL,{z&((1<<64)-1)}ULL,{z>>64}ULL,{w&((1<<64)-1)}ULL,{w>>64}ULL}},'
          for x,y,z,w in pairs]
    c += ['};','static const struct unary unary[]={']
    c += [f'{{{x&((1<<64)-1)}ULL,{x>>64}ULL,{(x^SIGN)&((1<<64)-1)}ULL,{(x^SIGN)>>64}ULL,{x&((1<<127)-1)&((1<<64)-1)}ULL,{(x&((1<<127)-1))>>64}ULL}},' for x in unary]
    c += ['};','int main(void){unsigned long i;foamc_float128 a,b,r;',
          'for(i=0;i<sizeof(pairs)/sizeof(pairs[0]);++i){const struct pair*p=&pairs[i];a=foamc_f128_bits(p->al,p->ah);b=foamc_f128_bits(p->bl,p->bh);',
          'r=foamc_f128_add(a,b);if(r.lo!=p->el||r.hi!=p->eh){fprintf(stderr,"add row %lu\\n",i);return 1;}',
          'r=foamc_f128_sub(a,b);if(r.lo!=p->sl||r.hi!=p->sh){fprintf(stderr,"sub row %lu\\n",i);return 2;}}',
          'for(i=0;i<sizeof(unary)/sizeof(unary[0]);++i){const struct unary*p=&unary[i];a=foamc_f128_bits(p->lo,p->hi);',
          'r=foamc_f128_neg(a);if(r.lo!=p->neglo||r.hi!=p->neghi){fprintf(stderr,"neg row %lu\\n",i);return 3;}',
          'r=foamc_f128_abs(a);if(r.lo!=p->abslo||r.hi!=p->abshi){fprintf(stderr,"abs row %lu\\n",i);return 4;}}',
          f'printf("D061 PASS=%u FAIL=0\\n",(unsigned)(sizeof(pairs)/sizeof(pairs[0])*2+sizeof(unary)/sizeof(unary[0])*2));return 0;}}']
    source=out/'check.c';source.write_text('\n'.join(c)+'\n')
    compilers=[]
    for name,candidate in [('Clang21',os.environ.get('ALDOR_F128_CLANG','/usr/bin/clang')),
                           ('GCC14.3',os.environ.get('ALDOR_F128_GCC','/opt/local/bin/gcc-mp-14'))]:
        path=shutil.which(candidate) if not Path(candidate).is_absolute() else candidate
        if path and Path(path).is_file():compilers.append((name,shlex.split(path)))
    results={}
    for name,cc in compilers:
        binary=out/(name.lower().replace('.','-'))
        t=time.monotonic();p=subprocess.run(cc+['-std=c99','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(src/'aldor/src'),
            str(source),str(src/'aldor/src/foamc_core.c'),'-o',str(binary)],capture_output=True,text=True)
        compile_seconds=time.monotonic()-t
        (out/(name+'.compile.err')).write_text(p.stderr)
        if p.returncode:results[name]=dict(passed=0,failed=1,compile_seconds=compile_seconds,run_seconds=0,stderr=p.stderr[-1000:]);continue
        t=time.monotonic();r=subprocess.run([str(binary)],capture_output=True,text=True);run_seconds=time.monotonic()-t
        (out/(name+'.run.out')).write_text(r.stdout);(out/(name+'.run.err')).write_text(r.stderr)
        results[name]=dict(passed=(len(pairs)+len(unary))*2 if r.returncode==0 else 0,failed=0 if r.returncode==0 else 1,
            compile_seconds=compile_seconds,run_seconds=run_seconds,summary=r.stdout.strip(),stderr=r.stderr[-1000:])
    if not results:results['compiler-availability']=dict(passed=0,failed=0,skipped=1,reason='Clang and GCC unavailable')
    totals={k:sum(v.get(k,0) for v in results.values()) for k in ('passed','failed','skipped')}
    report=dict(results=results,pairs=len(pairs),unary_words=len(unary),oracle='Python Fraction exact decode/round-to-nearest-even',artifact_dir=str(out),**totals)
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f"Flo128 D061 kernel: PASS={totals['passed']} FAIL={totals['failed']} SKIP={totals['skipped']}")
    for name,row in results.items():print(f"{name}: compile={row.get('compile_seconds',0):.3f}s run={row.get('run_seconds',0):.3f}s {row.get('summary',row.get('reason',''))}")
    print('Artifacts: '+str(out));return int(totals['failed']!=0)

if __name__=='__main__':raise SystemExit(main())
