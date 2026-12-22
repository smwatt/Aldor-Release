#!/usr/bin/env python3
# foam-hosted-typed-record-regression.py: Build 42.1 optional hosted
# records: registry and real generated-code gates.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build 42.1 optional hosted records: registry and real generated-code gates."""
import argparse
import json
import os
from pathlib import Path
from native_test_toolchain import sbcl_path
import re
import shutil
import subprocess
import tempfile


def contracts(lisp):
    prefix = '(in-package "FOAM-USER")\n' if lisp else ''
    producer = consumer = prefix
    body = prefix + ('(defvar checks 0) (defun ck (x) (assert x) (incf checks))\n' if lisp else
        '(define checks 0) (define (ck x) (unless x (error "typed record check")) (set! checks (+ checks 1)))\n')
    for n in (0, 1, 2, 3, 7):
        for name in ('P', 'C'):
            decl = f'(|TypedRecDDecl| {name}{n} ' + ' '.join(
                f'(f{i} |SInt| "foam:SInt")' for i in range(n)) + ')\n'
            if name == 'P':
                producer += decl
            else:
                consumer += decl
        producer += (f'(defun make{n} () (|TypedRNew| P{n}))\n' if lisp else
                     f'(define (make{n}) (|TypedRNew| P{n}))\n')
        writes = ' '.join(f'(|TypedSetRElt| C{n} f{i} {i} r {42+i})' for i in range(n))
        consumer += (f'(defun change{n} (r) {writes} r)\n' if lisp else
                     f'(define (change{n} r) {writes} r)\n')
        body += f'(let* ((r (make{n})) (word r) (alias (|UnboxRec| (|BoxRec| word))))\n'
        body += '(ck (' + ('eq' if lisp else 'eq?') + ' r alias)) (ck (|IsBoxRec| (|BoxRec| r)))\n'
        for i in range(n):
            body += f'(ck (= (|TypedRElt| C{n} f{i} {i} alias) 0))\n'
        body += f'(change{n} alias)\n'
        for i in range(n):
            body += f'(ck (= (|TypedRElt| P{n} f{i} {i} r) {42+i}))\n'
        body += ')\n'
    producer += '(|TypedRecDDecl| FloatPair (x |DFlo| "foam:DFlo") (y |DFlo| "foam:DFlo"))\n'
    producer += '(|TypedRecDDecl| Mixed (x |Rec| "foam:Rec") (y |DFlo| "foam:DFlo"))\n'
    if lisp:
        producer += '''(eval-when (:compile-toplevel :load-toplevel :execute)
 (defparameter nominal-producer (foam::foam-record-ensure '("nominal" "modules/shared") '("foam:SInt"))))
(defun make-nominal () (funcall (foam::foam-record-descriptor-constructor nominal-producer) 42))
'''
        consumer += '''(eval-when (:compile-toplevel :load-toplevel :execute)
 (defparameter nominal-consumer (foam::foam-record-ensure '("nominal" "modules/shared") '("foam:SInt"))))
(defun read-nominal (r) (foam::foam-record-read nominal-consumer r 0))
'''
        body += '(ck (eq nominal-producer nominal-consumer)) (ck (= (read-nominal (make-nominal)) 42))\n'
    else:
        producer += '''(define nominal-producer (foam-record-ensure '("nominal" "modules/shared") '("foam:SInt")))
(define (make-nominal) (make-struct/no-tail (vector-ref nominal-producer 5) 42))
'''
        consumer += '''(define nominal-consumer (foam-record-ensure '("nominal" "modules/shared") '("foam:SInt")))
(define (read-nominal r) (foam-record-read nominal-consumer r 0))
'''
        body += '(ck (eq? nominal-producer nominal-consumer)) (ck (= (read-nominal (make-nominal)) 42))\n'
    body += '(let ((r (|TypedRNew| FloatPair)))\n'
    body += '(ck (= (|TypedRElt| FloatPair x 0 r) 0.0' + ('d0' if lisp else '') + '))\n'
    if lisp:
        body += '''(let ((places 0) (values 0))
 (|TypedSetRElt| FloatPair x 0 (progn (incf places) r)
  (progn (ck (= places 1)) (incf values) 1.5d0))
 (ck (= places 1)) (ck (= values 1)) (ck (= (|TypedRElt| FloatPair x 0 r) 1.5d0))))
(let* ((r (|TypedRNew| Mixed)) (ref (list :keep)))
 (|TypedSetRElt| Mixed x 0 r ref) (sb-ext:gc :full t)
 (ck (eq ref (|TypedRElt| Mixed x 0 r))))
(format t "TYPED CHECKS ~D~%" checks)
'''
    else:
        body += '''(let ((places 0) (values 0))
 (|TypedSetRElt| FloatPair x 0 (begin (set! places (+ places 1)) r)
  (begin (ck (= places 1)) (set! values (+ values 1)) 1.5))
 (ck (= places 1)) (ck (= values 1)) (ck (= (|TypedRElt| FloatPair x 0 r) 1.5))))
(let* ((r (|TypedRNew| Mixed)) (ref (list 'keep)))
 (|TypedSetRElt| Mixed x 0 r ref) (gc)
 (ck (eq? ref (|TypedRElt| Mixed x 0 r))))
(format #t "TYPED CHECKS ~a~%" checks)
'''
    return producer, consumer, body


def cross_module_foam(producer):
    # Different unit-local format numbers and field names; Word transports the
    # very same record. No nominal origin survives this valid FOAM interface.
    name = 'producer' if producer else 'consumer'
    globals = f'(GDecl Clos "{name}" -1 4 0 Init) (GDecl Word "shared" -1 4 0 Foam)'
    if not producer:
        globals += ' (GDecl SInt "answer" -1 4 0 Foam)'
    formats = '(DDecl Records (Decl SInt "left" -1 4) (Decl SInt "right" -1 4))' if producer else '''
 (DDecl Records (Decl DFlo "unused" -1 4))
 (DDecl Records (Decl SInt "renamedA" -1 4) (Decl SInt "renamedB" -1 4))'''
    seq = '''(Set (Glo 1) (Cast Word (RNew 5)))
 (Set (RElt 5 (Cast Rec (Glo 1)) 0) (SInt 19))
 (Set (RElt 5 (Cast Rec (Glo 1)) 1) (SInt 23))''' if producer else '''
 (Set (Glo 2) (BCall SIntPlus (RElt 6 (Cast Rec (Glo 1)) 0) (RElt 6 (Cast Rec (Glo 1)) 1)))'''
    extra = '(Def (Glo 1) (Nil))' if producer else '(Def (Glo 2) (SInt 0))'
    return f'''(Unit (DFmt (DDecl Globals {globals}) (DDecl Consts (Decl Prog "{name}" -1 4))
 (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {formats})
 (DDef (Def (Const 0) (Prog 0 1 NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals)
  (DFluid) (DEnv 4) (Seq {seq} (Return (Values)))))
 (Def (Glo 0) (Clos (Env 0) (Const 0))) {extra}))'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='hosted-typed-records-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='', GUILE_AUTO_COMPILE='0',
               PYTHONDONTWRITEBYTECODE='1', XDG_CACHE_HOME=str(out/'cache'))
    results, commands = {}, []

    def check(name, okay, count=1):
        results[name] = dict(passed=count if okay else 0, failed=int(not okay), skipped=0)
        if not okay:
            print('FAIL', name, flush=True)

    def run(name, argv, work):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, env=env, text=True, capture_output=True, timeout=240)
        except (OSError, subprocess.TimeoutExpired) as exc:
            p = subprocess.CompletedProcess(argv, 125, '', repr(exc))
        (work/(name+'.out')).write_text(p.stdout)
        (work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    for host, binary, ext, rt, target in [('SBCL', 'sbcl', 'lsp', 'foam_l.lsp', 'common'),
                                         ('Guile', 'guile', 'scm', 'foam_s.scm', 'scheme')]:
        if not shutil.which(binary):
            required = env.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if host == 'SBCL' else 'SCHEME')) == '1'
            results[host+'/available'] = dict(passed=0, failed=int(required), skipped=int(not required))
            continue
        lisp = host == 'SBCL'
        filename = sbcl_path if host == 'SBCL' else str
        prefix = '(load '+json.dumps(filename(root/'lib'/rt))+')\n'
        if lisp:
            prefix += '(in-package "FOAM-USER")\n'
        argv = [binary, '--noinform', '--no-userinit', '--no-sysinit', '--script'] if lisp else [binary, '--no-auto-compile', '-s']
        work = out/host; work.mkdir()
        registry = src/'modernization/tests'/('hosted-typed-records.'+ext)
        (work/('driver.'+ext)).write_text(prefix+f'(load {json.dumps(filename(registry))})\n')
        p = run('registry', argv+['driver.'+ext], work)
        match = re.search(r'TYPED CHECKS (\d+)', p.stdout)
        check(host+'/registry-identity-types-GC-threads-errors', p.returncode == 0 and bool(match), int(match[1]) if match else 1)
        producer, consumer, body = contracts(lisp)
        for module, text in [('producer', producer), ('consumer', consumer)]:
            (work/(module+'.'+ext)).write_text(text)
            compile_form = (f'(compile-file "{module}.{ext}")' if lisp else
                f'(use-modules (system base compile))\n(compile-file "{module}.{ext}" #:env (current-module) #:output-file "{module}.go")')
            (work/('compile.'+ext)).write_text(prefix+compile_form+'\n')
            p = run('compile-'+module, argv+['compile.'+ext], work)
            check(host+'/separate-process-compile/'+module, p.returncode == 0)
        for compiled in (False, True):
            for reverse in (False, True):
                order = ['consumer', 'producer'] if reverse else ['producer', 'consumer']
                loader = prefix
                for module in order+order:  # repeated loading is intentional
                    loader += (f'(load "{module}.fasl")\n' if lisp else f'(load-compiled "{module}.go")\n') if compiled else f'(load "{module}.{ext}")\n'
                (work/('driver.'+ext)).write_text(loader+body)
                p = run(f'modules-{compiled}-{reverse}', argv+['driver.'+ext], work)
                match = re.search(r'TYPED CHECKS (\d+)', p.stdout)
                check(f'{host}/modules/compiled={compiled}/reverse={reverse}', p.returncode == 0 and bool(match), int(match[1]) if match else 1)
        # A newly compiled structural module must be rejected in a typed process.
        structural = '(in-package "FOAM-USER")\n' if lisp else ''
        structural += '(|RecordModule| "incompatible" "structural")\n'
        (work/('wrong.'+ext)).write_text(structural)
        (work/('driver.'+ext)).write_text(prefix+'(|RecordModule| "typed-client" "typed")\n(load "wrong.'+ext+'")\n')
        p = run('incompatible', argv+['driver.'+ext], work)
        check(host+'/incompatible-module-rejected', p.returncode != 0 and 'Incompatible FOAM record module' in p.stderr)
        # The policy check must also survive compilation into a separate artifact.
        (work/('compile.'+ext)).write_text(prefix+('(compile-file "wrong.lsp")\n' if lisp else
             '(use-modules (system base compile))\n(compile-file "wrong.scm" #:env (current-module) #:output-file "wrong.go")\n'))
        p = run('compile-incompatible', argv+['compile.'+ext], work)
        check(host+'/incompatible-module-compiles-independently', p.returncode == 0)
        loader = '(load "wrong.fasl")' if lisp else '(load-compiled "wrong.go")'
        (work/('driver.'+ext)).write_text(prefix+'(|RecordModule| "typed-client" "typed")\n'+loader+'\n')
        p = run('incompatible-compiled', argv+['driver.'+ext], work)
        check(host+'/incompatible-compiled-module-rejected', p.returncode != 0 and 'Incompatible FOAM record module' in p.stderr)
        cross = work/'AO-cross-module'; cross.mkdir()
        for module in ('producer', 'consumer'):
            (cross/(module+'.fm')).write_text(cross_module_foam(module == 'producer'))
            p = run(module+'-AO', [root/'bin/aldor', '-Q0', '-Fao', module+'.fm'], cross)
            check(host+'/AO-cross-module/'+module+'/AO', p.returncode == 0)
            p = run(module+'-lower', [root/'bin/aldor', '-Q0', '-S'+target, '-Srecords=typed', '-Flsp='+module+'.'+ext, module+'.ao'], cross)
            check(host+'/AO-cross-module/'+module+'/lower', p.returncode == 0)
        script = prefix+'(load "producer.'+ext+'")\n(load "consumer.'+ext+'")\n'
        script += '(|CCall| |G-producer|) (|CCall| |G-consumer|)\n'
        script += '(assert (= |G-answer| 42)) (format t "AO CROSS PASS~%")\n' if lisp else '(unless (= |G-answer| 42) (error "cross result")) (display "AO CROSS PASS\\n")\n'
        (cross/('driver.'+ext)).write_text(script)
        p = run('execute', argv+['driver.'+ext], cross)
        check(host+'/AO-cross-module/execute', p.returncode == 0 and 'AO CROSS PASS' in p.stdout)
        for q in (0, 3):
            generated = work/f'Q{q}'; generated.mkdir()
            shutil.copyfile(src/'modernization/tests/backend-smoke-records.fm', generated/'smoke.fm')
            p = run('generate', [root/'bin/aldor', '-Q'+str(q), '-S'+target,
                                '-Srecords=typed', '-Flsp=smoke.'+ext, 'smoke.fm'], generated)
            check(f'{host}/Q{q}/generate', p.returncode == 0)
            if p.returncode:
                continue
            text = (generated/('smoke.'+ext)).read_text()
            check(f'{host}/Q{q}/typed-generation', '|TypedRNew|' in text and '|TypedRElt|' in text and '"foam:SInt"' in text)
            for compiled in (False, True):
                script = prefix
                if compiled:
                    script += ('(load (compile-file "smoke.lsp"))\n' if lisp else
                        '(use-modules (system base compile))\n(load-compiled (compile-file "smoke.scm" #:env (current-module) #:output-file "smoke.go"))\n')
                else:
                    script += '(load "smoke.'+ext+'")\n'
                script += ('(in-package "FOAM-USER")\n(|CCall| |G-smoke|) (assert (= |G-answer| 42)) (format t "GENERATED PASS~%")\n' if lisp else
                    '(|CCall| |G-smoke|) (unless (= |G-answer| 42) (error "result")) (display "GENERATED PASS\\n")\n')
                (generated/('driver.'+ext)).write_text(script)
                p = run('execute-'+str(compiled), argv+['driver.'+ext], generated)
                check(f'{host}/Q{q}/compiled={compiled}', p.returncode == 0 and 'GENERATED PASS' in p.stdout)
            # Genuine field arithmetic in a callee whose record arrives via a
            # parameter: allocation cannot be scalar-replaced in its caller.
            loop = generated/'loop'; loop.mkdir()
            shutil.copyfile(src/'modernization/tests/foam-hosted-typed-record-loop.fm', loop/'smoke.fm')
            p = run('generate', [root/'bin/aldor', '-Q'+str(q), '-Qno-inline', '-S'+target,
                                '-Srecords=typed', '-Flsp=smoke.'+ext, 'smoke.fm'], loop)
            check(f'{host}/Q{q}/numeric-loop-generate', p.returncode == 0)
            script = prefix+('(load (compile-file "smoke.lsp"))\n(in-package "FOAM-USER")\n' if lisp else
                '(use-modules (system base compile))\n(load-compiled (compile-file "smoke.scm" #:env (current-module) #:output-file "smoke.go"))\n')
            script += '(|CCall| |G-smoke|)\n'
            script += '(assert (= |G-answer| 2000.0d0)) (format t "LOOP PASS~%")\n' if lisp else '(unless (= |G-answer| 2000.0) (error "loop result")) (display "LOOP PASS\\n")\n'
            if lisp:
                script += '''(let ((r (|TypedRNew| |Struct-smoke-5|)))
 (|TypedSetRElt| |Struct-smoke-5| y 1 r 2.0d0)
 (|C1-smoke-update| r 10 nil) (sb-ext:gc :full t)
 (let ((before (sb-ext:get-bytes-consed)))
  (|C1-smoke-update| r 100000 nil)
  (assert (< (- (sb-ext:get-bytes-consed) before) 65536))))
(format t "NO PER-UPDATE BOXING PASS~%")
'''
            (loop/('driver.'+ext)).write_text(script)
            p = run('loop', argv+['driver.'+ext], loop)
            check(f'{host}/Q{q}/numeric-loop-compiled', p.returncode == 0 and 'LOOP PASS' in p.stdout)
            if lisp:
                check(f'{host}/Q{q}/numeric-loop-no-per-update-boxing', p.returncode == 0 and 'NO PER-UPDATE BOXING PASS' in p.stdout)
            pushed = generated/'pushenv'; pushed.mkdir()
            shutil.copyfile(src/'modernization/tests/foam-hosted-typed-pushenv.fm', pushed/'smoke.fm')
            p = run('generate', [root/'bin/aldor', '-Q'+str(q), '-S'+target,
                                '-Srecords=typed', '-Flsp=smoke.'+ext, 'smoke.fm'], pushed)
            check(f'{host}/Q{q}/explicit-PushEnv-format', p.returncode == 0 and
                  '(|DDecl| |Struct-smoke-5|' in (pushed/('smoke.'+ext)).read_text())
            for compiled in (False, True):
                script = prefix
                script += ('(load (compile-file "smoke.lsp"))\n' if lisp else
                    '(use-modules (system base compile))\n(load-compiled (compile-file "smoke.scm" #:env (current-module) #:output-file "smoke.go"))\n') if compiled else '(load "smoke.'+ext+'")\n'
                script += ('(in-package "FOAM-USER")\n(|CCall| |G-smoke|) (assert (= |G-answer| 42)) (format t "PUSHENV PASS~%")\n' if lisp else
                    '(|CCall| |G-smoke|) (unless (= |G-answer| 42) (error "PushEnv")) (display "PUSHENV PASS\\n")\n')
                (pushed/('driver.'+ext)).write_text(script)
                p = run('execute-'+str(compiled), argv+['driver.'+ext], pushed)
                check(f'{host}/Q{q}/explicit-PushEnv/compiled={compiled}', p.returncode == 0 and 'PUSHENV PASS' in p.stdout)
    work = out/'options'; work.mkdir()
    shutil.copyfile(src/'modernization/tests/backend-smoke-records.fm', work/'smoke.fm')
    p = run('invalid', [root/'bin/aldor', '-Srecords=invalid', '-Ffm', 'smoke.fm'], work)
    check('invalid-option-rejected', p.returncode != 0)
    # Hosted representation selection must not affect native C or neutral AO.
    for mode in ('structural', 'typed'):
        p = run(mode, [root/'bin/aldor', '-Q3', '-Srecords='+mode, '-Fc='+mode+'.c', '-Fao='+mode+'.ao', 'smoke.fm'], work)
        check('native-neutral-generation/'+mode, p.returncode == 0)
    for ext in ('c', 'ao'):
        check('native-neutral-byte-identical/'+ext, (work/('typed.'+ext)).read_bytes() == (work/('structural.'+ext)).read_bytes())
    counts = {k: sum(v[k] for v in results.values()) for k in ('passed', 'failed', 'skipped')}
    data = dict(step='Build42.1/hosted-typed-records', counts=counts, results=results, commands=commands, artifact=str(out))
    encoded = json.dumps(data, indent=2)+'\n'; (out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Hosted typed records:', counts, 'artifacts', out, flush=True)
    return int(bool(counts['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
