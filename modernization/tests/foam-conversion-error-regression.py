#!/usr/bin/env python3
# foam-conversion-error-regression.py: Run invalid float-to-integer
# conversions in isolated backend processes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Run invalid float-to-integer conversions in isolated backend processes."""
import argparse, json, os, re, shlex, subprocess, tempfile
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('build_root', type=Path)
ap.add_argument('source_root', type=Path)
ap.add_argument('--flo128-only', action='store_true', help='run only focused invalid binary128 conversions')
args = ap.parse_args()
root, src = args.build_root.resolve(), args.source_root.resolve()
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
out = Path(tempfile.mkdtemp(prefix='foam-conversion-errors-', dir=scratch))
env = dict(os.environ, ALDORROOT=str(root))
cc = shlex.split(env.get('HOST_CC', 'cc'))
cxx = shlex.split(env.get('HOST_CXX', 'c++'))

def run(argv, cwd):
    try:
        p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                           capture_output=True, text=True, timeout=180)
        return p.returncode, p.stdout, p.stderr
    except (OSError, subprocess.TimeoutExpired) as e:
        return 125, '', repr(e)

def fm_float(value, width):
    if width == 128:
        raw = value
        octets = ' '.join(str((raw >> (8*i)) & 255) for i in range(16))
        return f'(Bits128 {octets})'
    import struct
    if width == 32:
        if value == 'nan': bits = 0x7fc00000
        elif value == 'inf': bits = 0x7f800000
        elif value == '-inf': bits = 0xff800000
        else: bits = int.from_bytes(struct.pack('<f', value), 'little')
        carrier = 'SFlo'; carrier_width = 32
    else:
        if value == 'nan': bits = 0x7ff8000000000000
        elif value == 'inf': bits = 0x7ff0000000000000
        elif value == '-inf': bits = 0xfff0000000000000
        else: bits = int.from_bytes(struct.pack('<d', value), 'little')
        carrier = 'DFlo'; carrier_width = 64
    octets = ' '.join(str((bits >> (8*i)) & 255) for i in range(width//8))
    return f'(Cast {carrier} (Bits{carrier_width} {octets}))'

cases = [
    ('Flo32ToInt16', 32, 'nan'),
    ('Flo32ToNat32', 32, '-inf'),
    ('Flo64ToInt32', 64, 'nan'),
    ('Flo64ToInt32', 64, 'inf'),
    ('Flo64ToInt32', 64, '-inf'),
    ('Flo64ToInt32', 64, 2147483648.0),
    ('Flo64ToInt32', 64, -2147483649.0),
    ('Flo64ToNat32', 64, -1.5),
    ('Flo64ToNat32Sat', 64, 'nan'),
]
flo128_cases = [
    ('Flo128ToInt16', 128, 0x7fff8000000000000000000000000123), # quiet NaN
    ('Flo128ToInt32', 128, 0x7fff0000000000000000000000000000), # +infinity
    ('Flo128ToInt128', 128, 0x407e0000000000000000000000000000), # +2^127
    ('Flo128ToNat128', 128, 0xbfff0000000000000000000000000000), # -1
]
if args.flo128_only:
    cases = flo128_cases
results = []
for ci, (name, width, value) in enumerate(cases):
  for q in (0, 3):
    work = out / f'{ci:02}-{name}-Q{q}'; work.mkdir()
    arg = fm_float(value, width)
    foam = f'''(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init))
      (DDecl Consts (Decl Prog "smoke" -1 4)) (DDecl LocalEnv) (DDecl Fluids)
      (DDecl LocalEnv)) (DDef (Def (Const 0) (Prog 0 2 NOp 0 8192 0 0 0
      (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
      (Seq (BCall {name} {arg}) (Return (Values)))))
      (Def (Glo 0) (Clos (Env 0) (Const 0)))))'''
    (work/'smoke.fm').write_text(foam)
    rc, so, se = run([root/'bin/aldor', '-Fao', 'smoke.fm'], work)
    if rc:
        results.append(dict(case=name, value=str(value), q=q, backend='AO', status='FAIL', detail=so+se)); continue
    (work/'smoke.ao').exists()
    for backend in ('interpreter', 'C99', 'SBCL', 'Guile'):
      if backend == 'interpreter':
        rc, so, se = run([root/'bin/aldor', f'-Q{q}', '-laxllib', '-Ginterp', 'smoke.ao'], work)
        ok = rc != 0 and 'FOAM-CONVERSION-ERROR' in so+se
        results.append(dict(case=name, value=str(value), q=q, backend=backend, status='PASS' if ok else 'FAIL', detail=(so+se)[-500:])); continue
      if backend == 'C99':
        rc, so, se = run([root/'bin/aldor', f'-Q{q}', '-Fc', 'smoke.ao'], work)
        code = (work/'smoke.c').read_text() if rc == 0 else ''
        clos = re.search(r'extern FiClos (G_\w+_smoke);', code)
        init = re.search(r'\b(INIT__0_\w+)\(void\)', code)
        if not (rc == 0 and clos and init):
          results.append(dict(case=name, value=str(value), q=q, backend=backend, status='FAIL', detail=so+se)); continue
        (work/'driver.c').write_text(f'#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;fiInitialiseFpu();{init[1]}();fiVoidBlock(ok,exn,((void(*)(FiEnv)){clos[1]}->prog->fun)({clos[1]}->env));if(!ok){{fiUnhandledException(exn);return 1;}}return 0;}}\n')
        rc, so, se = run(cc+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'], work)
        if rc == 0: rc, so, se = run(cxx+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'], work)
        if rc == 0: rc, so, se = run([work/'driver'], work)
        ok = rc != 0 and 'FOAM-CONVERSION-ERROR' in so+se
        results.append(dict(case=name, value=str(value), q=q, backend=backend, status='PASS' if ok else 'FAIL', detail=(so+se)[-500:])); continue
      hosted = backend == 'SBCL'
      ext, target, runtime = ('lsp','common','foam_l.lsp') if hosted else ('scm','scheme','foam_s.scm')
      rc, so, se = run([root/'bin/aldor', f'-Q{q}', '-S'+target, f'-Flsp=smoke.{ext}', 'smoke.ao'], work)
      if rc:
        results.append(dict(case=name, value=str(value), q=q, backend=backend, status='FAIL', detail=so+se)); continue
      for mode in ('source','compiled'):
        if hosted:
          form=f'(load {json.dumps(str(root/"lib"/runtime))})\n'
          if mode == 'compiled': form+='(multiple-value-bind (f w e) (compile-file "smoke.lsp") (declare (ignore w)) (when e (error "compile failure")) (load f))\n'
          else: form+='(load "smoke.lsp")\n'
          form+='(in-package "FOAM-USER")\n(handler-case (progn (|CCall| |G-smoke|) (error "FOAM-UNEXPECTED-RETURN")) (error (e) (if (search "FOAM-CONVERSION-ERROR" (princ-to-string e)) (format t "CONVERSION-ERROR-PASS~%") (error e))))\n'
          (work/'driver.lsp').write_text(form); command=['sbcl','--noinform','--no-userinit','--no-sysinit','--script','driver.lsp']
        else:
          form=f'(use-modules (system base compile))\n(load {json.dumps(str(root/"lib"/runtime))})\n'
          if mode == 'compiled': form+='(load-compiled (compile-file "smoke.scm" #:env (current-module) #:output-file "smoke.go"))\n'
          else: form+='(load "smoke.scm")\n'
          form+='(catch #t (lambda () (|CCall| |G-smoke|) (error "FOAM-UNEXPECTED-RETURN")) (lambda (key . xs) (if (string-contains (format #f "~s" xs) "FOAM-CONVERSION-ERROR") (display "CONVERSION-ERROR-PASS\\n") (apply throw key xs))))\n'
          (work/'driver.scm').write_text(form); command=['guile','--no-auto-compile','-s','driver.scm']
        rc, so, se = run(command, work)
        ok = rc == 0 and 'CONVERSION-ERROR-PASS' in so
        results.append(dict(case=name, value=str(value), q=q, backend=backend+'/'+mode, status='PASS' if ok else 'FAIL', detail=(so+se)[-500:]))

fails = [x for x in results if x['status'] != 'PASS']
counts = {b:sum(x['status']=='PASS' and x['backend'].startswith(b) for x in results) for b in ('interpreter','C99','SBCL','Guile')}
normalized = {}
for i, item in enumerate(results):
    normalized[f"{item['case']}/{item['backend']}/Q{item['q']}/{i}"] = dict(
        passed=int(item['status']=='PASS'), failed=int(item['status']=='FAIL'),
        skipped=0, incomplete=0, reason=item['detail'] if item['status']!='PASS' else '')
report = dict(results=normalized, cases=results, artifact_dir=str(out))
(out/'results.json').write_text(json.dumps(report, indent=2)+'\n')
if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
    Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(report, indent=2)+'\n')
print('Conversion errors: '+' '.join(f'{k}={v} PASS' for k,v in counts.items())+f' FAIL={len(fails)}')
print('Artifacts:', out)
if fails:
    print(json.dumps(fails, indent=2))
raise SystemExit(bool(fails))
