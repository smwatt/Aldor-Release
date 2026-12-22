#!/usr/bin/env python3
# hosted-record-benchmarks.py: Generate independent paired record-storage
# experiments, not a Scheme port.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Generate independent paired record-storage experiments, not a Scheme port.

Host compilation is outside timed loops. Callbacks select a whole workload once;
getters/setters/constructors inside loops are statically selected expressions.
Allocation statistics are bytes, never asserted to be allocation-request counts.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import time
import resource

SHAPES = {
    'empty': [], 'one': ['i32'], 'int32': ['i32', 'i32'],
    'int64': ['i64', 'i64'], 'float32': ['f32', 'f32'],
    'float64': ['f64', 'f64'], 'numeric': ['i64', 'f64'],
    'reference': ['ref', 'f64'], 'large': ['i64', 'f64', 'ref', 'i32', 'f32'],
}
TAGS = dict(i32='view:Int32', i64='view:Int64', f32='view:Flo32', f64='view:Flo64', ref='foam:Rec')


def generated_sbcl_loop(root, out, repeats, iterations):
    """Actual compiler-generated callee, independently loaded mode artifacts."""
    base = out/'generated-loop'; base.mkdir(exist_ok=True)
    fixture = Path(__file__).with_name('foam-hosted-typed-record-loop.fm')
    commands, rows = [], {'structural': [], 'typed': []}
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='')
    for mode in rows:
        work = base/mode; work.mkdir(exist_ok=True); shutil.copyfile(fixture, work/'smoke.fm')
        argv = [str(root/'bin/aldor'), '-Q3', '-Qno-inline', '-Scommon', '-Srecords='+mode,
                '-Flsp=smoke.lsp', '-Ffm=optimized.fm', 'smoke.fm']
        p = subprocess.run(argv, cwd=work, env=env, text=True, capture_output=True, timeout=60)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        (work/'generate.out').write_text(p.stdout); (work/'generate.err').write_text(p.stderr)
        runtime = f'(load {json.dumps(str(root/"lib/foam_l.lsp"))})\n'
        (work/'compile.lsp').write_text(runtime+'(compile-file "smoke.lsp")\n')
        argv = ['sbcl', '--noinform', '--no-userinit', '--no-sysinit', '--script', 'compile.lsp']
        p = subprocess.run(argv, cwd=work, text=True, capture_output=True, timeout=60)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        (work/'compile.out').write_text(p.stdout); (work/'compile.err').write_text(p.stderr)
        new, setop = ('TypedRNew', 'TypedSetRElt') if mode == 'typed' else ('RNew', 'SetRElt')
        code = runtime+f'''(load "smoke.fasl") (in-package "FOAM-USER")
(let ((r (|{new}| |Struct-smoke-5|)))
 (|{setop}| |Struct-smoke-5| y 1 r 2.0d0)
 (|C1-smoke-update| r 1000 nil)
 (|{setop}| |Struct-smoke-5| x 0 r 0.0d0)
 (sb-ext:gc :full t)
 (let ((b (sb-ext:get-bytes-consed)) (t0 (get-internal-run-time)))
  (let ((answer (|C1-smoke-update| r {iterations} nil)))
   (assert (= answer (* 2.0d0 {iterations})))
   (format t "ACTUAL ~F ~D~%" (/ (- (get-internal-run-time) t0) (float internal-time-units-per-second 1d0))
     (- (sb-ext:get-bytes-consed) b)))))
(disassemble #'|C1-smoke-update|)
'''
        (work/'driver.lsp').write_text(code)
    for rep in range(repeats):
        for mode in list(rows)[::1 if rep % 2 == 0 else -1]:
            work = base/mode; argv = ['sbcl', '--noinform', '--no-userinit', '--no-sysinit', '--script', 'driver.lsp']
            p = subprocess.run(argv, cwd=work, text=True, capture_output=True, timeout=60)
            commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
            (work/f'run-{rep}.out').write_text(p.stdout); (work/f'run-{rep}.err').write_text(p.stderr)
            for line in p.stdout.splitlines():
                if line.startswith('ACTUAL '):
                    _, cpu, allocated = line.split(); rows[mode].append(dict(cpu=float(cpu), bytes=int(allocated)))
    ratios = [t['cpu']/s['cpu'] for s, t in zip(rows['structural'], rows['typed']) if s['cpu']]
    return dict(commands=commands, samples=rows, ratios=ratios,
                median_ratio=statistics.median(ratios) if ratios else None,
                failed=sum(c['exit'] != 0 for c in commands))


def cl_program(runtime, repeats, iterations):
    s = '(in-package "FOAM")\n'
    s += '''(declaim (optimize (speed 3) (safety 1)))
(defvar *kept* nil)
(defun measure (name mode op f n)
 (setf *kept* nil)
 (sb-ext:gc :full t)
 (let ((b (sb-ext:get-bytes-consed)) (live (sb-kernel:dynamic-usage)) (g sb-ext:*gc-run-time*) (t0 (get-internal-run-time)))
  (funcall f n)
  (let ((cpu (/ (- (get-internal-run-time) t0) (float internal-time-units-per-second 1d0)))
        (allocated (- (sb-ext:get-bytes-consed) b)) (gc (- sb-ext:*gc-run-time* g)))
   (sb-ext:gc :full t)
   (format t "ROW ~A ~A ~A ~,9F ~D ~D ~D~%" name mode op cpu allocated
     (- (sb-kernel:dynamic-usage) live) gc))))
'''
    functions = []
    for name, fields in SHAPES.items():
        tags = '('+' '.join(json.dumps(TAGS[f]) for f in fields)+')'
        s += f'(eval-when (:compile-toplevel :load-toplevel :execute) (defparameter D-{name} (foam-record-ensure \'("nominal" "bench/{name}") \'{tags})))\n'
        s += f'''(defmacro new-{name} (&rest values) `(,(foam-record-descriptor-constructor D-{name}) ,@values))
(defmacro at-{name} (r i) `(,(aref (foam-record-descriptor-accessors D-{name}) i) ,r))
'''
        # Logical values vary across construction iterations; no shared float boxes.
        values = [dict(i32='i', i64='(+ 4611686018427387904 i)', f32="(coerce i 'single-float)",
                       f64="(coerce i 'double-float)", ref="(list i)")[f] for f in fields]
        base = '(make-array 0)' if not fields else ('(cons '+values[0]+' nil)' if len(fields) == 1 else
            '(cons '+' '.join(values)+')' if len(fields) == 2 else '(vector '+' '.join(values)+')')
        for mode in ('structural', 'typed'):
            ctor = base if mode == 'structural' else f'(new-{name} '+ ' '.join(values)+')'
            access = lambda j: (f'(at-{name} r {j})' if mode == 'typed' else
                f'(svref r {j})' if len(fields) > 2 else '(car r)' if j == 0 else '(cdr r)')
            fn = name+'-'+mode
            s += f'''(defun construct-{fn} (n) (declare (fixnum n))
 (let ((v (make-array n))) (dotimes (i n) (declare (fixnum i)) (setf (svref v i) {ctor})) (setf *kept* v)))
'''
            functions.append((name, mode, 'construct', 'construct-'+fn, 200000))
            if fields:
                j = next((i for i, f in enumerate(fields) if f in ('f32', 'f64')), 0)
                slot = access(j)
                s += f'''(defun access-{fn} (n) (declare (fixnum n))
 (let* ((i 3) (r {ctor}) (v {slot}))
  (dotimes (k n) (declare (fixnum k)) (setf v {slot})) (setf *kept* v)))
(defun update-{fn} (n) (declare (fixnum n))
 (let* ((i 3) (r {ctor}))
  (dotimes (k n) (declare (fixnum k)) (setf {slot} (+ {slot} 1))) (setf *kept* r)))
(defun set-{fn} (n) (declare (fixnum n))
 (let* ((i 3) (r {ctor}) (v {slot}))
  (dotimes (k n) (declare (fixnum k)) (setf {slot} v)) (setf *kept* r)))
'''
                functions.extend([(name, mode, 'get', 'access-'+fn, iterations),
                                  (name, mode, 'set', 'set-'+fn, iterations),
                                  (name, mode, 'arithmetic-set', 'update-'+fn, iterations)])
        s += f'''(let* ((i 3) (r (new-{name} {' '.join(values)})))
 (format t "STORAGE {name} ~D ~S~%" (sb-ext:primitive-object-size r) (foam-record-descriptor-fields D-{name})))
'''
    s += '(format t "HOST SBCL ~A~%" (lisp-implementation-version))\n'
    for rep in range(repeats+1):
        for name, mode, op, fn, count in functions[::1 if rep % 2 == 0 else -1]:
            # Discard rep0 in parser; warm the same specialized entry points.
            s += f'(format t "REP {rep}~%") (measure "{name}" "{mode}" "{op}" #\'{fn} {count})\n'
    return s


def scheme_program(host, runtime, repeats, iterations):
    racket = host == 'Racket'
    s = ('#lang racket/base\n(require racket/flonum racket/fixnum racket/mpair ffi/unsafe ffi/vector)\n' if racket else
         '(use-modules (srfi srfi-9) (srfi srfi-4) (rnrs bytevectors))\n')
    if not racket:
        s += '(define raw-floats (make-vtable "uwuw"))\n'
    s += '(define kept #f)\n'
    if racket:
        s += '''(define (clock) (/ (current-process-milliseconds) 1000.0))
(define (allocated) (current-memory-use 'cumulative))
(define (live-memory) (current-memory-use))
(define (gc-clock) (current-gc-milliseconds))
(define (collect) (collect-garbage))
'''
    else:
        s += '''(define (clock) (/ (get-internal-run-time) (* 1.0 internal-time-units-per-second)))
(define (allocated) (assq-ref (gc-stats) 'heap-total-allocated))
(define (live-memory) (let ((s (gc-stats))) (- (assq-ref s 'heap-size) (assq-ref s 'heap-free-size))))
(define (gc-clock) (assq-ref (gc-stats) 'gc-time-taken))
(define (collect) (gc))
'''
    s += '''(define (measure name mode op f n)
 (set! kept #f)
 (collect)
 (let ((b (allocated)) (live (live-memory)) (g (gc-clock)) (t0 (clock)))
  (f n)
  (let ((cpu (- (clock) t0)) (bytes (- (allocated) b)) (gc (- (gc-clock) g)))
  (collect)
  (display "ROW ") (display name) (display " ") (display mode) (display " ") (display op)
  (display " ") (display cpu) (display " ") (display bytes)
  (display " ") (display (- (live-memory) live)) (display " ") (display gc) (newline))))
'''
    functions = []
    for name, fields in SHAPES.items():
        if racket:
            s += '(struct '+name+' ('+' '.join('f'+str(j) for j in range(len(fields)))+') #:mutable)\n'
        else:
            s += '(define-record-type <'+name+'> (new-'+name+' '+' '.join('f'+str(j) for j in range(len(fields)))+') '+name+'? '+' '.join(f'(f{j} {name}-f{j} set-{name}-f{j}!)' for j in range(len(fields)))+')\n'
            tags = '('+' '.join(json.dumps(TAGS[f]) for f in fields)+')'
            s += f'(define d-{name} (foam-record-ensure \'("nominal" "bench/{name}") \'{tags}))\n'
        fl = '(real->double-flonum i)' if racket else '(exact->inexact i)'
        vals = [dict(i32='i', i64='(+ 4611686018427387904 i)', f32=fl, f64=fl, ref='(list i)')[f] for f in fields]
        # Guile has no distinct Scheme single-flonum; these Float32 values are
        # exactly representable in both widths, not a claim of float32 slots.
        cons = 'mcons' if racket else 'cons'
        base = '(make-vector 0)' if not fields else '('+cons+' '+vals[0]+" '())" if len(fields) == 1 else '('+cons+' '+' '.join(vals)+')' if len(fields) == 2 else '(vector '+' '.join(vals)+')'
        modes = ['structural', 'natural', 'specialized'] if not racket else ['structural', 'natural']
        if racket and name in ('float32', 'float64'):
            modes += ['flvector']  # 64-bit field alternative; not float32 storage
        if name in ('float32', 'float64'):
            modes += ['srfi4']
        if not racket and name == 'float64':
            modes += ['rawbits']
        for mode in modes:
            if mode == 'structural':
                ctor = base
            elif mode == 'natural':
                ctor = '('+(name if racket else 'new-'+name)+' '+' '.join(vals)+')'
            elif mode == 'flvector':
                ctor = '(flvector '+' '.join(vals)+')'
            elif mode == 'srfi4':
                ctor = f'(f{32 if name == "float32" else 64}vector '+' '.join(vals)+')'
            elif mode == 'rawbits':
                ctor = '(make-struct/no-tail raw-floats '+' '.join('(|FoamFloat64Bits| '+v+')' for v in vals)+')'
            else:
                ctor = f'(make-struct/no-tail (vector-ref d-{name} 5) '+' '.join(vals)+')'
            def access(j):
                if mode == 'natural': return f'({name}-f{j} r)'
                if mode == 'flvector': return f'(flvector-ref r {j})'
                if mode == 'srfi4': return f'(f{32 if name == "float32" else 64}vector-ref r {j})'
                if mode == 'rawbits': return f'(|FoamBitsFloat64| (struct-ref/unboxed r {j}))'
                if mode == 'specialized':
                    return f'(struct-ref/unboxed r {j})' if fields[j] in ('i32', 'i64') else f'(struct-ref r {j})'
                return f'(vector-ref r {j})' if len(fields) > 2 else f'({"mcar" if racket else "car"} r)' if j == 0 else f'({"mcdr" if racket else "cdr"} r)'
            def write(j, value):
                if mode == 'natural': return f'(set-{name}-f{j}! r {value})'
                if mode == 'flvector': return f'(flvector-set! r {j} {value})'
                if mode == 'srfi4': return f'(f{32 if name == "float32" else 64}vector-set! r {j} {value})'
                if mode == 'rawbits': return f'(struct-set!/unboxed r {j} (|FoamFloat64Bits| {value}))'
                if mode == 'specialized': return f'({"struct-set!/unboxed" if fields[j] in ("i32", "i64") else "struct-set!"} r {j} {value})'
                return f'(vector-set! r {j} {value})' if len(fields) > 2 else f'({"set-mcar!" if racket else "set-car!"} r {value})' if j == 0 else f'({"set-mcdr!" if racket else "set-cdr!"} r {value})'
            fn = name+'-'+mode
            s += f'''(define (construct-{fn} n)
 (let ((v (make-vector n))) (let loop ((i 0)) (unless (= i n) (vector-set! v i {ctor}) (loop (+ i 1)))) (set! kept v)))
'''
            functions.append((name, mode, 'construct', 'construct-'+fn, 200000))
            if fields:
                j = next((i for i, f in enumerate(fields) if f in ('f32', 'f64')), 0)
                slot = access(j)
                arithmetic = f'(fl+ {slot} 1.0)' if racket and fields[j] in ('f32', 'f64') else '(+ '+slot+' 1)'
                s += f'''(define (access-{fn} n)
 (let* ((i 3) (r {ctor})) (let loop ((k 0) (v 0)) (if (= k n) (set! kept v) (loop (+ k 1) {slot})))))
(define (update-{fn} n)
 (let* ((i 3) (r {ctor})) (let loop ((k 0)) (unless (= k n) {write(j, arithmetic)} (loop (+ k 1)))) (set! kept r)))
(define (set-{fn} n)
 (let* ((i 3) (r {ctor}) (v {slot})) (let loop ((k 0)) (unless (= k n) {write(j, 'v')} (loop (+ k 1)))) (set! kept r)))
'''
                functions.extend([(name, mode, 'get', 'access-'+fn, iterations),
                                  (name, mode, 'set', 'set-'+fn, iterations),
                                  (name, mode, 'arithmetic-set', 'update-'+fn, iterations)])
    s += '(display "HOST '+host+' ") (display (version)) (newline)\n'
    for rep in range(repeats+1):
        for name, mode, op, fn, count in functions[::1 if rep % 2 == 0 else -1]:
            s += f'(display "REP {rep}\\n") (measure "{name}" "{mode}" "{op}" {fn} {count})\n'
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('output', type=Path)
    ap.add_argument('--repeats', type=int, default=7)
    ap.add_argument('--iterations', type=int, default=1000000)
    a = ap.parse_args(); root = a.build_root.resolve(); out = a.output.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands, results = [], {}
    for host, binary, ext in [('SBCL', 'sbcl', 'lsp'), ('Guile', 'guile', 'scm'), ('Racket', 'racket', 'rkt')]:
        if not shutil.which(binary):
            results[host] = dict(status='UNAVAILABLE'); continue
        text = cl_program(root/'lib/foam_l.lsp', a.repeats, a.iterations) if host == 'SBCL' else scheme_program(host, root/'lib/foam_s.scm', a.repeats, a.iterations)
        source = out/(host+'.'+ext); source.write_text(text)
        if host == 'SBCL':
            # Compile the measured functions and declarations, then run the FASL.
            driver = out/'sbcl-driver.lsp'
            driver.write_text(f'(load {json.dumps(str(root/"lib/foam_l.lsp"))})\n(load {json.dumps(str(source.with_suffix(".fasl")))})\n')
            argv = [binary, '--noinform', '--no-userinit', '--no-sysinit', '--script', str(driver)]
            compile_driver = out/'sbcl-compile.lsp'
            compile_driver.write_text(f'(load {json.dumps(str(root/"lib/foam_l.lsp"))})\n(multiple-value-bind (p w failed) (compile-file {json.dumps(str(source))}) (declare (ignore p w)) (when failed (error "benchmark compilation failed")))\n')
            compile_argv = [binary, '--noinform', '--no-userinit', '--no-sysinit', '--script', str(compile_driver)]
        elif host == 'Guile':
            driver = out/'guile-driver.scm'
            driver.write_text('(use-modules (system base compile))\n'+
                f'(load {json.dumps(str(root/"lib/foam_s.scm"))})\n'+
                f'(load-compiled {json.dumps(str(out/"Guile.go"))})\n')
            argv = [binary, '--no-auto-compile', '-s', str(driver)]
            compile_driver = out/'guile-compile.scm'
            compile_driver.write_text('(use-modules (system base compile))\n'+f'(load {json.dumps(str(root/"lib/foam_s.scm"))})\n'+
                f'(compile-file {json.dumps(str(source))} #:env (current-module) #:output-file {json.dumps(str(out/"Guile.go"))})\n')
            compile_argv = [binary, '--no-auto-compile', '-s', str(compile_driver)]
        else:
            argv = [binary, str(source)]
            compile_argv = [str(Path(shutil.which(binary)).resolve().with_name('raco')), 'make', str(source)]
        env = dict(os.environ, GUILE_AUTO_COMPILE='0', XDG_CACHE_HOME=str(out/'cache'))
        before = resource.getrusage(resource.RUSAGE_CHILDREN); wall = time.monotonic()
        c = subprocess.run(compile_argv, text=True, capture_output=True, timeout=240, env=env)
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        commands.append(dict(argv=compile_argv, exit=c.returncode, wall=time.monotonic()-wall,
                             cpu=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime))
        (out/(host+'-compile.out')).write_text(c.stdout); (out/(host+'-compile.err')).write_text(c.stderr)
        wall = time.monotonic()
        p = subprocess.run(argv, text=True, capture_output=True, timeout=900, env=dict(os.environ, GUILE_AUTO_COMPILE='0', XDG_CACHE_HOME=str(out/'cache')))
        commands.append(dict(argv=argv, exit=p.returncode, wall=time.monotonic()-wall))
        (out/(host+'.out')).write_text(p.stdout); (out/(host+'.err')).write_text(p.stderr)
        rows = {}; rep = 0
        for line in p.stdout.splitlines():
            if line.startswith('REP '): rep = int(line.split()[1])
            if line.startswith('ROW ') and rep:
                _, shape, mode, op, cpu, allocated, live, gc = line.split()
                rows.setdefault('/'.join((shape, mode, op)), []).append(dict(cpu=float(cpu), bytes=int(allocated), retained=int(live), gc_ticks=int(gc)))
        summary = {key: dict(cpu_median=statistics.median(r['cpu'] for r in rs), cpu_min=min(r['cpu'] for r in rs),
                            cpu_max=max(r['cpu'] for r in rs), bytes_median=statistics.median(r['bytes'] for r in rs),
                            retained_median=statistics.median(r['retained'] for r in rs), samples=rs)
                   for key, rs in rows.items()}
        results[host] = dict(exit=p.returncode, measurements=summary)
        print(host, p.returncode, len(summary), flush=True)
    if shutil.which('racket'):
        modules = out/'racket-modules'; modules.mkdir(exist_ok=True)
        (modules/'types.rkt').write_text('''#lang racket/base
(provide (struct-out point))
(struct point (x y) #:mutable)
''')
        (modules/'producer.rkt').write_text('''#lang racket/base
(require "types.rkt") (provide make-value)
(define (make-value) (point 19.0 23.0))
''')
        (modules/'consumer.rkt').write_text('''#lang racket/base
(require "types.rkt") (provide consume)
(define (consume r) (set-point-x! r (+ (point-x r) (point-y r))) (point-x r))
''')
        (modules/'other.rkt').write_text('''#lang racket/base
(provide (struct-out point)) (struct point (x y) #:mutable)
''')
        (modules/'driver.rkt').write_text('''#lang racket/base
(require "types.rkt" "producer.rkt" "consumer.rkt" (prefix-in other: "other.rkt"))
(define r (make-value)) (define word r) (define carrier (box word))
(collect-garbage)
(unless (= (consume (unbox carrier)) 42.0) (error "cross module"))
(unless (with-handlers ([exn:fail? (lambda (e) #t)]) (point-x (other:point 1.0 2.0)) #f)
 (error "nominal types merged"))
(displayln "RACKET MODULE CHECKS 2")
''')
        p = subprocess.run([shutil.which('racket'), str(modules/'driver.rkt')], capture_output=True, text=True, timeout=60)
        (modules/'run.out').write_text(p.stdout); (modules/'run.err').write_text(p.stderr)
        results['Racket']['cross_module'] = dict(exit=p.returncode, passed=2 if p.returncode == 0 and 'RACKET MODULE CHECKS 2' in p.stdout else 0)
    data = dict(shapes=SHAPES, repeats=a.repeats, iterations=a.iterations, construction_count=200000, commands=commands, results=results,
                qualifications=['Bytes are host allocation statistics, not request counts.', 'Float32 Scheme controls use exactly representable host doubles.', 'Getter loops may be optimized/hoisted; inspect allocation and arithmetic separately.'])
    if shutil.which('sbcl'):
        data['generated_loop'] = generated_sbcl_loop(root, out, a.repeats, a.iterations)
    (out/'results.json').write_text(json.dumps(data, indent=2)+'\n')
    return int(any(r.get('exit', 0) or r.get('cross_module', {}).get('exit', 0) for r in results.values()) or data.get('generated_loop', {}).get('failed', 0))


if __name__ == '__main__':
    raise SystemExit(main())
