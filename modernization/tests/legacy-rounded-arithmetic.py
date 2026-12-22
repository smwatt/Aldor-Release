#!/usr/bin/env python3
# legacy-rounded-arithmetic.py: Real native legacy bound-widening versus
# SBCL/Guile source and compiled paths.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Real native legacy bound-widening versus SBCL/Guile source and compiled paths.

R* is deliberately the verified native legacy rule, not correctly directed IEEE
arithmetic. NaN payload choice from arithmetic is not a numerical contract.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
from native_test_toolchain import sbcl_path, cc_command, cxx_command


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='legacy-rounded-',dir=scratch))
    results,commands={},[]
    def check(label,ok,n=1):results[label]=dict(passed=n if ok else 0,failed=int(not ok),skipped=0,incomplete=0)
    def run(label,argv):
        p=subprocess.run(list(map(str,argv)),cwd=out,capture_output=True,timeout=240,
            env=dict(os.environ,GUILE_AUTO_COMPILE='0'))
        (out/(label+'.out')).write_bytes(p.stdout);(out/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(label=label,argv=list(map(str,argv)),exit=p.returncode));return p
    samples={32:[0,0x80000000,1,0x007fffff,0x00800000,0x3f800000,0x40000000,
                 0x3f800001,0x3f7ffffe,0x7f7fffff,0x7f800000,0xff800000,0x7fc00000],
             64:[0,0x8000000000000000,1,0xfffffffffffff,0x10000000000000,
                 0x3ff0000000000000,0x4000000000000000,0x3ff0000000000001,
                 0x3feffffffffffffe,0x7fefffffffffffff,0x7ff0000000000000,
                 0xfff0000000000000,0x7ff8000000000000]}
    rng=random.Random(43526)
    for w in (32,64):
        samples[w]+=[rng.getrandbits(w) for _ in range(24)]
        samples[w]+=[v^(1<<(w-1)) for v in samples[w][2:10]]
    body=['#include "foam_c.h"','#include <stdio.h>','#include <stdint.h>','#include <string.h>', 'int main(void){']
    for w,t,pre,fmt in [(32,'float','SFlo','%u'),(64,'double','DFlo','%llu')]:
        uint='uint32_t' if w==32 else 'uint64_t'
        cast='unsigned' if w==32 else 'unsigned long long'
        vals=','.join(('UINT32_C' if w==32 else 'UINT64_C')+'('+str(v)+')' for v in samples[w])
        body+=['{'+uint+' bits[]={'+vals+'}; size_t i; '+t+' a,b,c,r; '+uint+' result;',
               'for(i=0;i<sizeof bits/sizeof *bits;++i){memcpy(&a,bits+i,sizeof a);',
               'r=fi'+pre+'Next(a);memcpy(&result,&r,sizeof r);printf("N '+str(w)+' %zu '+fmt+'\\n",i,('+cast+')result);',
               'r=fi'+pre+'Prev(a);memcpy(&result,&r,sizeof r);printf("P '+str(w)+' %zu '+fmt+'\\n",i,('+cast+')result);',
               'memcpy(&b,bits+(i==7?8:(i+7)%(sizeof bits/sizeof *bits)),sizeof b);',
               'memcpy(&c,bits+(i==7?'+str(samples[w].index(samples[w][5]^(1<<(w-1))))+':(i+19)%(sizeof bits/sizeof *bits)),sizeof c);']
        for op in ['RPlus','RMinus','RTimes','RTimesPlus','RDivide']:
            args='a,b,c,d' if op=='RTimesPlus' else 'a,b,d'
            body+=['{int d;for(d=0;d<5;++d){r=fi'+pre+op+'('+args+');memcpy(&result,&r,sizeof r);printf("'+op+' '+str(w)+' %zu %d '+fmt+'\\n",i,d,('+cast+')result);}}']
        body+=['}}']
    body+=['return 0;}'];(out/'native.c').write_text('\n'.join(body)+'\n')
    p=run('native-compile',[*cc_command(),'-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','native.c','-o','native.o']);check('native/C99',p.returncode==0 and not p.stderr)
    p=run('native-link',[*cxx_command(),'native.o',root/'lib/libfoam.a','-lm','-o','native']);check('native/link',p.returncode==0 and not p.stderr)
    p=run('native-execute',[out/'native']);check('native/execute',p.returncode==0 and not p.stderr)
    native=p.stdout.decode().splitlines();scm=[];cl=[]
    # Compile the actual implementation with each optimization level. The
    # runtime archive supplies its other dependencies; the explicitly linked
    # implementation object supplies all floating helpers tested here.
    def equivalent_rows(left,right):
        if len(left)!=len(right):return False
        for x,y in zip(left,right):
            a,b=x.split(),y.split()
            if a[:-1]!=b[:-1]:return False
            w=int(a[1]);mask=(1<<(w-1))-1
            inf=0x7f800000 if w==32 else 0x7ff0000000000000
            ax,by=int(a[-1]),int(b[-1])
            if ax!=by and not ((ax&mask)>inf and (by&mask)>inf):return False
        return True
    for level in (0,1,2):
        label='implementation-O'+str(level);obj=out/(label+'.o');exe=out/label
        command=['bash','-c',
                 'source "$1"; cxxCmd -DFOAM_RTS -DNDEBUG "$2" -I"$3/aldor/src" -c "$3/aldor/src/foam_c.cpp" -o "$4"',
                 'floating-implementation',src/'build-fns.sh','-O'+str(level),src,obj]
        p=run(label+'-compile',command);check(label+'/compile',p.returncode==0 and not p.stderr)
        if p.returncode:continue
        p=run(label+'-link',[*cxx_command(),'native.o',obj,root/'lib/libfoam.a','-lm','-o',exe]);check(label+'/link',p.returncode==0 and not p.stderr)
        if p.returncode:continue
        p=run(label+'-execute',[exe]);check(label+'/execution',p.returncode==0 and not p.stderr and equivalent_rows(native,p.stdout.decode().splitlines()))
    for line in native:
        row=line.split();op,w,i=row[0],int(row[1]),int(row[2]);expected=int(row[-1]);pbits=23 if w==32 else 52
        pre='SFlo' if w==32 else 'DFlo';name=pre+dict(N='Next',P='Prev').get(op,op)
        args=[samples[w][i]]
        if op not in ('N','P'):args += [samples[w][8 if i==7 else (i+7)%len(samples[w])]]
        if op=='RTimesPlus':args += [samples[w][samples[w].index(samples[w][5]^(1<<(w-1))) if i==7 else (i+19)%len(samples[w])]]
        call='(|'+name+'| '+' '.join('(|FoamBitsFloat'+str(w)+'| '+str(v)+')' for v in args)+((' '+row[3]) if op not in ('N','P') else '')+')'
        inf=0x7f800000 if w==32 else 0x7ff0000000000000;sign=1<<(w-1)
        if (expected&(sign-1))>inf:
            cltest='(> (logand bits '+str(sign-1)+') '+str(inf)+')'
            scmtest=cltest
        else:cltest=scmtest='(= bits '+str(expected)+')'
        # A single result of the actual declared floating carrier is required.
        cl.append('(let* ((r (multiple-value-list '+call+')) (bits (|FoamFloat'+str(w)+'Bits| (car r)))) (check '+json.dumps(line.rsplit(' ',1)[0])+' (and (= (length r) 1) (typep (car r) \''+('single-float' if w==32 else 'double-float')+') '+cltest+')))')
        scm.append('(let* ((r (call-with-values (lambda () '+call+') list)) (bits (|FoamFloat'+str(w)+'Bits| (car r)))) (check '+json.dumps(line.rsplit(' ',1)[0])+' (and (= (length r) 1) (inexact? (car r)) '+scmtest+')))')
    # Side effects must survive macro lowering exactly once and in FOAM order.
    for pre,w in [('SFlo',32),('DFlo',64)]:
        for op in ['RPlus','RMinus','RTimes','RTimesPlus','RDivide']:
            vals=[1,2,3] if op=='RTimesPlus' else [1,2];vals+=[1]
            call='(|'+pre+op+'| '+' '.join('(effect '+str(i+1)+' '+str(v)+')' for i,v in enumerate(vals))+')'
            cl.append('(let ((effects nil)) (flet ((effect (n x) (push n effects) x)) '+call+' (check "order/'+pre+op+'" (equal (reverse effects) \''+str(tuple(range(1,len(vals)+1))).replace(',','').replace('(','(').replace(')',')')+'))))')
            scm.append('(let ((effects \'())) (define (effect n x) (set! effects (append effects (list n))) x) '+call+' (check "order/'+pre+op+'" (equal? effects \'('+' '.join(map(str,range(1,len(vals)+1)))+'))))')
    # Native anchors prevent a similarly wrong host/native comparison wrapper
    # from silently changing the authorized widening rule.
    anchors={line.rsplit(' ',1)[0]:int(line.rsplit(' ',1)[1]) for line in native}
    check('native/zero-up-is-subnormal',anchors.get('N 32 0')==1 and anchors.get('N 64 0')==1)
    check('native/power-predecessor-is-two-steps',anchors.get('P 32 6')==0x3ffffffe and anchors.get('P 64 6')==0x3ffffffffffffffe)
    # (1+2^-p)*(1-2^-p)-1 = -2^(-2*p), exactly. A rounded
    # intermediate product would lose this nonzero value before addition.
    check('native/RTimesPlus-retains-higher-precision-cancellation',
          anchors.get('RTimesPlus 32 7 1')==0xa8800000 and
          anchors.get('RTimesPlus 64 7 1')==0xb970000000000000)
    for host in ('SBCL','Guile'):
        exe=shutil.which('sbcl' if host=='SBCL' else 'guile')
        if not exe:
            required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_LISP' if host=='SBCL' else 'ALDOR_PRIMITIVE_REQUIRE_SCHEME')=='1'
            results[host+'/available']=dict(passed=0,failed=int(required),skipped=int(not required),incomplete=0);continue
        forms=cl if host=='SBCL' else scm
        if host=='SBCL':
            preamble='(in-package "FOAM-USER")\n(defun check (name ok) (unless ok (error "legacy R failed ~a" name)))\n'
            batches=['(defun batch'+str(i//30)+' ()\n'+'\n'.join(forms[i:i+30])+')' for i in range(0,len(forms),30)]
            calls='\n'.join('(batch'+str(i//30)+')' for i in range(0,len(forms),30))
        else:
            preamble='(define (check name ok) (unless ok (error "legacy R failed" name)))\n'
            batches=['(define (batch'+str(i//30)+')\n'+'\n'.join(forms[i:i+30])+')' for i in range(0,len(forms),30)]
            calls='\n'.join('(batch'+str(i//30)+')' for i in range(0,len(forms),30))
        fixture=out/('checks.lsp' if host=='SBCL' else 'checks.scm');fixture.write_text(preamble+'\n'.join(batches)+'\n'+calls+'\n'+('(format t "LEGACY R PASS~%")' if host=='SBCL' else '(display "LEGACY R PASS\\n")')+'\n')
        for mode in ('source','compiled'):
            if host=='SBCL':
                load='(load '+json.dumps(sbcl_path(fixture))+')' if mode=='source' else '(multiple-value-bind (path warnings failure) (compile-file '+json.dumps(sbcl_path(fixture))+' :output-file '+json.dumps(sbcl_path(out/'checks.fasl'))+' :verbose nil :print nil) (when (or warnings failure) (error "compile diagnostics")) (load path))'
                driver=out/(host+'-'+mode+'.lsp');driver.write_text('(load '+json.dumps(sbcl_path(root/'lib/foam_l.lsp'))+')\n'+load+'\n')
                argv=[exe,'--dynamic-space-size','4096','--noinform','--no-userinit','--no-sysinit','--script',sbcl_path(driver)]
            else:
                load='(load '+json.dumps(str(fixture))+')' if mode=='source' else '(load-compiled (compile-file '+json.dumps(str(fixture))+' #:env (current-module) #:output-file '+json.dumps(str(out/'checks.go'))+'))'
                driver=out/(host+'-'+mode+'.scm');driver.write_text('(use-modules (system base compile))\n(load '+json.dumps(str(root/'lib/foam_s.scm'))+')\n'+load+'\n')
                argv=[exe,'--no-auto-compile','-s',driver]
            p=run(host+'-'+mode,argv);check(host+'/'+mode,p.returncode==0 and not p.stderr and p.stdout==b'LEGACY R PASS\n',len(forms))
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')}
    data=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out),native_rows=len(native),
        runtime_sha256={name:hashlib.sha256((root/'lib'/name).read_bytes()).hexdigest() for name in ('foam_l.lsp','foam_l_primitives.lsp','foam_s.scm','foam_s_primitives.scm')})
    text=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Legacy rounded arithmetic: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
