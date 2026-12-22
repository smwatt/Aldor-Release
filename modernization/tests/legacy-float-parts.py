#!/usr/bin/env python3
# legacy-float-parts.py: Native fraction-word ABI, deterministic padding
# and actual hosted values.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Native fraction-word ABI, deterministic padding and actual hosted values.

Unlike numeric mantissas, these legacy operations transport raw fraction bytes
inside native Word carriers. Zero padding must not expose stack/caller storage.
"""
import argparse,json,os,random,shutil,subprocess,sys,tempfile
from pathlib import Path
from native_test_toolchain import sbcl_path, cc_command,cxx_command


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='legacy-float-parts-',dir=scratch))
    results={};commands=[]
    def check(name,ok,n=1):results[name]=dict(passed=n if ok else 0,failed=int(not ok),skipped=0,incomplete=0)
    def run(name,argv):
        argv=list(map(str,argv))
        try:p=subprocess.run(argv,cwd=out,capture_output=True,timeout=180,env=dict(os.environ,GUILE_AUTO_COMPILE='0'))
        except OSError as e:p=subprocess.CompletedProcess(argv,125,b'',str(e).encode())
        (out/(name+'.out')).write_bytes(p.stdout);(out/(name+'.err')).write_bytes(p.stderr);commands.append(dict(argv=argv,exit=p.returncode));return p
    samples={32:[0,0x80000000,1,0x007fffff,0x00800000,0x3f800000,0xc0600000,0x7f7fffff,0x7f800000,0xff800000,0x7fc01234],64:[0,0x8000000000000000,1,0xfffffffffffff,0x10000000000000,0x3ff0000000000000,0xc00c000000000000,0x7fefffffffffffff,0x7ff0000000000000,0xfff0000000000000,0x7ff8000000001234]}
    rng=random.Random(43527)
    for w in (32,64):
        for _ in range(24):
            bits=rng.getrandbits(w);p=23 if w==32 else 52
            if (bits>>p)&((1<<(w-p-1))-1)==((1<<(w-p-1))-1):bits|=1<<(p-1)
            samples[w].append(bits)
    body=['#include "foam_c.h"','#include <stdint.h>','#include <string.h>','#include <stdio.h>', 'int main(void){printf("W %zu\\n",sizeof(FiWord));']
    for w,pre,t in [(32,'SFlo','float'),(64,'DFlo','double')]:
        for bits in samples[w]:
            body+=['{'+('uint32_t' if w==32 else 'uint64_t')+' raw='+('UINT32_C' if w==32 else 'UINT64_C')+'('+str(bits)+'),again; '+t+' x,y;FiBool s;FiSInt e;FiWord hi=(FiWord)-1,lo=0;memcpy(&x,&raw,sizeof x);']
            if w==32:body+=['fiSFloDissemble(x,&s,&e,&hi);y=fiSFloAssemble(s,e,hi);']
            else:body+=['fiDFloDissemble(x,&s,&e,&hi,&lo);y=fiDFloAssemble(s,e,hi,lo);']
            body+=['memcpy(&again,&y,sizeof y);printf("'+str(w)+' '+str(bits)+' %d %ld %llu %llu %llu\\n",(int)s,e,(unsigned long long)hi,(unsigned long long)lo,(unsigned long long)again);}']
    body+=['return 0;}'];(out/'native.c').write_text('\n'.join(body)+'\n')
    p=run('native-compile',[*cc_command(),'-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','native.c','-o','native.o']);check('native/C99',p.returncode==0 and not p.stderr)
    p=run('native-link',[*cxx_command(),'native.o',root/'lib/libfoam.a','-lm','-o','native']);check('native/link',p.returncode==0 and not p.stderr)
    p=run('native-execute',[out/'native']);check('native/execute',p.returncode==0 and not p.stderr)
    rows=p.stdout.decode().splitlines();word_bytes=int(rows[0].split()[1]) if rows else 0
    cl=[];scm=[]
    for row in rows[1:]:
        w,bits,sign,exp,hi,lo,again=map(int,row.split());p=23 if w==32 else 52;bias=127 if w==32 else 1023
        fraction=(bits&((1<<p)-1))<<(w-p)
        raw=fraction.to_bytes(w//8,'big')+bytes(2*word_bytes)
        expected_words=[int.from_bytes(raw[j*word_bytes:(j+1)*word_bytes],sys.byteorder) for j in range(1 if w==32 else 2)]
        check('native/parts/'+str(w)+'/'+str(bits),sign==(bits>>(w-1)) and exp==((bits>>p)&((1<<(w-p-1))-1))-bias and [hi,*([lo] if w==64 else [])]==expected_words and again==bits)
        pre='SFlo' if w==32 else 'DFlo';value='(|FoamBitsFloat'+str(w)+'| '+str(bits)+')';want=[str(exp),str(hi)]+([str(lo)] if w==64 else [])
        cl.append('(let* ((r (multiple-value-list (|'+pre+'Dissemble| '+value+')))) (check (and (= (length r) '+str(len(want)+1)+') (eq (car r) '+('t' if sign else 'nil')+') (equal (cdr r) \'('+' '.join(want)+')) (= (|FoamFloat'+str(w)+'Bits| (apply #\'|'+pre+'Assemble| r)) '+str(bits)+'))))')
        scm.append('(let ((r (call-with-values (lambda () (|'+pre+'Dissemble| '+value+')) list))) (check (and (= (length r) '+str(len(want)+1)+') (eq? (car r) '+('#t' if sign else '#f')+') (equal? (cdr r) \'('+' '.join(want)+')) (= (|FoamFloat'+str(w)+'Bits| (apply |'+pre+'Assemble| r)) '+str(bits)+'))))')
    # Assemble reads its three/four operands once, in FOAM order.
    for pre,w in [('SFlo',32),('DFlo',64)]:
        vals=['nil','1','0']+(['0'] if w==64 else [])
        expr='(|'+pre+'Assemble| '+' '.join('(effect '+str(i+1)+' '+v+')' for i,v in enumerate(vals))+')'
        order='('+' '.join(map(str,range(1,len(vals)+1)))+')'
        cl.append('(let ((effects nil)) (flet ((effect (n x) (push n effects) x)) '+expr+' (check (equal (reverse effects) \''+order+'))))')
        scm.append('(let ((effects \'())) (define (effect n x) (set! effects (append effects (list n))) x) '+expr.replace(' nil)',' #f)')+' (check (equal? effects \''+order+')))')
    for host in ('SBCL','Guile'):
        exe=shutil.which('sbcl' if host=='SBCL' else 'guile')
        if not exe:
            needed=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_LISP' if host=='SBCL' else 'ALDOR_PRIMITIVE_REQUIRE_SCHEME')=='1';results[host+'/available']=dict(passed=0,failed=int(needed),skipped=int(not needed),incomplete=0);continue
        forms=cl if host=='SBCL' else scm;count=len(forms)
        fixture=out/('checks.lsp' if host=='SBCL' else 'checks.scm')
        preamble='(in-package "FOAM-USER")\n(defvar *count* 0)\n(defun check (ok) (unless ok (error "float parts ~d" *count*)) (incf *count*))\n' if host=='SBCL' else '(define count 0)\n(define (check ok) (unless ok (error "float parts" count)) (set! count (+ count 1)))\n'
        trailer='(format t "FLOAT PARTS ~D~%" *count*)' if host=='SBCL' else '(format #t "FLOAT PARTS ~a~%" count)'
        fixture.write_text(preamble+'\n'.join(forms)+'\n'+trailer+'\n')
        for mode in ('source','compiled'):
            if host=='SBCL':
                load='(load '+json.dumps(sbcl_path(fixture))+')' if mode=='source' else '(multiple-value-bind (file warnings failure) (compile-file '+json.dumps(sbcl_path(fixture))+' :output-file '+json.dumps(sbcl_path(out/'checks.fasl'))+' :verbose nil :print nil) (when (or warnings failure) (error "parts compiler diagnostics")) (load file))'
                driver=out/(mode+'.lsp');driver.write_text('(load '+json.dumps(sbcl_path(root/'lib/foam_l.lsp'))+')\n'+load+'\n');argv=[exe,'--dynamic-space-size','4096','--noinform','--no-userinit','--no-sysinit','--script',sbcl_path(driver)]
            else:
                load='(load '+json.dumps(str(fixture))+')' if mode=='source' else '(load-compiled (compile-file '+json.dumps(str(fixture))+' #:env (current-module) #:output-file '+json.dumps(str(out/'checks.go'))+'))'
                driver=out/(mode+'.scm');driver.write_text('(use-modules (system base compile))\n(load '+json.dumps(str(root/'lib/foam_s.scm'))+')\n'+load+'\n');argv=[exe,'--no-auto-compile','-s',driver]
            p=run(host+'-'+mode,argv);check(host+'/'+mode,p.returncode==0 and not p.stderr and p.stdout==('FLOAT PARTS '+str(count)+'\n').encode(),count)
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')};payload=dict(results=results,counts=counts,commands=commands,word_bytes=word_bytes,byteorder=sys.byteorder,artifact_dir=str(out));text=json.dumps(payload,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Legacy float parts: '+str(counts)+'; artifacts: '+str(out));return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
