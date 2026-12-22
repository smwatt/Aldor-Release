#!/usr/bin/env python3
# sbcl-pointer-transports.py: Only genuine foreign addresses cross hosted
# SInt; protected objects reject.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Only genuine foreign addresses cross hosted SInt; protected objects reject."""
import argparse,json,os,shutil,subprocess,tempfile
from pathlib import Path
from native_test_toolchain import sbcl_path, cc_command,cxx_command


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='sbcl-pointer-transports-',dir=scratch))
    results={};commands=[]
    def check(name,ok,n=1):results[name]=dict(passed=n if ok else 0,failed=int(not ok),skipped=0,incomplete=0)
    def run(name,argv):
        p=subprocess.run(list(map(str,argv)),cwd=out,capture_output=True,timeout=120);(out/(name+'.out')).write_bytes(p.stdout);(out/(name+'.err')).write_bytes(p.stderr);commands.append(dict(argv=list(map(str,argv)),exit=p.returncode));return p
    (out/'native.c').write_text('''#include "foam_c.h"
#include <stdlib.h>
#include <stdio.h>
int main(void){FiPtr p=malloc(32);if(!p)return 2;if(fiPtrToSInt(fiPtrNil)!=0||!fiPtrIsNil(fiSIntToPtr(0)))return 3;if(fiSIntToPtr(fiPtrToSInt(p))!=p)return 4;free(p);if(fiPlatformRTE()!=1)return 5;printf("%lu\\n",(unsigned long)fiPlatformOS());return 0;}
''')
    p=run('native-compile',[*cc_command(),'-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','native.c','-o','native.o']);check('native/C99',p.returncode==0 and not p.stderr)
    p=run('native-link',[*cxx_command(),'native.o',root/'lib/libfoam.a','-lm','-o','native']);check('native/link',p.returncode==0 and not p.stderr)
    p=run('native-execute',[out/'native']);check('native/execute',p.returncode==0 and p.stdout.strip().isdigit() and not p.stderr)
    native_os=int(p.stdout.strip()) if p.stdout.strip().isdigit() else -1
    body='''(in-package "FOAM-USER")
(defvar *pointer-check-count* 0)
(defun check (okay) (unless okay (error "pointer transport contract")) (incf *pointer-check-count*))
(check (= (|PtrToSInt| nil) 0))
(check (null (|SIntToPtr| 0)))
(check (|PtrIsNil| (sb-sys:int-sap 0)))
(check (|PtrEQ| nil (sb-sys:int-sap 0)))
(check (|PtrEQ| (|SIntToPtr| -1) (sb-sys:int-sap #xffffffffffffffff)))
(check (= (|PtrToSInt| (|SIntToPtr| -1)) -1))
(let* ((storage (sb-alien:make-alien sb-alien:unsigned-char 32))
       (pointer (sb-alien:alien-sap storage)))
 (unwind-protect
  (let* ((address (|PtrToSInt| pointer)) (copy (|SIntToPtr| address)))
   (setf (sb-sys:sap-ref-8 pointer 0) 42)
   (sb-ext:gc :full t)
   (check (|PtrEQ| pointer copy))
   (check (= (sb-sys:sap-ref-8 copy 0) 42))
   (check (not (|PtrIsNil| copy))))
  (sb-alien:free-alien storage)))
(dolist (value (list (vector 1 2) (list 1 2) "protected" (lambda () 42)))
 (check (handler-case (progn (|PtrToSInt| value) nil)
  (error (e) (search "protected hosted object" (princ-to-string e))))))
(check (handler-case (progn (|PtrToSInt| (sb-sys:int-sap (1+ most-positive-fixnum))) nil)
 (error (e) (search "outside hosted SInt range" (princ-to-string e)))))
(check (handler-case (progn (|SIntToPtr| (1+ most-positive-fixnum)) nil)
 (error (e) (search "outside hosted SInt range" (princ-to-string e)))))
(let ((calls 0))
 (check (= (|PtrToSInt| (progn (incf calls) nil)) 0))
 (check (|PtrIsNil| (|SIntToPtr| (progn (incf calls) 0))))
 (check (= calls 2)))
(check (= (|PlatformRTE|) 2))
(check (= (|PlatformOS|) NATIVE_OS))
(format t "POINTER PASS ~D~%" *pointer-check-count*)
'''
    body=body.replace('NATIVE_OS',str(native_os))
    fixture=out/'checks.lsp';fixture.write_text(body)
    if shutil.which('sbcl'):
        for mode in ('source','compiled'):
            load='(load '+json.dumps(sbcl_path(fixture))+')' if mode=='source' else '(multiple-value-bind (file warnings failure) (compile-file '+json.dumps(sbcl_path(fixture))+' :output-file '+json.dumps(sbcl_path(out/'checks.fasl'))+' :verbose nil :print nil) (when (or warnings failure) (error "pointer compile diagnostics")) (load file))'
            driver=out/(mode+'.lsp');driver.write_text('(load '+json.dumps(sbcl_path(root/'lib/foam_l.lsp'))+')\n'+load+'\n')
            p=run(mode,['sbcl','--dynamic-space-size','4096','--noinform','--no-userinit','--no-sysinit','--script',sbcl_path(driver)]);check('SBCL/'+mode,p.returncode==0 and not p.stderr and p.stdout==b'POINTER PASS 20\n',20)
    else:
        required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_LISP')=='1';results['SBCL/available']=dict(passed=0,failed=int(required),skipped=int(not required),incomplete=0)
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')};payload=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out));text=json.dumps(payload,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('SBCL pointers: '+str(counts)+'; artifacts: '+str(out));return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
