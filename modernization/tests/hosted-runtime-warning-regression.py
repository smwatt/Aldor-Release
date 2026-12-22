#!/usr/bin/env python3
# hosted-runtime-warning-regression.py: Production runtime diagnostics and
# real Guile foreign-entry semantics.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Production runtime diagnostics and real Guile foreign-entry semantics."""
import argparse
import importlib.util
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
from native_test_toolchain import sbcl_path, cc_command, cxx_command


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='hosted-runtime-warnings-', dir=scratch))
    commands, results = [], {}

    def check(name, ok, reason=''):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0, incomplete=0, reason=reason)

    def run(name, argv):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=out, capture_output=True, timeout=120,
                           env=dict(os.environ, GUILE_AUTO_COMPILE='0'))
        (out/(name+'.stdout')).write_bytes(p.stdout)
        (out/(name+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(out), exit=p.returncode))
        return p

    if shutil.which('sbcl'):
        p = run('SBCL-direct', ['sbcl', '--noinform', '--no-userinit', '--no-sysinit', '--non-interactive',
            '--load', sbcl_path(root/'lib/foam_l.lsp'), '--eval',
            '''(progn
 (assert (not (fboundp (intern "COMPILE-AS-FILE" "FOAM"))))
 (let ((stream (make-string-output-stream)))
   (assert (= (foam:|fiFputc| 81 stream) 81))
   (assert (>= (foam:|fiFputs| (foam:|MakeLit| "abc") stream) 0))
   (assert (string= (get-output-stream-string stream) "Qabc")))
 (assert (handler-case (progn (foam:|fiRaiseException| "expected") nil)
   (error (e) (search "expected" (princ-to-string e)))))
 (let ((called 0) (name (intern "G-aldorRuntimeException" "FOAM-USER")))
   (progv (list name) (list (foam:|Clos| nil (lambda (message context env)
       (declare (ignore context env)) (assert (string= message "handler")) (incf called))))
     (foam:|fiRaiseException| "handler"))
   (assert (= called 1))))'''])
        check('SBCL/supported-load-is-quiet', p.returncode == 0 and not p.stdout and not p.stderr)
        check('SBCL/legacy-helper-is-isolated', (root/'lib/foam_l_legacy_compiler.lsp').is_file())
    else:
        needed = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_LISP') == '1'
        results['SBCL/available'] = dict(passed=0, failed=int(needed), skipped=int(not needed), incomplete=0)

    if shutil.which('guile'):
        # Compare the actual native runtime, not a Python port of the hash.
        (out/'hash.c').write_text('#include "foam_c.h"\n#include <stdio.h>\n'
            'int main(void){char high[]={ (char)255, 0 };'
            'printf("%lu %lu %lu %lu\\n",(unsigned long)fiStrHash((FiWord)""),'
            '(unsigned long)fiStrHash((FiWord)"abc"),'
            '(unsigned long)fiStrHash((FiWord)"a\\0ignored"),'
            '(unsigned long)fiStrHash((FiWord)high));return 0;}\n')
        p = run('native-build', [*cc_command(), '-std=c99', '-pedantic-errors',
            '-I'+str(root/'include'), '-c', 'hash.c', '-o', 'hash.o'])
        check('native/hash-compile', p.returncode == 0 and not p.stderr)
        p = run('native-link', [*cxx_command(), 'hash.o', root/'lib/libfoam.a', '-lm', '-o', 'hash'])
        check('native/hash-link', p.returncode == 0 and not p.stderr)
        p = run('native-hash', [out/'hash'])
        check('native/hash-execute', p.returncode == 0 and not p.stderr)
        hashes = list(map(int, p.stdout.split()))
        assert len(hashes) == 4
        (out/'probes.scm').write_text('(load '+json.dumps(str(root/'lib/foam_s_loader.scm'))+')\n'+'''(define (check name value)
  (unless value (error "runtime contract failed" name))
  (display "CHECK ") (display name) (display " PASS\\n"))
(|FoamHostedDeclare| (list "|G-forwardDeclarationProbe|"))
(define declared-name (string->symbol "|G-forwardDeclarationProbe|"))
(check 'declaration-does-not-create-a-value
  (not (variable-bound? (module-variable (current-module) declared-name))))
(module-define! (current-module) declared-name 42)
(check 'real-definition-fills-declaration (= (module-ref (current-module) declared-name) 42))
(check 'foreign-output
  (equal? (call-with-output-string
    (lambda (port)
      (check 'fputc-result (= (|fiFputc| 81 port) 81))
      (check 'fputs-result (>= (|fiFputs| (|MakeLit| "abc") port) 0)))) "Qabc"))
(let ((buffer (make-string 9 #\\x)))
  (check 'format-position (= (|FormatSInt| -17 buffer 2) 5))
  (check 'format-content (equal? (substring buffer 0 5) "xx-17"))
  (check 'format-terminator (char=? (string-ref buffer 5) (integer->char 0))))
(check 'format-bounds (catch #t
  (lambda () (|FormatSInt| 123 (make-string 3) 0) #f)
  (lambda (key . args) (write args) (newline)
    (string-contains (format #f "~s" args) "FormatSInt"))))
(check 'exception-is-observable (catch #t
  (lambda () (|fiRaiseException| (|MakeLit| "expected runtime failure")) #f)
  (lambda (key . args) (write args) (newline)
    (string-contains (format #f "~s" args) "expected runtime failure"))))
(define calls 0)
(module-define! (current-module) (string->symbol "|G-aldorRuntimeException|")
  (|Clos| nil (lambda (message context env)
    (unless (equal? (lit->string message) "handler") (error "message changed"))
    (set! calls (+ calls 1)))))
(|fiRaiseException| (|MakeLit| "handler"))
(check 'real-handler-called (= calls 1))
''' + '(check \'native-hash-parity (equal? (list (|fiStrHash| (|MakeLit| "")) '
            '(|fiStrHash| (|MakeLit| "abc")) (|fiStrHash| (string #\\a (integer->char 0) #\\b)) '
            '(|fiStrHash| (string (integer->char 255) (integer->char 0)))) \'('
            + ' '.join(map(str, hashes)) + ')))\n')
        p = run('Guile-probes', ['guile', '--no-auto-compile', '-l', root/'lib/foam_s.scm', '-s', out/'probes.scm'])
        for line in p.stdout.decode('utf8', 'backslashreplace').splitlines():
            if line.startswith('CHECK ') and line.endswith(' PASS'):
                check('Guile/'+line.split()[1], True)
        check('Guile/execution-is-quiet', p.returncode == 0 and not p.stderr,
              'See retained semantic probes and expected negative diagnostics')
        # A cold real-library compilation must not borrow a previous process's
        # silent compiled cache as evidence that its diagnostics disappeared.
        work = out/'real-library'
        work.mkdir()
        shutil.copy2(src/'modernization/tests/foam-runtime-array-hosted.as', work/'smoke.as')
        p = subprocess.run([str(root/'bin/aldor'), '-Q0', '-Qno-musttail', '-Fao', 'smoke.as'],
            cwd=work, env=dict(os.environ, ALDORROOT=str(root)), capture_output=True, timeout=120)
        (work/'generate.stdout').write_bytes(p.stdout)
        (work/'generate.stderr').write_bytes(p.stderr)
        check('Guile/real-library-generation', p.returncode == 0)
        if not p.returncode:
            spec = importlib.util.spec_from_file_location('hosted_link', src/'hosted-link.py')
            hl = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(hl)
            linker = hl.HostedLinker(root, src, cache=work/'cold-cache')
            try:
                plan = linker.resolve(work/'smoke.ao')
                prepared = linker.prepare(plan, 'Guile', work, execution='compiled')
                driver = linker.driver(prepared, work,
                    '(unless (= (|CCall| |G-probe|) 42) (error "real probe result"))')
                output = linker.execute(prepared, driver)
                check('Guile/real-library-execution', b'HOSTED INIT PASS' in output)
                diagnostic = (work/'execute.stderr').read_text()
                warnings = re.findall(r'^;;;.*warning:.*$', diagnostic, re.M)
                if warnings:
                    results['Guile/real-library-warning-free'] = dict(passed=0, failed=0, skipped=0,
                        incomplete=1, reason='Cold compilation retains '+str(len(warnings))+
                        ' unresolved diagnostics: '+'; '.join(warnings))
                else:
                    check('Guile/real-library-warning-free', True)
            except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
                check('Guile/real-library-execution', False, str(error))
            commands.extend(linker.commands)
    else:
        needed = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_SCHEME') == '1'
        results['Guile/available'] = dict(passed=0, failed=int(needed), skipped=int(not needed), incomplete=0)
    counts = {k: sum(v[k] for v in results.values()) for k in ('passed', 'failed', 'skipped', 'incomplete')}
    data = dict(results=results, counts=counts, commands=commands, artifact_dir=str(out))
    encoded = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Hosted runtime warnings: '+str(counts)+' artifacts '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__ == '__main__':
    raise SystemExit(main())
