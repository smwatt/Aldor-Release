#!/usr/bin/env python3
# foam-hosted-record-regression.py: Build 42 structural ordinary records;
# production macros, no record adapters.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build 42 structural ordinary records; production macros, no record adapters."""
import argparse
import json
import os
from pathlib import Path
from native_test_toolchain import sbcl_path
import re
import shutil
import subprocess
import sys
import tempfile


def contracts(host):
    lisp = host == 'SBCL'
    prefix = '(in-package "FOAM-USER")\n' if lisp else ''
    producer, consumer, body = prefix, prefix, prefix
    if lisp:
        body += '(defvar checked 0) (defun ck (x) (assert x) (incf checked))\n'
    else:
        body += '(define checked 0) (define (ck x) (unless x (error "record check")) (set! checked (+ checked 1)))\n'
    for n in (0, 1, 2, 3, 5):
        for which in ('P', 'C'):
            decl = '(|RecDDecl| '+which+str(n)+' '+ ' '.join(
                f'({which.lower()}{j} |SInt|)' for j in range(n))+')\n'
            if which == 'P':
                producer += decl
            else:
                consumer += decl
        producer += (f'(defun make{n} () (|RNew| P{n}))\n' if lisp else
                     f'(define (make{n}) (|RNew| P{n}))\n')
        consumer += (f'(defun consume{n} (word) (|UnboxRec| word))\n' if lisp else
                     f'(define (consume{n} word) (|UnboxRec| word))\n')
        read = '(and '+ ' '.join(f'(= (|RElt| C{n} ignored {j} r) {42+j})'
                                for j in range(n))+(' t)' if lisp else ' #t)')
        writes = ' '.join(f'(|SetRElt| C{n} ignored {j} r {77+j})'
                          for j in range(n))
        consumer += (f'(defun read{n} (r) {read})\n(defun write{n} (r) {writes} r)\n' if lisp else
                     f'(define (read{n} r) {read})\n(define (write{n} r) {writes} r)\n')
        rnew = f'(make{n})'
        shape = (f'(and (simple-vector-p r) (= (length r) {n}))' if lisp else
                 f'(and (vector? r) (= (vector-length r) {n}))') if n == 0 or n > 2 else (
                 '(consp r)' if lisp else '(pair? r)')
        eq = 'eq' if lisp else 'eq?'
        body += f'(let* ((r {rnew}) (box (|BoxRec| r)) (word box) (alias (consume{n} word)))\n'
        body += f'(ck {shape}) (ck ({eq} r alias)) (ck (|IsBoxRec| box)) '
        body += f'(ck (not (|IsBoxPair| box))) (ck (|PtrEQ| box (|BoxRec| r))) '
        body += f'(ck (|PtrNE| box (|BoxRec| {rnew})))\n'
        if n == 0:
            body += f'(ck (not ({eq} r (make0))))\n'
        for j in range(n):
            body += f'(ck (= (|RElt| C{n} ignored {j} alias) 0)) '
            body += f'(|SetRElt| C{n} ignored {j} alias {42+j}) '
            body += f'(ck (= (|RElt| P{n} ignored {j} r) {42+j}))\n'
        body += f'(ck (read{n} alias)) (write{n} alias)\n'
        for j in range(n):
            body += f'(ck (= (|RElt| P{n} ignored {j} r) {77+j}))\n'
        body += (f"(ck (null (find-class 'P{n} nil)))\n" if lisp else
                 f"(ck (not (module-defined? (current-module) 'foam-rec-P{n}-type)))\n")
        body += ')\n'
    # Place and RHS expressions must each execute once, in their existing order.
    if lisp:
        body += '''(let ((r (make1)) (places 0) (values 0))
  (|SetRElt| C1 ignored 0 (progn (incf places) r)
    (progn (ck (= places 1)) (incf values) 77))
  (ck (= places 1)) (ck (= values 1)) (ck (= (|RElt| P1 ignored 0 r) 77)))
(ck (not (|IsBoxRec| (|BoxPair| (|Pair_New| 0 0)))))
(let ((x (make3)) (y (make3)))
  (dolist (r (list x y)) (|SetRElt| P3 ignored 0 r 7)
    (|SetRElt| P3 ignored 1 r 5) (|SetRElt| P3 ignored 2 r 0))
  (ck (|PtrNE| x y)))
(ck (handler-case (progn (|UnboxRec| (|BoxPair| (|Pair_New| 0 0))) nil)
      (error (e) (search "7201" (princ-to-string e)))))
(ck (handler-case (progn (|BoxRec| 42) nil)
      (error (e) (search "7201" (princ-to-string e)))))
(ck (handler-case (progn (|BoxRec| (vector 1 2)) nil)
      (error (e) (search "7201" (princ-to-string e)))))
(format t "RECORD CHECKS ~D~%" checked)
'''
    else:
        body += '''(let ((r (make1)) (places 0) (values 0))
  (|SetRElt| C1 ignored 0 (begin (set! places (+ places 1)) r)
    (begin (ck (= places 1)) (set! values (+ values 1)) 77))
  (ck (= places 1)) (ck (= values 1)) (ck (= (|RElt| P1 ignored 0 r) 77)))
(ck (not (|IsBoxRec| (|BoxPair| (|Pair_New| 0 0)))))
(let ((x (make3)) (y (make3)))
  (for-each (lambda (r) (|SetRElt| P3 ignored 0 r 7)
    (|SetRElt| P3 ignored 1 r 5) (|SetRElt| P3 ignored 2 r 0)) (list x y))
  (ck (|PtrNE| x y)))
(ck (catch #t (lambda () (|UnboxRec| (|BoxPair| (|Pair_New| 0 0))) #f)
      (lambda args (string-contains (format #f "~s" args) "7201"))))
(ck (catch #t (lambda () (|BoxRec| 42) #f)
      (lambda args (string-contains (format #f "~s" args) "7201"))))
(ck (catch #t (lambda () (|BoxRec| (vector 1 2)) #f)
      (lambda args (string-contains (format #f "~s" args) "7201"))))
(format #t "RECORD CHECKS ~a~%" checked)
'''
    return producer, consumer, body


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='hosted-records-build42-', dir=scratch))
    results, commands = {}, []
    env = dict(os.environ, ALDORROOT=str(root), GUILE_AUTO_COMPILE='0',
               PYTHONDONTWRITEBYTECODE='1', ALDORARGS='', XDG_CACHE_HOME=str(out/'cache'))

    def check(name, okay, count=1):
        results[name] = dict(passed=count if okay else 0, failed=int(not okay), skipped=0)
        if not okay:
            print('FAIL '+name, flush=True)

    def run(name, argv, work):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, env=env, capture_output=True,
                               text=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired) as exc:
            p = subprocess.CompletedProcess(argv, 125, '', repr(exc))
        (work/(name+'.out')).write_text(p.stdout)
        (work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    for host, executable, ext, runtime in [('SBCL', 'sbcl', 'lsp', 'foam_l.lsp'),
                                          ('Guile', 'guile', 'scm', 'foam_s.scm')]:
        if not shutil.which(executable):
            required = env.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if host == 'SBCL' else 'SCHEME')) == '1'
            results[host+'/available'] = dict(passed=0, failed=int(required), skipped=int(not required))
            continue
        for compiled in (False, True):
            name = host+('/compiled' if compiled else '/source')
            work = out/host/('compiled' if compiled else 'source'); work.mkdir(parents=True)
            producer, consumer, body = contracts(host)
            (work/('producer.'+ext)).write_text(producer)
            (work/('consumer.'+ext)).write_text(consumer)
            filename = sbcl_path if host == 'SBCL' else str
            script = '(load '+json.dumps(filename(root/'lib'/runtime))+')\n'
            if host == 'Guile':
                script = '(use-modules (system base compile))\n'+script
            for module in ('producer', 'consumer'):
                if not compiled:
                    script += f'(load "{module}.{ext}")\n'
                elif host == 'SBCL':
                    script += f'(load (compile-file "{module}.{ext}"))\n'
                else:
                    script += f'(load-compiled (compile-file "{module}.{ext}" #:env (current-module) #:output-file "{module}.go"))\n'
            (work/('driver.'+ext)).write_text(script+body)
            argv = [executable, '--noinform', '--no-userinit', '--no-sysinit', '--script'] if host == 'SBCL' else [executable, '--no-auto-compile', '-s']
            p = run('contract', argv+['driver.'+ext], work)
            m = re.search(r'RECORD CHECKS (\d+)', p.stdout)
            check(name+'/layout-cross-module-Box-evaluation', p.returncode == 0 and bool(m),
                  int(m[1]) if m else 1)
    # Reuse the existing executable four-backend/C99/interpreter apparatus.
    child = out/'FOAM.json'
    env['ALDOR_PRIMITIVE_RESULT_FILE'] = str(child)
    p = run('FOAM', [sys.executable, src/'modernization/tests/foam-b41-0-regression.py',
                    root, src, '--case', 'record-structural'], out)
    check('FOAM/runner', p.returncode == 0 and child.exists())
    if child.exists():
        for key, value in json.loads(child.read_text())['results'].items():
            results['FOAM/'+key] = value
    counts = {k: sum(v[k] for v in results.values()) for k in ('passed', 'failed', 'skipped')}
    data = dict(step='Build42/hosted-records', results=results, counts=counts,
                commands=commands, artifact=str(out),
                scope='Structural ordinary records, separate host modules and actual generated FOAM; not full hosted-library bootstrap')
    encoded = json.dumps(data, indent=2)+'\n'; (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Hosted ordinary records:', counts, 'artifacts', out, flush=True)
    return int(bool(counts['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
