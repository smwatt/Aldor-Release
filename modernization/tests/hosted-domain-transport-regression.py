#!/usr/bin/env python3
# hosted-domain-transport-regression.py: Native-checked Word truth,
# external levels and directly required DFlo IO.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Native-checked Word truth, external levels and directly required DFlo IO."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from native_test_toolchain import sbcl_path, cc_command, cxx_command


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    args = ap.parse_args()
    root = args.build_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='hosted-domain-transport-', dir=scratch))
    results, commands = {}, []

    def check(name, okay, reason=''):
        results[name] = dict(passed=int(okay), failed=int(not okay), skipped=0, incomplete=0, reason=reason)

    def run(label, argv):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=out, capture_output=True, timeout=120,
                           env=dict(os.environ, GUILE_AUTO_COMPILE='0', LC_ALL='C'))
        (out/(label+'.stdout')).write_bytes(p.stdout)
        (out/(label+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(out), exit=p.returncode))
        return p

    bits = [0, 1 << 63, 1, (1 << 63) | 1, 0x0010000000000000, 0x7fefffffffffffff,
            0x3fb999999999999a, 0xbfb999999999999a, 0x3ff0000000000000,
            0x3ff0000000000001, 0x7ff0000000000000, 0xfff0000000000000,
            0x7ff8000000000001, 0xfff8000000000001]
    # Fixed seed, finite binary64 values across both signs and all exponents.
    state = 0x43_4a_2026
    for _ in range(256):
        state = (state * 6364136223846793005 + 1442695040888963407) & ((1 << 64)-1)
        if ((state >> 52) & 2047) != 2047:
            bits.append(state)
    (out/'native.c').write_text('#include "foam_c.h"\n#include <stdint.h>\n#include <stdio.h>\n#include <string.h>\n'
        'int main(void){const uint64_t bits[]={'+','.join('UINT64_C('+str(b)+')' for b in bits)+'};\n'
        'for(unsigned j=0;j<sizeof(bits)/sizeof(bits[0]);++j){double value;char buffer[512];'
        'memcpy(&value,&bits[j],sizeof value);memset(buffer,126,sizeof buffer);buffer[511]=0;'
        'FiSInt end=fiFormatDFlo(value,(FiArr)buffer,2);'
        'if(end<2||end>=511||buffer[end]!=0||buffer[end+1]!=126||buffer[0]!=126||buffer[1]!=126)return 1;'
        'printf("%u %ld %s\\n",j,(long)end,buffer+2);'
        'if(fiFormatDFlo(value,(FiArr)buffer,2)!=end||buffer[end]!=0||buffer[end+1]!=126)return 2;'
        '}return 0;}\n')
    p = run('native-compile', [*cc_command(), '-std=c99', '-pedantic-errors', '-I'+str(root/'include'),
                             '-c', 'native.c', '-o', 'native.o'])
    check('native/compile', p.returncode == 0 and not p.stderr)
    p = run('native-link', [*cxx_command(), 'native.o', root/'lib/libfoam.a', '-lm', '-o', 'native'])
    check('native/link', p.returncode == 0 and not p.stderr)
    p = run('native-execute', [out/'native'])
    native = []
    for line in p.stdout.decode().splitlines():
        index, end, text = line.split(' ', 2)
        native.append((bits[int(index)], int(end), text))
    check('native/execution', p.returncode == 0 and not p.stderr and len(native) == len(bits))
    cl_cases = '('+' '.join('('+str(b)+' '+str(end)+' '+json.dumps(text)+')' for b, end, text in native)+')'
    cl = r'''(in-package "FOAM-USER")
(defun probe-check (name condition)
  (unless condition (error "transport contract failed: ~a" name))
  (format t "CHECK ~a PASS~%" name))
(probe-check "word-zero" (and (zerop 0) (zerop nil) (not (zerop 1)) (not (zerop 2))
                            (not (zerop t)) (not (zerop (vector 0)))))
(defun numeric-probe (value) (|SIntPlus| value 1))
(probe-check "numeric-check-retained" (handler-case (progn (numeric-probe nil) nil)
 (type-error (condition) (format t "EXPECTED: ~a~%" condition) t)))
(|DDecl| LevelOwner (left |SInt|))
(|DDecl| LevelCopy (right |SInt|))
(|DDecl| LevelWrong (right |DFlo|))
(let ((object (funcall (symbol-function 'make-LevelOwner))) (writes 0) (reads 0))
  (|SetEElt| LevelOwner-left 0 object 19)
  (|SetEElt| LevelCopy-right 0 (progn (incf writes) object)
    (+ (|EElt| LevelCopy-right 0 (progn (incf reads) object)) 23))
  (probe-check "external-alias-once" (and (= (LevelOwner-left object) 42) (= writes 1) (= reads 1)))
  (probe-check "incompatible-layout-rejected"
    (handler-case (progn (|EElt| LevelWrong-right 0 object) nil)
      (error (condition) (format t "EXPECTED: ~a~%" condition)
        (search "Incompatible FOAM external environment" (princ-to-string condition)))))
  (probe-check "ordinary-lexical-check-retained"
    (handler-case (progn (|Lex| LevelCopy-right 0 object) nil)
      (type-error (condition) (format t "EXPECTED: ~a~%" condition) t))))
(loop for row in 'CL_CASES for index from 0 do
  (destructuring-bind (bits expected-end expected-text) row
    (let* ((value (|FoamBitsFloat64| bits)) (buffer (make-string 512 :initial-element #\~))
           (end (|FormatDFlo| value buffer 2)))
      (probe-check (format nil "dfloat-~d" index)
        (and (= end expected-end) (string= (subseq buffer 2 end) expected-text)
             (char= (char buffer end) (code-char 0)) (char= (char buffer (1+ end)) #\~)
             (string= (subseq buffer 0 2) "~~")
             (= (|FormatDFlo| value buffer 2) end))))))
(probe-check "format-bounds" (handler-case
  (progn (|FormatDFlo| 123.0d0 (make-string 3 :initial-element #\~) 0) nil)
  (error (condition) (format t "EXPECTED: ~a~%" condition)
    (search "array given is not big enough" (princ-to-string condition)))))
(let ((buffer (make-string 20 :initial-element #\~)))
  (setf (char buffer 5) (code-char 0))
  (probe-check "embedded-capacity" (handler-case
    (progn (|FormatDFlo| 1234.0d0 buffer 2) nil)
    (error (condition) (format t "EXPECTED: ~a~%" condition)
      (and (search "array given is not big enough" (princ-to-string condition))
           (string= (subseq buffer 0 5) "~~~~~"))))))
(let ((*print-base* 16))
  (probe-check "format-independent-of-printer-base" (string= (foam::foam-format-dfloat 0.1d0) "0.10000000000000001")))
'''.replace('CL_CASES', cl_cases)
    # Exact ordered carrier layout of the original imported Mandelbrot level:
    # eight Word slots, Clos/Word/Clos, five Word/Clos slots, eight Bool slots.
    # Keep this 24-field regression cheap independently of the 600x600 program.
    carriers=['Word']*8+['Clos','Word','Clos']+['Word']*4+['Clos']+['Bool']*8
    wide='(in-package "FOAM-USER")\n'
    for name in ('WideOwner24','WideCopy24'):
        wide+='(|DDecl| '+name+' '+' '.join(f'(v{i} |{t}|)' for i,t in enumerate(carriers))+')\n'
    wide+=r'''(let ((object (funcall (symbol-function 'make-WideOwner24)))
      (closure (|Clos| nil (lambda (env) (declare (ignore env)) (values)))))
  (|SetEElt| WideCopy24-v15 15 object closure)
  (|SetEElt| WideCopy24-v23 23 object t)
  (assert (eq (|EElt| WideCopy24-v15 15 object) closure))
  (assert (eq (|EElt| WideCopy24-v23 23 object) t)))
(format t "WIDE EXTERNAL LEVEL PASS~%")
'''
    (out/'wide-level.lsp').write_text(wide)
    (out/'probes.lsp').write_text(cl)

    scm_cases = '('+' '.join('('+str(b)+' '+str(end)+' '+json.dumps(text)+')' for b, end, text in native)+')'
    scm = r'''(define (probe-check name condition)
 (unless condition (error "transport contract failed" name))
 (display "CHECK ") (display name) (display " PASS\n"))
(probe-check "word-zero" (and (zerop 0) (zerop #f) (zerop nil)
 (not (zerop 1)) (not (zerop 2)) (not (zerop #t)) (not (zerop (vector 0)))))
(probe-check "numeric-check-retained" (catch #t
 (lambda () (|SIntPlus| nil 1) #f)
 (lambda (key . rest) (display "EXPECTED: ") (write (cons key rest)) (newline) #t)))
(let loop ((rows 'SCM_CASES) (index 0))
 (unless (null? rows)
  (let* ((row (car rows)) (value (|FoamBitsFloat64| (car row)))
         (buffer (make-string 512 #\~)) (end (|FormatDFlo| value buffer 2)))
   (probe-check (string-append "dfloat-" (number->string index))
    (and (= end (cadr row)) (equal? (substring buffer 2 end) (caddr row))
         (char=? (string-ref buffer end) (integer->char 0))
         (char=? (string-ref buffer (+ end 1)) #\~) (equal? (substring buffer 0 2) "~~")
         (= (|FormatDFlo| value buffer 2) end))))
  (loop (cdr rows) (+ index 1))))
(probe-check "format-bounds" (catch #t
 (lambda () (|FormatDFlo| 123.0 (make-string 3 #\~) 0) #f)
 (lambda (key . rest) (display "EXPECTED: ") (write rest) (newline)
  (string-contains (format #f "~s" rest) "array given is not big enough"))))
(let ((buffer (make-string 20 #\~)))
 (string-set! buffer 5 (integer->char 0))
 (probe-check "embedded-capacity" (catch #t
  (lambda () (|FormatDFlo| 1234.0 buffer 2) #f)
  (lambda (key . rest) (display "EXPECTED: ") (write rest) (newline)
   (and (string-contains (format #f "~s" rest) "array given is not big enough")
        (equal? (substring buffer 0 5) "~~~~~"))))))
'''.replace('SCM_CASES', scm_cases)
    (out/'probes.scm').write_text(scm)
    for host, binary, runtime, file in [('SBCL', 'sbcl', 'foam_l.lsp', 'probes.lsp'),
                                        ('Guile', 'guile', 'foam_s.scm', 'probes.scm')]:
        if not shutil.which(binary):
            required = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if host == 'SBCL' else 'SCHEME')) == '1'
            results[host+'/available'] = dict(passed=0, failed=int(required), skipped=int(not required), incomplete=0)
            continue
        argv = [binary, '--noinform', '--no-userinit', '--no-sysinit', '--script', 'driver.lsp'] if host == 'SBCL' else [
            binary, '--no-auto-compile', '-l', root/'lib'/runtime, '-s', file]
        if host == 'SBCL':
            (out/'driver.lsp').write_text('(load '+json.dumps(sbcl_path(root/'lib'/runtime))+')\n(load "probes.lsp")\n')
        p = run(host, argv)
        if host=='SBCL':
            for mode in ('source','compiled'):
                load='(load "wide-level.lsp")' if mode=='source' else '(multiple-value-bind (file warnings failed) (compile-file "wide-level.lsp") (when (or warnings failed) (error "wide level compilation diagnostics")) (load file))'
                (out/'wide-driver.lsp').write_text('(load '+json.dumps(sbcl_path(root/'lib'/runtime))+')\n'+load+'\n')
                wide_result=run('SBCL-wide-'+mode,[binary,'--dynamic-space-size','4096','--noinform','--no-userinit','--no-sysinit','--script','wide-driver.lsp'])
                check('SBCL/24-field-external-level/'+mode,wide_result.returncode==0 and b'WIDE EXTERNAL LEVEL PASS' in wide_result.stdout and not wide_result.stderr)
        for line in p.stdout.decode('utf8', 'backslashreplace').splitlines():
            if line.startswith('CHECK ') and line.endswith(' PASS'):
                check(host+'/'+line[6:-5], True)
        check(host+'/quiet-execution', p.returncode == 0 and not p.stderr,
              (p.stdout+p.stderr).decode('utf8', 'backslashreplace')[-1000:])
    counts = {k: sum(v[k] for v in results.values()) for k in ('passed', 'failed', 'skipped', 'incomplete')}
    data = dict(results=results, counts=counts, native_binary64_cases=len(native), commands=commands, artifact_dir=str(out))
    text = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Hosted domain transport: '+str(counts)+' artifacts '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__ == '__main__':
    raise SystemExit(main())
