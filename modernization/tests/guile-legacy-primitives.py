#!/usr/bin/env python3
# guile-legacy-primitives.py: Legacy Machine contracts: exact model, actual
# native ABI and hosted execution.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Legacy Machine contracts: exact model, actual native ABI and hosted execution.

Native boundary defects are recorded as observations, never used as numerical
oracles. Unsupported preinverse computation is tested as an explicit rejection.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
from native_test_toolchain import sbcl_path, cc_command, cxx_command


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    tests = src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='guile-legacy-', dir=scratch))
    results, commands, observations, matrix = {}, [], [], []

    def check(name, ok, reason=''):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0, incomplete=0, reason=reason)

    def run(name, argv, work=out):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, capture_output=True, timeout=120,
                env=dict(os.environ, ALDORROOT=str(root), GUILE_AUTO_COMPILE='0', LC_ALL='C'))
        except subprocess.TimeoutExpired as error:
            p = subprocess.CompletedProcess(argv, 124, error.stdout or b'',
                (error.stderr or b'')+b'\nTest process timed out after 120 seconds\n')
        except OSError as error:
            p = subprocess.CompletedProcess(argv, 125, b'', str(error).encode())
        (work/(name+'.stdout')).write_bytes(p.stdout)
        (work/(name+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    p = run('native-compile', [*cc_command(), '-std=c99', '-pedantic-errors',
        '-I'+str(root/'include'), '-c', tests/'guile-legacy-native.c', '-o', 'native.o'])
    check('native/compile', p.returncode == 0 and not p.stderr)
    p = run('native-link', [*cxx_command(), 'native.o', root/'lib/libfoam.a', '-lm', '-o', 'native'])
    check('native/link', p.returncode == 0 and not p.stderr)
    p = run('native-execute', [out/'native'])
    check('native/execute', p.returncode == 0 and not p.stderr)
    native = p.stdout.decode().splitlines()
    code, names = [], []

    def assert_scm(name, expression):
        assert name not in names
        names.append(name)
        code.append('(check '+json.dumps(name)+' '+expression+')')

    def string(text):
        return '(list->string (map integer->char \'('+' '.join(str(ord(c)) for c in text)+')))'

    def decode(width, bits):
        return struct.unpack('>f' if width == 32 else '>d', bits.to_bytes(width//8, 'big'))[0]

    def encode(width, value):
        return int.from_bytes(struct.pack('>f' if width == 32 else '>d', value), 'big')

    def rounded(x, mode):
        q = math.trunc(x)
        return [q, q+(1 if x > 0 else -1)*int(abs(x-q) > Fraction(1, 2)),
                math.ceil(x), math.floor(x), q][mode]

    samples = {32:set(), 64:set()}
    scans = ['', ' ', 'junk', '  -junk', '+12tail', '-0', '  00123rest',
        '9'*38, '-'+'9'*38, '1.25tail', '1e999', '-1e-999', '0x1.8p2tail',
        'inf', 'nan', '7\0ignored']
    for line in native:
        row = line.split()
        if row[0] in ('F', 'R', 'T'):
            width, bits = map(int, row[1:3])
            samples[width].add(bits)
            x = Fraction.from_float(decode(width, bits))
            expected = (encode(width, float(x-math.trunc(x))) if row[0] == 'F' else
                        rounded(x, int(row[3])) if row[0] == 'R' else math.trunc(x))
            actual = int(row[-1])
            if actual != expected:
                observations.append(dict(kind='native-boundary-defect', operation=row[0],
                    width=width, bits=bits, mode=int(row[3]) if row[0]=='R' else None,
                    native=actual, exact_model=expected))
        elif row[0] in ('I', 'B', 'S', 'D'):
            kind, index, value, end = row[0], *map(int, row[1:])
            op = dict(I='ScanSInt', B='ScanBInt', S='ScanSFlo', D='ScanDFlo')[kind]
            for offset in (0, 2):
                call = '(|'+op+'| '+string('x'*offset+scans[index])+' '+str(offset)+')'
                compare = '(= (car r) '+str(value)+')'
                carrier = '(exact-integer? (car r))'
                if kind in ('S', 'D'):
                    carrier = '(and (real? (car r)) (inexact? (car r)))'
                    width = 32 if kind == 'S' else 64
                    x = decode(width, value)
                    compare = ('(nan? (car r))' if math.isnan(x) else
                               '(= (|FoamFloat'+str(width)+'Bits| (car r)) '+str(value)+')')
                assert_scm(f'{op}/{index}/offset{offset}',
                    '(let ((r (call-with-values (lambda () '+call+') list))) '
                    '(and (= (length r) 2) '+carrier+' '+compare+
                    ' (exact-integer? (cadr r)) (= (cadr r) '+str(end+offset)+')))')
        elif row[0] == 'P':
            _, bits, end, text = row
            assert_scm('FormatSFlo/'+bits,
                '(let* ((b (make-string 96 #\\~)) (v (|FoamBitsFloat32| '+bits+')) '
                '(end (|FormatSFlo| v b 2))) (and (= end '+end+') '
                '(equal? (substring b 2 end) '+json.dumps(text)+') '
                '(char=? (string-ref b end) #\\nul) (char=? (string-ref b (+ end 1)) #\\~) '
                '(char=? (string-ref b 0) #\\~)))')
        elif row[0] == 'E':
            native_rte, native_os, long_size, ptr_size = map(int, row[1:])
            assert_scm('platform/OS-native', '(= (|PlatformOS|) '+str(native_os)+')')
            assert_scm('platform/Guile-unassigned-RTE', '(= (|PlatformRTE|) 0)')
            check('native/platform-carriers', native_rte == 1 and long_size == ptr_size)
        elif row[0] == 'U':
            observations.append(dict(kind='native-unsupported-placeholder', operation='SIntTimesModInv',
                result=int(row[1]), numerical_oracle=False))
    check('native/no-boundary-defects', not any(
        row['kind'] == 'native-boundary-defect' for row in observations))
    # Fixed seed covers both signs, exponent extremes and large exact BInts.
    for width in (32, 64):
        state = 0x434c2026
        for _ in range(32):
            state = (state*6364136223846793005+1442695040888963407) & ((1<<width)-1)
            if math.isfinite(decode(width, state)):
                samples[width].add(state)
        for bits in sorted(samples[width]):
            x = Fraction.from_float(decode(width, bits))
            value = '(|FoamBitsFloat'+str(width)+'| '+str(bits)+')'
            op = 'SFlo' if width == 32 else 'DFlo'
            for mode in range(5):
                assert_scm(f'{op}Round/{bits}/{mode}',
                    '(let ((n (|'+op+'Round| '+value+' '+str(mode)+'))) '
                    '(and (exact-integer? n) (= n '+str(rounded(x, mode))+')))')
            assert_scm(f'{op}Truncate/{bits}',
                '(let ((n (|'+op+'Truncate| '+value+'))) '
                '(and (exact-integer? n) (= n '+str(math.trunc(x))+')))')
            assert_scm(f'{op}Fraction/{bits}',
                '(let ((r (|'+op+'Fraction| '+value+'))) (and (real? r) (inexact? r) '
                '(= (|FoamFloat'+str(width)+'Bits| r) '
                +str(encode(width, float(x-math.trunc(x))))+')))')
    for value in (0, 1, -1, 1<<200, -(10**150+73)):
        text = str(value)
        assert_scm('FormatBInt/'+text,
            '(let ((b (make-string 192 #\\~))) (let ((end (|FormatBInt| '+text+' b 2))) '
            '(and (= end '+str(2+len(text))+') (equal? (substring b 2 end) '+json.dumps(text)+') '
            '(char=? (string-ref b 0) #\\~) (char=? (string-ref b end) #\\nul) '
            '(char=? (string-ref b (+ end 1)) #\\~))))')
    assert_scm('SFlo/input-is-rounded-to-binary32',
        '(and (= (|SFloTruncate| 16777217.0) 16777216) '
        '(= (|SFloFraction| 1.0000000000000002) 0.0))')
    assert_scm('FormatBInt/exact-capacity', '(let ((b (string #\\x #\\x #\\x #\\nul))) '
        '(and (= (|FormatBInt| 12 b 1) 3) (equal? b (string #\\x #\\1 #\\2 #\\nul))))')
    for op in ('ScanSInt', 'ScanBInt', 'ScanSFlo', 'ScanDFlo'):
        for offset in (-1, 4, Fraction(1, 2)):
            assert_scm(op+'/invalid-offset/'+str(offset),
                '(rejected '+json.dumps(op)+' (lambda () (|'+op+'| "12" '+str(offset)+')))')
        assert_scm(op+'/nonbyte', '(rejected '+json.dumps(op)+' (lambda () (|'+op+
            '| (string (integer->char 256)) 0)))')
        position = 5 if op in ('ScanSInt', 'ScanBInt') else 9
        assert_scm(op+'/offset-after-earlier-NUL',
            '(equal? (call-with-values (lambda () (|'+op+'| '+string('\0xx17junk')+
            ' 3)) list) \'('+('17.0' if op in ('ScanSFlo','ScanDFlo') else '17')+
            ' '+str(position)+'))')
    for op in ('FormatBInt', 'FormatSFlo'):
        value = '123' if op == 'FormatBInt' else '123.0'
        buf = string('x\0xxxx')
        assert_scm(op+'/bounds-atomic', '(let ((b '+buf+')) '
            '(and (rejected '+json.dumps(op)+' (lambda () (|'+op+'| '+value+' b 0))) '
            '(equal? b '+buf+')))')
    for op in ('SFloRound', 'DFloRound', 'SFloTruncate', 'DFloTruncate', 'SFloFraction', 'DFloFraction'):
        for value in ('+inf.0', '-inf.0', '+nan.0'):
            call = '(|'+op+'| '+value+(' 0' if op.endswith('Round') else '')+')'
            assert_scm(op+'/reject/'+value, '(rejected '+json.dumps(op)+' (lambda () '+call+'))')
    for op in ('SFloRound', 'DFloRound'):
        for mode in (-1, 5, Fraction(1, 2)):
            assert_scm(op+'/mode/'+str(mode), '(rejected '+json.dumps(op)+
                ' (lambda () (|'+op+'| 1.0 '+str(mode)+')))')
    assert_scm('pointer/null', '(and (= (|PtrToSInt| nil) 0) (null? (|SIntToPtr| 0)) '
        '(|PtrEQ| nil (make-pointer 0)) (|PtrEQ| (make-pointer 0) nil) '
        '(|PtrIsNil| (make-pointer 0)) (not (|PtrNE| nil (make-pointer 0))) '
        '(not (|PtrIsNil| (make-pointer 1))) (not (|PtrIsNil| (vector 0))) '
        '(let ((calls 0)) (and (|PtrIsNil| (begin (set! calls (+ calls 1)) (make-pointer 0))) '
        '(= calls 1))))')
    address_bit = min(40, long_size*8-2)
    for value in (1, -1, 1<<address_bit, -(1<<address_bit)):
        assert_scm('pointer/address/'+str(value), '(= (|PtrToSInt| (|SIntToPtr| '+str(value)+')) '+str(value)+')')
    assert_scm('pointer/distinct-wrappers-same-address', '(|PtrEQ| (make-pointer 17) (make-pointer 17))')
    for value in ('(vector 1)', '(list 1)', '"abc"', '(lambda () 1)'):
        assert_scm('pointer/protected/'+value, '(rejected "PtrToSInt" (lambda () (|PtrToSInt| '+value+')))')
    assert_scm('pointer/range',
        '(let* ((limit (ash 1 '+str(long_size*8-1)+')) (lo (- limit)) (hi (- limit 1))) '
        '(and (rejected "SIntToPtr" (lambda () (|SIntToPtr| limit))) '
        '(rejected "SIntToPtr" (lambda () (|SIntToPtr| (- lo 1)))) '
        '(= (|PtrToSInt| (|SIntToPtr| lo)) lo) (= (|PtrToSInt| (|SIntToPtr| hi)) hi)))')
    assert_scm('pointer/live-native-allocation', '''(let* (
        (lib (if (string-suffix? "-cygwin" %host-type)
                 (dynamic-link "/usr/bin/cygwin1.dll")
                 (dynamic-link)))
        (allocate (pointer->procedure '* (dynamic-func "malloc" lib) (list size_t)))
        (release (pointer->procedure void (dynamic-func "free" lib) (list '*)))
        (p (allocate 32)))
      (dynamic-wind (lambda () #t)
        (lambda () (let ((address (|PtrToSInt| p))) (gc)
          (and (not (zero? address)) (|PtrEQ| p (|SIntToPtr| address)))))
        (lambda () (release p))))''')
    assert_scm('SIntTimesModInv/explicit-unsupported',
        '(rejected "unsupported native preinverse" (lambda () (|SIntTimesModInv| 3 5 7 (/ 1.0 7.0))))')
    for op, expr in (
        ('SFloRound', '(|SFloRound| (effect 1 2.5) (effect 2 1))'),
        ('DFloRound', '(|DFloRound| (effect 1 2.5) (effect 2 1))'),
        ('FormatBInt', '(|FormatBInt| (effect 1 123) (effect 2 (make-string 16 #\\x)) (effect 3 0))'),
        ('FormatSFlo', '(|FormatSFlo| (effect 1 1.25) (effect 2 (make-string 16 #\\x)) (effect 3 0))'),
        *[(op, '(call-with-values (lambda () (|'+op+'| (effect 1 "125") (effect 2 0))) list)')
          for op in ('ScanSInt','ScanBInt','ScanSFlo','ScanDFlo')],
        ('preinverse', '(rejected "unsupported" (lambda () (|SIntTimesModInv| '
                      '(effect 1 3) (effect 2 5) (effect 3 7) (effect 4 0.14))))')):
        count = 4 if op == 'preinverse' else 3 if op.startswith('Format') else 2
        assert_scm('operand-order/'+op, '(begin (set! effects \'()) '+expr+
            ' (equal? effects \'('+' '.join(map(str, range(1, count+1)))+')))')
    preamble = r'''
(define (check name okay)
  (unless okay (error "legacy contract failed" name))
  (display "CHECK ") (display name) (newline))
(define (rejected text thunk)
  (catch #t (lambda () (thunk) #f)
    (lambda (key . args)
      (format (current-error-port) "EXPECTED ~a: ~s~%" text args)
      (and (string-contains (format #f "~s" args) text) #t))))
(define effects '())
(define (effect marker value) (set! effects (append effects (list marker))) value)
'''
    # Separate procedures keep a large literal test inventory from becoming one
    # enormous top-level compilation unit; host compiler checks stay enabled.
    batches = [code[i:i+40] for i in range(0, len(code), 40)]
    body = '\n'.join('(define (batch-'+str(i)+')\n'+'\n'.join(batch)+')'
                     for i, batch in enumerate(batches))
    body += '\n'+'\n'.join('(batch-'+str(i)+')' for i in range(len(batches)))+'\n'
    (out/'semantics.scm').write_text(preamble+body)
    (out/'driver.scm').write_text('(use-modules (system base compile))\n'
        '(load '+json.dumps(str(root/'lib/foam_s.scm'))+')\n'
        '(if (equal? (cadr (command-line)) "compiled")\n'
        ' (load-compiled (compile-file '+json.dumps(str(out/'semantics.scm'))+
        ' #:env (current-module) #:output-file '+json.dumps(str(out/'semantics.go'))+'))\n'
        ' (load '+json.dumps(str(out/'semantics.scm'))+'))\n')
    for mode in ('source', 'compiled'):
        p = run('Guile-'+mode, ['guile', '--no-auto-compile', '-s', out/'driver.scm', mode])
        passed = p.stdout.decode().splitlines()
        for name in names:
            check('Guile/'+mode+'/'+name, 'CHECK '+name in passed)
        # Expected negative errors remain in stderr; every other diagnostic fails.
        extra = [s for s in p.stderr.decode().splitlines() if not s.startswith('EXPECTED ')]
        check('Guile/'+mode+'/execution', p.returncode == 0 and not extra, '\n'.join(extra))
    # Only the Common Lisp operations that actually exist are comparators.
    # Its reader/printer dialect differs outside these shared exact examples.
    cl = '''(in-package "FOAM-USER")
(defun check (name okay)
  (assert okay) (format t "CHECK ~a~%" name))
(let ((buffer (make-string 96 :initial-element #\\~)))
 (check "FormatBInt" (and (= (|FormatBInt| 12345678901234567890 buffer 2) 22)
  (string= (subseq buffer 2 22) "12345678901234567890") (zerop (char-code (char buffer 22))))))
(let ((buffer (make-string 96 :initial-element #\\~)))
 (check "FormatSFlo" (and (= (|FormatSFlo| 3.5 buffer 2) 5) (string= (subseq buffer 2 5) "3.5"))))
'''
    for op in ('ScanSInt','ScanBInt','ScanSFlo','ScanDFlo'):
        cl += '(check "'+op+'" (equalp (multiple-value-list (|'+op+'| "123" 0)) \'(123 3)))\n'
    (out/'shared.lsp').write_text('(load '+json.dumps(sbcl_path(root/'lib/foam_l.lsp'))+')\n'+cl)
    p = run('SBCL-shared', ['sbcl', '--dynamic-space-size', '4096', '--noinform', '--no-userinit',
        '--no-sysinit', '--script', sbcl_path(out/'shared.lsp')])
    for name in ('FormatBInt','FormatSFlo','ScanSInt','ScanBInt','ScanSFlo','ScanDFlo'):
        check('SBCL/shared-value/'+name, ('CHECK '+name+'\n').encode() in p.stdout,
              'Value/end only; the historical Lisp reader is not a typed C scanner')
    check('SBCL/shared/execution', p.returncode == 0 and not p.stderr)
    # Real generated fixtures: AO roundtrip, native C99/interpreter and both
    # Guile execution modes, independently in each optimizer/rollback profile.
    fixtures = ['guile-legacy-rounding', 'foam-legacy-format-BInt', 'foam-legacy-format-SFlo',
                'foam-legacy-legacy-array-scan', 'foam-legacy-legacy-ptrcasts',
                'guile-legacy-boundaries', 'guile-legacy-unsupported']
    (out/'reject-driver.scm').write_text(r'''
(use-modules (system base compile) (ice-9 format))
(define arguments (cdr (command-line)))
(load (car arguments))
(define source (cadr arguments))
(if (equal? (caddr arguments) "compiled")
    (load-compiled (compile-file source #:env (current-module)
      #:output-file (string-append source ".go")))
    (load source))
(unless (catch #t (lambda () (|CCall| |G-smoke|) #f)
    (lambda (key . args)
      (format #t "EXPECTED ~s~%" args)
      (string-contains (format #f "~s" args) "SIntTimesModInv: unsupported native preinverse operation")))
  (error "preinverse rejection missing or incorrect"))
(display "S5 EXPECTED REJECTION PASS\n")
''')
    for profile in ('modern', 'historical'):
        flags = ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new'] if profile == 'modern' else [
            '-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new']
        for q in (0, 3):
            for fixture in fixtures:
                label = f'{profile}/Q{q}/{fixture}'
                work = out/label
                work.mkdir(parents=True)
                shutil.copyfile(tests/(fixture+'.fm'), work/'smoke.fm')
                p = run('AO-write', [root/'bin/aldor', f'-Q{q}', *flags, '-Wcheck',
                    '-Fao=smoke.ao', '-Ffm=roundtrip.fm', 'smoke.fm'], work)
                generated = p.returncode == 0 and not p.stdout and not p.stderr and (work/'smoke.ao').is_file()
                check(label+'/AO-write', generated)
                if not generated:
                    continue
                # Retain the input without the compiler's deliberate warning
                # about a same-basename source becoming older than this AO.
                (work/'smoke.fm').rename(work/'original-input.fm')
                p = run('AO-read', [root/'bin/aldor', f'-Q{q}', *flags, '-Wcheck',
                    '-Sscheme', '-Flsp=smoke.scm', 'smoke.ao'], work)
                check(label+'/AO-read', p.returncode == 0 and not p.stdout and not p.stderr and (work/'smoke.scm').is_file())
                native_control = fixture not in ('guile-legacy-boundaries','guile-legacy-unsupported')
                if native_control:
                    p = run('interpreter', [root/'bin/aldor', f'-Q{q}', *flags, '-Ginterp', 'smoke.ao'], work)
                    check(label+'/interpreter', p.returncode == 0 and not p.stderr)
                for mode in ('source', 'compiled'):
                    negative = fixture == 'guile-legacy-unsupported'
                    driver = out/'reject-driver.scm' if negative else tests/'guile-s5-driver.scm'
                    p = run('Guile-'+mode, ['guile', '--no-auto-compile', '-s', driver,
                        root/'lib/foam_s.scm', work/'smoke.scm', mode], work)
                    marker = b'S5 EXPECTED REJECTION PASS' if negative else b'S5 PASS'
                    ok = p.returncode == 0 and not p.stderr and marker in p.stdout
                    check(label+'/Guile-'+mode, ok)
                    matrix.append(dict(profile=profile, q=q, fixture=fixture, host='Guile', mode=mode,
                                       status='PASS' if ok else 'FAIL',
                                       validation='expected rejection' if negative else 'numeric execution'))
                if not native_control:
                    continue
                p = run('C-generate', [root/'bin/aldor', f'-Q{q}', *flags, '-Qno-musttail', '-Fc=smoke.c', 'smoke.ao'], work)
                generated = p.returncode == 0 and not p.stdout and not p.stderr and (work/'smoke.c').is_file()
                check(label+'/C-generation', generated)
                if not generated:
                    continue
                c = (work/'smoke.c').read_text()
                clos = re.search(r'extern FiClos (G_\w+_smoke);', c)[1]
                answer = re.search(r'extern FiSInt (G_\w+_answer);', c)[1]
                init = re.search(r'\b(INIT__0_\w+)\(void\)', c)[1]
                (work/'driver.c').write_text('#include "smoke.c"\nint main(void){'+init+'();'
                    '((void (*)(FiEnv))'+clos+'->prog->fun)('+clos+'->env);return '+answer+'==42?0:1;}\n')
                p = run('C-compile', [*cc_command(), '-std=c99', '-pedantic-errors', '-I'+str(root/'include'),
                    '-c', 'driver.c', '-o', 'driver.o'], work)
                check(label+'/C-compile', p.returncode == 0 and not p.stderr)
                p = run('C-link', [*cxx_command(), 'driver.o', root/'lib/libaxllib.a',
                    root/'lib/libfoam.a', root/'lib/libfoamlib.a', '-lm', '-o', 'driver'], work)
                check(label+'/C-link', p.returncode == 0 and not p.stderr)
                p = run('C-execute', [work/'driver'], work)
                check(label+'/C-execute', p.returncode == 0 and not p.stderr)
    data = dict(results=results, commands=commands, native_observations=observations, matrix=matrix,
        artifact_dir=str(out), compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),
        runtime_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'lib').glob('foam_s*.scm')})
    data['counts'] = {key:sum(r[key] for r in results.values()) for key in ('passed','failed','skipped','incomplete')}
    encoded = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Guile legacy primitives: '+str(data['counts'])+' artifacts '+str(out))
    return int(bool(data['counts']['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
