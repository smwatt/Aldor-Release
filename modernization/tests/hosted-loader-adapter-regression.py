#!/usr/bin/env python3
# hosted-loader-adapter-regression.py: Build 43.3 loader-state and real
# cross-process compiled-cache controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build 43.3 loader-state and real cross-process compiled-cache controls.

These are adapter contract fixtures. Real archive closure and Aldor initializer
execution are tested separately by hosted-archive-link-regression.py.
"""
import argparse
import json
import os
from pathlib import Path
from native_test_toolchain import sbcl_path
import re
import shutil
import subprocess
import tempfile


ADAPTER_CHECKS = (
    'source-load', 'source-definition-count', 'definitions-do-not-run-entry',
    'first-entry', 'repeated-entry', 'entry-count', 'repeated-load',
    'repeated-load-count', 'adapter-file-reload', 'adapter-reload-count',
    'fingerprint-conflict', 'profile-conflict', 'compiled-load',
    'compiled-definition-count', 'entry-failure', 'same-entry-failure',
    'failed-entry-not-retried', 'load-failure', 'same-load-failure',
    'failed-load-not-retried', 'entry-before-definition-load')


def host_string(value):
    return '"' + str(value).replace('\\', '\\\\').replace('"', '\\"') + '"'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_root', type=Path)
    parser.add_argument('source_root', type=Path)
    args = parser.parse_args()
    root, source = args.build_root.resolve(), args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='hosted-loader-adapters-', dir=scratch))
    results, commands = {}, []

    def check(name, okay, reason=''):
        results[name] = dict(passed=int(okay), failed=int(not okay), skipped=0, reason=reason)

    def run(host, label, argv, work):
        argv = list(map(str, argv))
        try:
            result = subprocess.run(argv, cwd=work, env=dict(os.environ, GUILE_AUTO_COMPILE='0'),
                                    capture_output=True, timeout=180)
            status, stdout, stderr = result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired as error:
            status, stdout = 125, error.stdout or b''
            stderr = (error.stderr or b'') + b'\nHosted adapter control timed out\n'
        except OSError as error:
            status, stdout, stderr = 125, b'', repr(error).encode()
        (work/(label+'.stdout')).write_bytes(stdout)
        (work/(label+'.stderr')).write_bytes(stderr)
        commands.append(dict(host=host, label=label, argv=argv, cwd=str(work), exit=status))
        return status, stdout, stderr

    for host, ext, program, runtime, adapter, required in (
            ('SBCL', 'lsp', 'sbcl', 'foam_l.lsp', 'foam_l_loader.lsp', 'LISP'),
            ('Guile', 'scm', 'guile', 'foam_s.scm', 'foam_s_loader.scm', 'SCHEME')):
        binary = shutil.which(program)
        if not binary:
            needed = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+required) == '1'
            results[host+'/availability'] = dict(passed=0, failed=int(needed),
                skipped=int(not needed), reason='Host unavailable; adapter/cache execution not performed')
            continue
        check(host+'/availability', True, binary)
        work = out/host
        work.mkdir()
        loader = source/'aldor/lib/libfoam'/adapter
        kernel = root/'lib'/runtime
        filename = sbcl_path if host == 'SBCL' else str
        prefix = '(load '+host_string(filename(kernel))+')\n(load '+host_string(filename(loader))+')\n'
        if host == 'SBCL': prefix += '(in-package "FOAM-USER")\n'

        def argv(driver):
            return ([binary, '--noinform', '--no-userinit', '--no-sysinit', '--script', sbcl_path(driver)]
                    if host == 'SBCL' else [binary, '--no-auto-compile', '-s', driver])

        def load_call(identity, fingerprint, path, execution='source', profile='profile'):
            return '(|FoamHostedLoad| '+' '.join(host_string(x) for x in
                (identity, fingerprint, filename(path), execution, profile))+')'

        module = ('(in-package "FOAM-USER")\n(defvar *loads* 0)\n(incf *loads*)\n(defvar *entries* 0)\n'
                  if host == 'SBCL' else
                  '(define-once loads 0)\n(set! loads (+ loads 1))\n(define-once entries 0)\n')
        first = work/('source.'+ext)
        compiled_source = work/('compiled.'+ext)
        first.write_text(module)
        compiled_source.write_text(module)
        if host == 'SBCL':
            body = '''(defvar checks 0)
(defun check (value) (assert value) (incf checks) (format t "ADAPTER CHECK ~d PASS~%" checks))
(defun fault (thunk) (handler-case (progn (funcall thunk) nil) (error (c) c)))
'''
            body += '(check '+load_call('source', 'aaa', first)+')\n'
            body += '''(check (= *loads* 1))
(check (= *entries* 0))
(check (|FoamHostedEntry| "source" (lambda () (incf *entries*))))
(check (|FoamHostedEntry| "source" (lambda () (error "must not repeat"))))
(check (= *entries* 1))
'''
            body += '(check '+load_call('source', 'aaa', first)+')\n(check (= *loads* 1))\n'
            body += '(load '+host_string(filename(loader))+')\n'
            body += '(check '+load_call('source', 'aaa', first)+')\n(check (= *loads* 1))\n'
            body += '(check (fault (lambda () '+load_call('source', 'different', first)+')))\n'
            body += '(check (fault (lambda () '+load_call('not-loaded', 'aaa', first, profile='other-profile')+')))\n'
            body += '(check '+load_call('compiled', 'bbb', compiled_source, 'compiled')+')\n(check (= *loads* 2))\n'
            body += '''(let ((one (fault (lambda () (|FoamHostedEntry| "compiled" (lambda () (incf *entries*) (error "original entry failure"))))))
      (two (fault (lambda () (|FoamHostedEntry| "compiled" (lambda () (error "new error")))))))
 (check one) (check (eq one two)) (check (= *entries* 2)))
'''
            body += '(let ((one (fault (lambda () '+load_call('missing', 'ddd', work/'missing.lsp')+')))\n'
            body += '      (two (fault (lambda () '+load_call('missing', 'ddd', first)+'))))\n'
            body += '(check one) (check (eq one two)) (check (= *loads* 2)))\n'
            body += '(check (fault (lambda () (|FoamHostedEntry| "not-loaded" (lambda () nil)))))\n'
        else:
            body = '''(define checks 0)
(define (check value) (unless value (error "check failed" checks)) (set! checks (+ checks 1)) (format #t "ADAPTER CHECK ~a PASS~%" checks))
(define (fault thunk) (catch #t (lambda () (thunk) #f) (lambda (key . args) (cons key args))))
'''
            body += '(check '+load_call('source', 'aaa', first)+')\n'
            body += '''(check (= loads 1))
(check (= entries 0))
(check (|FoamHostedEntry| "source" (lambda () (set! entries (+ entries 1)))))
(check (|FoamHostedEntry| "source" (lambda () (error "must not repeat"))))
(check (= entries 1))
'''
            body += '(check '+load_call('source', 'aaa', first)+')\n(check (= loads 1))\n'
            body += '(load '+host_string(filename(loader))+')\n'
            body += '(check '+load_call('source', 'aaa', first)+')\n(check (= loads 1))\n'
            body += '(check (fault (lambda () '+load_call('source', 'different', first)+')))\n'
            body += '(check (fault (lambda () '+load_call('not-loaded', 'aaa', first, profile='other-profile')+')))\n'
            body += '(check '+load_call('compiled', 'bbb', compiled_source, 'compiled')+')\n(check (= loads 2))\n'
            body += '''(let ((one (fault (lambda () (|FoamHostedEntry| "compiled" (lambda () (set! entries (+ entries 1)) (error "original entry failure"))))))
      (two (fault (lambda () (|FoamHostedEntry| "compiled" (lambda () (error "new error")))))))
 (check one) (check (equal? one two)) (check (= entries 2)))
'''
            body += '(let ((one (fault (lambda () '+load_call('missing', 'ddd', work/'missing.scm')+')))\n'
            body += '      (two (fault (lambda () '+load_call('missing', 'ddd', first)+'))))\n'
            body += '(check one) (check (equal? one two)) (check (= loads 2)))\n'
            body += '(check (fault (lambda () (|FoamHostedEntry| "not-loaded" (lambda () #t)))))\n'
        driver = work/('adapter-state.'+ext)
        driver.write_text(prefix+body)
        status, stdout, stderr = run(host, 'adapter-state', argv(driver), work)
        observed = [int(x) for x in re.findall(rb'^ADAPTER CHECK (\d+) PASS$', stdout, re.M)]
        for index, name in enumerate(ADAPTER_CHECKS, 1):
            check(host+'/'+name, index in observed)
        if status or observed != list(range(1, len(ADAPTER_CHECKS)+1)):
            check(host+'/state-driver-completion', False,
                  'Nonzero exit or incorrect check sequence; see retained streams')

        # Each invocation below starts a new process. Compiled reuse must survive
        # process boundaries without retaining any initialized host globals.
        cache = work/'cross-process'
        cache.mkdir()
        source_file = cache/('module.'+ext)
        source_file.write_text('(in-package "FOAM-USER")\n(defvar *cache-loads* 0)\n(incf *cache-loads*)\n'
            if host == 'SBCL' else '(define-once cache-loads 0)\n(set! cache-loads (+ cache-loads 1))\n')
        output = source_file.with_suffix('.fasl') if host == 'SBCL' else Path(str(source_file)+'.go')
        stamp = Path(str(output)+'.ao-profile')

        def cache_run(label, path, profile='first-profile'):
            text = prefix + load_call(path.stem, 'actual-ao-fingerprint', path, 'compiled', profile)+'\n'
            if path == source_file:
                text += ('(assert (= *cache-loads* 1))\n' if host == 'SBCL' else
                         '(unless (= cache-loads 1) (error "load count"))\n')
            text += '(format t "CACHE PASS~%")\n' if host == 'SBCL' else '(display "CACHE PASS\\n")\n'
            driver = cache/(label+'.'+ext)
            driver.write_text(text)
            return run(host, label, argv(driver), cache)

        status, stdout, _ = cache_run('first-process', source_file)
        check(host+'/cache/first-compile-and-load', status == 0 and b'CACHE PASS' in stdout)
        check(host+'/cache/compiled-file-exists', output.is_file())
        check(host+'/cache/AO-profile-stamp', stamp.is_file() and
              stamp.read_text().splitlines() == ['actual-ao-fingerprint', 'first-profile'])
        before = output.stat().st_mtime_ns if output.exists() else None
        status, stdout, _ = cache_run('second-process', source_file)
        check(host+'/cache/second-process-loads', status == 0 and b'CACHE PASS' in stdout)
        check(host+'/cache/second-process-reuses-output', output.exists() and
              output.stat().st_mtime_ns == before)
        status, _, _ = cache_run('changed-profile', source_file, 'second-profile')
        check(host+'/cache/new-profile-loads', status == 0)
        check(host+'/cache/new-profile-recompiles', output.exists() and
              output.stat().st_mtime_ns != before)
        check(host+'/cache/new-profile-stamp', stamp.is_file() and
              stamp.read_text().splitlines() == ['actual-ao-fingerprint', 'second-profile'])
        bad = cache/('bad.'+ext)
        bad.write_text('(defun wrong (x x) x)\n' if host == 'SBCL' else '(define (wrong x)\n')
        badload = cache/('badload.'+ext)
        badload.write_text('(error "actual top-level load failure")\n')
        for label, path in [('compile-failure', bad), ('load-failure', badload)]:
            status, stdout, stderr = cache_run(label, path)
            diagnostic = (stdout+stderr).decode('utf-8', 'backslashreplace')
            expected = ('Hosted compilation failed' if host == 'SBCL' else 'unexpected end of input') \
                if label == 'compile-failure' else 'actual top-level load failure'
            check(host+'/cache/'+label+'-propagates', 0 < status < 125 and expected in diagnostic,
                  'Expected failure diagnostics retained in '+str(cache))
            binary_file = path.with_suffix('.fasl') if host == 'SBCL' else Path(str(path)+'.go')
            check(host+'/cache/'+label+'-no-stamp', not Path(str(binary_file)+'.ao-profile').exists())

    counts = {key: sum(v.get(key, 0) for v in results.values()) for key in ('passed', 'failed', 'skipped')}
    report = dict(results=results, counts=counts, commands=commands, artifact_dir=str(out),
                  scope='Adapter state and compiled-cache contracts; not hosted library bootstrap')
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Hosted loader adapters: '+' '.join(key.upper()+'='+str(value) for key,value in counts.items()))
    print('Artifacts: '+str(out))
    return int(bool(counts['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
