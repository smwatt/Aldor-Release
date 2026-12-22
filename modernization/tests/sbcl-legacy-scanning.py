#!/usr/bin/env python3
# sbcl-legacy-scanning.py: Native C99 and SBCL scanning: carriers,
# positions, malformed input and effects.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Native C99 and SBCL scanning: carriers, positions, malformed input and effects."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
from native_test_toolchain import sbcl_path, cc_command,cxx_command


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='sbcl-legacy-scanning-',dir=scratch))
    results,commands={},[]
    def check(name,ok,count=1):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,incomplete=0)
    def run(name,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=out,env=dict(os.environ,ALDORROOT=str(root),LC_ALL='C'),capture_output=True,text=True,timeout=180)
        (out/(name+'.out')).write_text(p.stdout);(out/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv,exit=p.returncode));return p
    p=run('native-compile',[*cc_command(),'-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c',src/'modernization/tests/guile-legacy-native.c','-o','native.o'])
    check('native-C99-compile',p.returncode==0 and not p.stderr)
    p=run('native-link',[*cxx_command(),'native.o',root/'lib/libfoam.a','-lm','-o','native'])
    check('native-link',p.returncode==0 and not p.stderr)
    p=run('native-execute',[out/'native']);check('native-execute',p.returncode==0 and not p.stderr)
    samples=['',' ','junk','  -junk','+12tail','-0','  00123rest','9'*38,'-'+'9'*38,'1.25tail','1e999','-1e-999','0x1.8p2tail','inf','nan','7\0ignored']
    values=[0.,0.,0.,0.,12.,-0.,123.,float('9'*38),-float('9'*38),1.25,math.inf,-0.,6.,math.inf,math.nan,7.]
    assertions=[]
    def string(text):return '(coerce (list '+' '.join('(code-char '+str(ord(c))+')' for c in text)+") 'string)"
    def add(name,expr):assertions.append('(check '+json.dumps(name)+' '+expr+')')
    for line in p.stdout.splitlines():
        row=line.split()
        if row[0] not in ('I','B','S','D'):continue
        kind,index,number,end=row[0],*map(int,row[1:])
        op=dict(I='ScanSInt',B='ScanBInt',S='ScanSFlo',D='ScanDFlo')[kind]
        if kind in ('S','D'):
            w=32 if kind=='S' else 64;x=values[index]
            expected=int.from_bytes(struct.pack('>f' if w==32 else '>d',x),'big')
            actual=struct.unpack('>f' if w==32 else '>d',number.to_bytes(w//8,'big'))[0]
            check(op+'/'+str(index)+'/independent-native-value',math.isnan(actual) if math.isnan(x) else number==expected)
            check(op+'/'+str(index)+'/independent-native-position',end==len(samples[index].split('\0')[0]))
        for offset in (0,2):
            call='(|'+op+'| '+string('x'*offset+samples[index])+' '+str(offset)+')'
            carrier="(typep (car r) '"+dict(I='|SInt|',B='integer',S='single-float',D='double-float')[kind]+')'
            comparison='(= (car r) '+str(number)+')'
            if kind in ('S','D'):
                w=32 if kind=='S' else 64
                comparison='(sb-ext:float-nan-p (car r))' if math.isnan(actual) else '(= (|FoamFloat'+str(w)+'Bits| (car r)) '+str(number)+')'
            expression='(let ((r (multiple-value-list '+call+'))) (and (= (length r) 2) '+carrier+' '+comparison+' (= (cadr r) '+str(end+offset)+')))'
            if kind=='I':
                expression='(if (<= most-negative-fixnum '+str(number)+' most-positive-fixnum) '+expression+' (rejected (lambda () '+call+') "hosted SInt range"))'
            add(op+'/'+str(index)+'/offset'+str(offset),expression)
    for line in p.stdout.splitlines():
        row=line.split()
        if row[0]!='P':continue
        _,bits,end,text=row
        add('FormatSFlo/'+bits,
            '(let* ((b (make-string 96 :initial-element #\\~)) '
            '(end (|FormatSFlo| (|FoamBitsFloat32| '+bits+') b 2))) '
            '(and (= end '+end+') (string= (subseq b 2 end) '+json.dumps(text)+') '
            '(char= (char b end) (code-char 0)) (char= (char b 0) #\\~) '
            '(char= (char b (1+ end)) #\\~)))')
    for op in ('ScanSInt','ScanBInt','ScanSFlo','ScanDFlo'):
        for offset in ('-1','4','1/2'):
            add(op+'/invalid-offset/'+offset,'(rejected (lambda () (|'+op+'| "12" '+offset+')) "invalid buffer or offset")')
        add(op+'/nonbyte','(rejected (lambda () (|'+op+'| (string (code-char 256)) 0)) "byte characters")')
        add(op+'/order-once','(let ((order nil)) (|'+op+'| (progn (push :buffer order) "12") (progn (push :offset order) 0)) (equal (reverse order) \'(:buffer :offset)))')
        expected=5 if op in ('ScanSInt','ScanBInt') else 9
        add(op+'/offset-after-NUL','(let ((r (multiple-value-list (|'+op+'| '+string('\0xx17junk')+' 3)))) (and (= (length r) 2) (= (car r) 17) (= (cadr r) '+str(expected)+')))')
    for op,typ in (('ArrToSFlo','single-float'),('ArrToDFlo','double-float')):
        add(op+'/single-typed-result','(let ((r (multiple-value-list (|'+op+'| '+string('123\0')+')))) (and (= (length r) 1) (typep (car r) \''+typ+') (= (car r) 123)))')
    header='''(in-package "FOAM")
(defvar *scan-checks* 0)
(defun check (name value) (unless value (error "scanning assertion ~a" name)) (incf *scan-checks*))
(defun rejected (thunk text)
 (handler-case (progn (funcall thunk) nil)
  (error (c) (format *scan-diagnostics* "~a~%" c) (search text (princ-to-string c)))))
'''
    # Declare before compiling the fixture; expected errors go to retained logs.
    header=header.replace('(defvar *scan-checks* 0)','(defvar *scan-checks* 0)\n(defvar *scan-diagnostics*)')
    (out/'checks.lsp').write_text(header+'\n'.join(assertions)+'\n(format t "SBCL scans ~d~%" *scan-checks*)\n')
    for mode in ('source','compiled'):
        text='(load '+json.dumps(sbcl_path(root/'lib/foam_l.lsp'))+')\n(in-package "FOAM")\n(defvar *scan-diagnostics*)\n'
        if mode=='compiled':
            text+='(multiple-value-bind (path warnings failure) (compile-file "checks.lsp" :output-file "checks.fasl" :verbose nil :print nil) (declare (ignore path)) (when (or warnings failure) (error "unexpected scan fixture compilation diagnostics")))\n'
        text+='(with-open-file (*scan-diagnostics* "'+mode+'-expected-errors.log" :direction :output :if-exists :supersede) (load "checks.'+('fasl' if mode=='compiled' else 'lsp')+'"))\n'
        (out/(mode+'.lsp')).write_text(text)
        p=run(mode,['sbcl','--dynamic-space-size','4096','--noinform','--no-userinit','--no-sysinit','--script',mode+'.lsp'])
        m=re.fullmatch(r'SBCL scans (\d+)\n',p.stdout)
        check(mode,p.returncode==0 and not p.stderr and m is not None and int(m[1])==len(assertions),int(m[1]) if m else 1)
    counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
    data=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out))
    text=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('SBCL legacy scanning: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
