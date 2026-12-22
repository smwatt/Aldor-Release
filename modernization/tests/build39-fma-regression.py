#!/usr/bin/env python3
# build39-fma-regression.py: Exact finite-input strict-FMA checks for C99,
# SBCL and Guile.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exact finite-input strict-FMA checks for C99, SBCL and Guile."""
import importlib.util,json,os,random,shlex,struct,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
from native_test_toolchain import CYGWIN, sbcl_path

def main():
    root=Path(sys.argv[1]).resolve();src=Path(sys.argv[2]).resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build39-fma-',dir=scratch))
    results={};commands=[]
    spec=importlib.util.spec_from_file_location('corpus',tests/'foam-scalar-corpus.py');corpus=importlib.util.module_from_spec(spec);spec.loader.exec_module(corpus)
    rng=random.Random(39002);cases=[]
    for w,p,eb in ((32,24,8),(64,53,11)):
        exp=(1<<eb)-1
        for _ in range(512):
            abc=[]
            for _ in range(3):
                x=rng.getrandbits(w)
                if ((x>>(p-1))&exp)==exp:x^=1<<(p-1)
                abc.append(x)
            av,bv,cv=(Fraction(corpus.float_value(x,w)) for x in abc)
            cases.append((w,*abc,corpus.ieee_bits(av*bv+cv,w)))
        sign=1<<(w-1);inf=((1<<(eb))-1)<<(p-1)
        cases.extend((w,*abc,expected) for abc,expected in (
            ((sign,corpus.ieee_bits(1,w),sign),sign),
            ((0,corpus.ieee_bits(1,w),sign),0),
            ((sign,corpus.ieee_bits(1,w),0),0),
            ((0,corpus.ieee_bits(-1,w),sign),sign),
            ((inf,corpus.ieee_bits(2,w),0),inf),
            ((sign|inf,corpus.ieee_bits(2,w),0),sign|inf)))
    (out/'cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    def run(label,argv,cwd=out):
        try:p=subprocess.run(list(map(str,argv)),cwd=cwd,capture_output=True,text=True,timeout=180);rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as e:rc,so,se=125,'',repr(e)
        (out/(label+'.out')).write_text(so);(out/(label+'.err')).write_text(se);commands.append(dict(label=label,argv=list(map(str,argv)),returncode=rc));results[label]=dict(passed=(1 if label.endswith('-compile') else len(cases)) if rc==0 else 0,failed=0 if rc==0 else 1,skipped=0)
        return rc
    c=['#include <stdint.h>','#include <stdio.h>','#include <string.h>','#include "foamc_adapter.h"','struct row { unsigned w; uint64_t a,b,c,e; };','static const struct row rows[] = {']
    c += [f'{{{w},{a}ULL,{b}ULL,{cc}ULL,{e}ULL}},' for w,a,b,cc,e in cases]
    c += ['};','int main(void){for(unsigned i=0;i<sizeof(rows)/sizeof(rows[0]);++i){const struct row*r=&rows[i];if(r->w==32){uint32_t a=(uint32_t)r->a,b=(uint32_t)r->b,cc=(uint32_t)r->c,g;float x,y,z,v;memcpy(&x,&a,4);memcpy(&y,&b,4);memcpy(&z,&cc,4);v=foamc_Flo32_MulAdd(x,y,z);memcpy(&g,&v,4);if(g!=(uint32_t)r->e){fprintf(stderr,"f32[%u] %08x != %08x\\n",i,g,(uint32_t)r->e);return 1;}}else{uint64_t g;double x,y,z,v;memcpy(&x,&r->a,8);memcpy(&y,&r->b,8);memcpy(&z,&r->c,8);v=foamc_Flo64_MulAdd(x,y,z);memcpy(&g,&v,8);if(g!=r->e){fprintf(stderr,"f64[%u] %016llx != %016llx\\n",i,(unsigned long long)g,(unsigned long long)r->e);return 1;}}}printf("EXACT FMA PASS=%lu\\n",(unsigned long)(sizeof(rows)/sizeof(rows[0])));return 0;}']
    (out/'fma.c').write_text('\n'.join(c)+'\n')
    cc_gcc=os.environ.get('ALDOR_FMA_GCC','/usr/bin/gcc' if CYGWIN else '/opt/local/bin/gcc')
    cc_clang=os.environ.get('ALDOR_FMA_CLANG','/usr/bin/clang')
    for name,compiler in (('gcc',cc_gcc),('clang',cc_clang)):
        if run(name+'-compile',shlex.split(compiler)+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'fma.c','-lm','-o',name]):
            results[name+'-execute']=dict(passed=0,failed=1,skipped=0)
        else:
            # Preserve actual output/diagnostics in the same evidence format.
            p=subprocess.run([str(out/name)],cwd=out,capture_output=True,text=True)
            (out/(name+'-execute.out')).write_text(p.stdout);(out/(name+'-execute.err')).write_text(p.stderr);commands.append(dict(label=name+'-execute',argv=[str(out/name)],returncode=p.returncode));results[name+'-execute']=dict(passed=len(cases) if p.returncode==0 else 0,failed=0 if p.returncode==0 else 1,skipped=0)
    # A bounded loop keeps Lisp compilation from treating all vectors as top-level forms.
    rows='\n'.join(f'({w} {a} {b} {cc} {e})' for w,a,b,cc,e in cases)
    lisp='(load '+json.dumps(sbcl_path(root/'lib/foam_l.lsp'))+')\n(in-package "FOAM")\n(sb-int:with-float-traps-masked (:invalid :divide-by-zero :overflow :underflow :inexact)\n(dolist (row \'(\n'+rows+'\n)) (destructuring-bind (w a b c expected) row (let* ((result (if (= w 32) (|Flo32_MulAdd| (|FoamBitsFloat32| a) (|FoamBitsFloat32| b) (|FoamBitsFloat32| c)) (|Flo64_MulAdd| (|FoamBitsFloat64| a) (|FoamBitsFloat64| b) (|FoamBitsFloat64| c)))) (actual (logand (if (= w 32) (|FoamFloat32Bits| result) (|FoamFloat64Bits| result)) (1- (ash 1 w))))) (assert (= actual expected)))))\n)\n(format t "PRODUCTION FMA EXACT PASS=1036~%")\n'
    (out/'fma.lsp').write_text(lisp);run('sbcl',['sbcl','--noinform','--no-userinit','--no-sysinit','--script','fma.lsp'])
    scm='(load '+json.dumps(str(root/'lib/foam_s.scm'))+')\n(let ((rows \'(\n'+rows+'\n))) (for-each (lambda (row) (let* ((w (car row)) (a (cadr row)) (b (caddr row)) (c (cadddr row)) (expected (car (cddddr row))) (actual (if (= w 32) (|FoamFloat32Bits| (|Flo32_MulAdd| (|FoamBitsFloat32| a) (|FoamBitsFloat32| b) (|FoamBitsFloat32| c))) (|FoamFloat64Bits| (|Flo64_MulAdd| (|FoamBitsFloat64| a) (|FoamBitsFloat64| b) (|FoamBitsFloat64| c)))))) (if (not (= actual expected)) (error "FMA oracle mismatch" row actual expected)))) rows))\n(display "PRODUCTION FMA EXACT PASS=1036\n")\n'
    (out/'fma.scm').write_text(scm);run('guile',['guile','--no-auto-compile','-s','fma.scm'])
    report=dict(results=results,passed=sum(x['passed'] for x in results.values()),failed=sum(x['failed'] for x in results.values()),skipped=sum(x['skipped'] for x in results.values()),incomplete=0,commands=commands,artifact_dir=str(out));encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print(f"Build39 FMA exact: PASS={report['passed']} FAIL={report['failed']} SKIP={report['skipped']} INCOMPLETE=0");print('Artifacts: '+str(out));return int(bool(report['failed']))
if __name__=='__main__':raise SystemExit(main())
