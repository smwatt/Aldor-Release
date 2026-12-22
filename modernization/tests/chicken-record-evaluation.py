#!/usr/bin/env python3
# chicken-record-evaluation.py: Independent CHICKEN6 record/storage
# experiment, not an Aldor backend port.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent CHICKEN6 record/storage experiment, not an Aldor backend port."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import resource
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('record_benchmarks', Path(__file__).with_name('hosted-record-benchmarks.py'))
bench = importlib.util.module_from_spec(spec); spec.loader.exec_module(bench)


def program(repeats, iterations):
    s = '''(import scheme (chicken base) (chicken bytevector) (chicken foreign)
 (chicken flonum) (chicken gc) (chicken time) (chicken platform) (srfi 4))
(foreign-declare "#include <stdint.h>\\n#include <string.h>")
(define kept #f) (define checks 0)
(define (ck x) (unless x (error "CHICKEN record check")) (set! checks (+ checks 1)))
(define (clock) (let-values (((u s) (cpu-time))) (/ (+ u s) 1000.0)))
(define (measure shape mode op f n)
 (set! kept #f)
 (let ((live (vector-ref (memory-statistics) 1)))
  (current-gc-milliseconds)
  (let ((start (clock)))
   (f n)
   (let ((cpu (- (clock) start)) (gc (current-gc-milliseconds)))
    (let ((retained (- (vector-ref (memory-statistics) 1) live)))
     (print "ROW " shape " " mode " " op " " cpu " " retained " " gc))))))
'''
    for name, ffi, ctype in [('i32', 'integer32', 'int32_t'), ('i64', 'integer64', 'int64_t'),
                              ('f32', 'float', 'float'), ('f64', 'double', 'double')]:
        # memcpy avoids assumptions about effective types or payload alignment;
        # no pointer to movable storage survives a foreign call.
        s += f'''(define get-{name} (foreign-lambda* {ffi} ((bytevector b) (int offset))
 "{ctype} x; memcpy(&x, b + offset, sizeof x); C_return(x);"))
(define put-{name}! (foreign-lambda* void ((bytevector b) (int offset) ({ffi} x))
 "memcpy(b + offset, &x, sizeof x);"))
'''
    functions = []
    for name, fields in bench.SHAPES.items():
        s += f'(define-record-type <{name}> (new-{name} '+ ' '.join('f'+str(j) for j in range(len(fields))) + f') {name}? '
        s += ' '.join(f'(f{j} {name}-f{j} set-{name}-f{j}!)' for j in range(len(fields))) + ')\n'
        refs = [j for j, ty in enumerate(fields) if ty == 'ref']
        s += f'(define-record-type <raw-{name}> (new-raw-{name} data '+ ' '.join('r'+str(j) for j in refs)+ f') raw-{name}? (data raw-{name}-data) '
        s += ' '.join(f'(r{j} raw-{name}-r{j} set-raw-{name}-r{j}!)' for j in refs)+')\n'
        offsets, size = {}, 0
        for j, ty in enumerate(fields):
            if ty != 'ref':
                width = 4 if ty.endswith('32') else 8
                size = (size+width-1)//width*width; offsets[j] = size; size += width
        values = [dict(i32='i', i64='(+ 4611686018427387904 i)', f32='(exact->inexact i)', f64='(exact->inexact i)', ref='(list i)')[ty] for ty in fields]
        modes = ['structural', 'natural', 'storage']
        vector_type = {'int32': 's32', 'int64': 's64', 'float32': 'f32', 'float64': 'f64'}.get(name)
        if vector_type:
            modes.append('number-vector')
        for mode in modes:
            if mode == 'structural':
                ctor = '(make-vector 0)' if not fields else '(cons '+values[0]+" '())" if len(fields) == 1 else '(cons '+' '.join(values)+')' if len(fields) == 2 else '(vector '+' '.join(values)+')'
            elif mode == 'natural':
                ctor = f'(new-{name} '+' '.join(values)+')'
            elif mode == 'number-vector':
                ctor = f'({vector_type}vector '+' '.join(values)+')'
            else:
                writes = ' '.join(f'(put-{ty}! b {offsets[j]} {values[j]})' for j, ty in enumerate(fields) if ty != 'ref')
                ctor = f'(let ((b (make-bytevector {size}))) {writes} (new-raw-{name} b '+' '.join(values[j] for j in refs)+'))'

            def get(j):
                if mode == 'natural': return f'({name}-f{j} r)'
                if mode == 'number-vector': return f'({vector_type}vector-ref r {j})'
                if mode == 'storage': return f'(raw-{name}-r{j} r)' if fields[j] == 'ref' else f'(get-{fields[j]} (raw-{name}-data r) {offsets[j]})'
                return f'(vector-ref r {j})' if len(fields) > 2 else '(car r)' if j == 0 else '(cdr r)'

            def put(j, value):
                if mode == 'natural': return f'(set-{name}-f{j}! r {value})'
                if mode == 'number-vector': return f'({vector_type}vector-set! r {j} {value})'
                if mode == 'storage': return f'(set-raw-{name}-r{j}! r {value})' if fields[j] == 'ref' else f'(put-{fields[j]}! (raw-{name}-data r) {offsets[j]} {value})'
                return f'(vector-set! r {j} {value})' if len(fields) > 2 else f'(set-car! r {value})' if j == 0 else f'(set-cdr! r {value})'

            fn = name+'-'+mode
            s += f'''(let* ((i 3) (r {ctor}))
 (gc)
'''
            for j, ty in enumerate(fields):
                predicate = 'equal?' if ty == 'ref' else '='
                s += f'(ck ({predicate} {get(j)} {values[j]}))\n'
                changed = values[j].replace(' i', ' 7').replace('(list i)', '(list 7)')
                if changed == 'i': changed = '7'
                s += put(j, changed)+f' (gc) (ck ({predicate} {get(j)} {changed}))\n'
            if fields or mode != 'structural':
                s += f'(ck (not (eq? r {ctor})))\n'
            s += ')\n'
            s += f'''(define (construct-{fn} n)
 (let ((v (make-vector n))) (do ((i 0 (+ i 1))) ((= i n)) (vector-set! v i {ctor})) (set! kept v)))
'''
            functions.append((name, mode, 'construct', 'construct-'+fn, 200000))
            if fields:
                j = next((j for j, ty in enumerate(fields) if ty.startswith('f')), 0)
                arithmetic = f'(fp+ {get(j)} 1.0)' if fields[j].startswith('f') else f'(+ {get(j)} 1)'
                s += f'''(define (access-{fn} n)
 (let* ((i 3) (r {ctor})) (let loop ((k 0) (v 0)) (if (= k n) (set! kept v) (loop (+ k 1) {get(j)})))))
(define (set-{fn} n)
 (let* ((i 3) (r {ctor}) (v {get(j)})) (do ((k 0 (+ k 1))) ((= k n)) {put(j, 'v')}) (set! kept r)))
(define (update-{fn} n)
 (let* ((i 3) (r {ctor})) (do ((k 0 (+ k 1))) ((= k n)) {put(j, arithmetic)}) (set! kept r)))
'''
                functions.extend([(name, mode, 'get', 'access-'+fn, iterations),
                                  (name, mode, 'set', 'set-'+fn, iterations),
                                  (name, mode, 'arithmetic-set', 'update-'+fn, iterations)])
    s += '''(let ((b (make-bytevector 8)))
 (put-i64! b 0 -9223372036854775808) (gc) (ck (= (get-i64 b 0) -9223372036854775808))
 (put-i64! b 0 9223372036854775807) (gc) (ck (= (get-i64 b 0) 9223372036854775807))
 (put-f64! b 0 -0.0) (gc) (ck (negative? (fp/ 1.0 (get-f64 b 0))))
 (put-f32! b 0 1.1) (ck (= (get-f32 b 0) (f32vector-ref (f32vector 1.1) 0))))
(print "CHICKEN CHECKS " checks)
(print "HOST CHICKEN " (chicken-version))
(print "EMPTY VECTOR SHARED " (eq? (make-vector 0) (make-vector 0)))
'''
    for rep in range(repeats+1):
        for shape, mode, op, fn, count in functions[::1 if rep % 2 == 0 else -1]:
            s += f'(print "REP {rep}") (measure "{shape}" "{mode}" "{op}" {fn} {count})\n'
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output', type=Path)
    ap.add_argument('source_root', nargs='?', type=Path, help='Primitive-gate calling convention')
    ap.add_argument('--gate', action='store_true', help='Optional independent host correctness gate')
    ap.add_argument('--repeats', type=int, default=7)
    ap.add_argument('--iterations', type=int, default=2000000)
    ap.add_argument('--correctness-only', action='store_true')
    a = ap.parse_args()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', a.output.resolve()/'testout')
    out = Path(tempfile.mkdtemp(prefix='chicken-records-', dir=scratch)) if a.gate else a.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if not shutil.which('csc'):
        data = dict(results={'CHICKEN-availability': dict(passed=0, failed=0, skipped=1,
                    reason='Optional CHICKEN prototype unavailable; no installation attempted')})
        if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):
            Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(data)+'\n')
        print('CHICKEN unavailable; SKIP, no installation attempted'); return 0 if a.gate else 77
    source = out/'records.scm'; source.write_text(program(-1 if a.correctness_only else a.repeats, a.iterations))
    commands = []

    def run(label, argv, timeout):
        t0 = time.monotonic(); before = resource.getrusage(resource.RUSAGE_CHILDREN)
        p = subprocess.run(list(map(str, argv)), cwd=out, text=True, capture_output=True, timeout=timeout)
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        (out/(label+'.out')).write_text(p.stdout); (out/(label+'.err')).write_text(p.stderr)
        commands.append(dict(argv=list(map(str, argv)), exit=p.returncode, wall=time.monotonic()-t0,
                             cpu=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime))
        return p

    # Independent compilation imports the actual defining module, rather than
    # assuming that two same-shaped SRFI-9 declarations share nominal identity.
    (out/'producer.scm').write_text('''(module record-producer (make-point point? point-x set-point-x!)
 (import scheme (chicken base))
 (define-record-type point (make-point x) point? (x point-x set-point-x!)))
''')
    (out/'consumer.scm').write_text('''(import scheme (chicken base) (chicken gc) record-producer)
(define-record-type other (make-other x) other? (x other-x))
(let ((p (make-point 42)))
 (unless (and (point? p) (= (point-x p) 42) (not (other? p))
              (not (point? (make-other 42)))) (error "module identity"))
 (set-point-x! p 43) (gc)
 (unless (= (point-x p) 43) (error "module mutation")))
(print "MODULE CHECKS 5")
''')
    module = run('module-compile', ['csc', '-s', '-J', '-O3', '-o', 'record-producer.so', 'producer.scm'], 180)
    if module.returncode == 0:
        module = run('consumer-compile', ['csc', '-I', '.', '-R', 'record-producer', '-O3', '-o', 'consumer', 'consumer.scm'], 180)
    if module.returncode == 0:
        module = run('consumer-execute', [out/'consumer'], 60)
    module_ok = module.returncode == 0 and 'MODULE CHECKS 5' in module.stdout
    p = run('compile', ['csc', '-O3', '-specialize', '-C', '-O3', '-k', '-o', 'records', source], 180)
    rows, checks = {}, 0
    if p.returncode == 0:
        p = run('execute', [out/'records'], 600); rep = 0
        for line in p.stdout.splitlines():
            if line.startswith('REP '): rep = int(line.split()[1])
            elif line.startswith('CHICKEN CHECKS '): checks = int(line.split()[-1])
            elif line.startswith('ROW ') and rep:
                _, shape, mode, op, cpu, retained, gc = line.split()
                rows.setdefault('/'.join((shape, mode, op)), []).append(dict(cpu=float(cpu), retained=int(retained), gc_ms=int(gc)))
    data = dict(step='Build42.1/CHICKEN-independent', exit=p.returncode, checks=checks,
                module_checks=5 if module_ok else 0, module_passed=module_ok, commands=commands,
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                measurements={key: dict(cpu_median=statistics.median(v['cpu'] for v in values),
                    cpu_min=min(v['cpu'] for v in values), cpu_max=max(v['cpu'] for v in values),
                    retained_median=statistics.median(v['retained'] for v in values), allocated_bytes=None,
                    samples=values) for key, values in rows.items()},
                scope='Independent host prototype, not generated Aldor or a CHICKEN backend port',
                qualifications=['Allocation requests/total allocated bytes unavailable from supported GC statistics.',
                    'memory-statistics performs major GC outside CPU interval.',
                    'C-backed payload uses managed bytevectors; references stay in Scheme holders.',
                    'Float32 comparisons use exactly representable values; FFI roundtrip has a separate test.'])
    data['results'] = {
        'record-storage': dict(passed=checks if p.returncode == 0 else 0,
                               failed=int(p.returncode != 0 or not checks), skipped=0),
        'separate-module': dict(passed=5 if module_ok else 0, failed=int(not module_ok), skipped=0)}
    encoded = json.dumps(data, indent=2)+'\n'; (out/'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('CHICKEN', p.returncode, 'checks', checks, 'measurements', len(rows), 'artifacts', out)
    return int(p.returncode != 0 or not checks or not module_ok)


if __name__ == '__main__':
    raise SystemExit(main())
