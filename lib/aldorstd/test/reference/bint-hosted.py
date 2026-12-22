"""Narrow native-host BInt semantics using unmodified production runtimes.

No runtime installation/testout directory, auto compilation or user init writes.
"""
from pathlib import Path
import importlib.util,json,shutil
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('bint_build',base/'bench/bint-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
w=base/'build/L1.10-hosted';w.mkdir(exist_ok=True);runtime=base.parent/'distro/aldor/lib/libfoam'
cl='''(load "RUNTIME/foam_l.lsp")
(in-package "FOAM-USER")
(let ((checks 0))
 (flet ((ck (b) (assert b) (incf checks)))
  (ck (= (FOAM:|BIntLength| 0) 0))
  (ck (FOAM:|BIntBit| -13 6))
  (ck (= (FOAM:|BIntShiftDn| -13 2) -4))
  (ck (= (FOAM:|BIntShiftUp| -13 -2) -4))
  (multiple-value-bind (q r) (FOAM:|BIntDivide| -7 -3) (ck (= q 2)) (ck (= r -1)))
  (ck (= (FOAM:|BIntMod| -7 -3) 2))
  (ck (= (FOAM:|BIntPowerMod| 7 0 1) 0))
  (ck (handler-case (progn (FOAM:|BIntShiftRem| -13 3) nil) (error () t)))
  (ck (handler-case (progn (FOAM:|BIntSIPower| 2 -1) nil) (error () t)))
  (ck (handler-case (progn (FOAM:|BIntQuo| 7 0) nil) (error () t)))
  (format t "PASS hosted Common Lisp BInt: ~D checks~%" checks)))
'''.replace('RUNTIME',str(runtime))
scm='''(load "RUNTIME/foam_s.scm")
(load "RUNTIME/foam_s_primitives.scm")
(define checks 0)
(define (ck b) (if (not b) (error "BInt semantic assertion")) (set! checks (+ checks 1)))
(ck (= (|BIntLength| 0) 0))
(ck (|BIntBit| -13 6))
(ck (= (|BIntShiftDn| -13 2) -4))
(ck (= (|BIntShiftUp| -13 -2) -4))
(call-with-values (lambda () (|BIntDivide| -7 -3)) (lambda (q r) (ck (= q 2)) (ck (= r -1))))
(ck (= (|BIntMod| -7 -3) 2))
(ck (= (|BIntPowerMod| 7 0 1) 0))
(ck (catch #t (lambda () (|BIntShiftRem| -13 3) #f) (lambda args #t)))
(ck (catch #t (lambda () (|BIntSIPower| 2 -1) #f) (lambda args #t)))
(ck (catch #t (lambda () (|BIntQuo| 7 0) #f) (lambda args #t)))
(format #t "PASS hosted Guile BInt: ~a checks~%" checks)
'''.replace('RUNTIME',str(runtime))
(w/'probe.lsp').write_text(cl);(w/'probe.scm').write_text(scm)
rows=[]
for name,cmd in [('SBCL',['sbcl','--noinform','--no-userinit','--no-sysinit','--script',w/'probe.lsp']),('Guile',['guile','--no-auto-compile','-s',w/'probe.scm'])]:
 if not shutil.which(cmd[0]):rows.append(dict(runtime=name,status='SKIP unavailable'));print('SKIP',name);continue
 p=b.run(w,name,cmd,required=False);ok=p.returncode==0 and'PASS hosted'in p.stdout
 rows.append(dict(runtime=name,status='PASS'if ok else'FAIL',stdout=p.stdout,stderr=p.stderr,exit=p.returncode));print(name,p.returncode,p.stdout[-500:],p.stderr[-500:],flush=True)
(w/'results.json').write_text(json.dumps(rows,indent=2)+'\n');assert all(r['status']!='FAIL'for r in rows)
