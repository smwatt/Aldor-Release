#!/usr/bin/env python3
# foam-het-regression.py: Focused D078 direct FOAM Het four-backend
# acceptance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused D078 direct FOAM Het four-backend acceptance."""
from native_test_toolchain import sbcl_path, archive_group, cxx_command, native_c_compilers
import json, os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, time
from native_box_support import deferred_native_execution, REASON

root = pathlib.Path(sys.argv[1]).resolve()
src = pathlib.Path(sys.argv[2]).resolve()
tests = src / "modernization/tests"
aldor = root / "bin/aldor"
env = dict(os.environ, ALDORROOT=str(root))
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
out = pathlib.Path(tempfile.mkdtemp(prefix="foam-het-", dir=scratch))
results = []

def run(label, argv, cwd):
    start = time.monotonic()
    try:
        p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                           capture_output=True, text=True, timeout=180)
        ok = p.returncode == 0
        detail = (p.stderr or p.stdout)[-2500:]
        if deferred_native_execution(label, p):
            ok, detail = None, REASON
    except Exception as e:
        ok, detail = False, repr(e)
    elapsed = time.monotonic() - start
    results.append((label, ok, elapsed, detail if not ok else ""))
    print(f"{label}: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'} ({elapsed:.2f}s)")
    if not ok: print(detail)
    return ok

for q in (0, 3):
    work = out / f"q{q}"
    work.mkdir()
    shutil.copyfile(tests / "foam-het-reference-operations.fm", work / "smoke.fm")
    if not run(f"Q{q}/AO29-generate", [aldor, f"-Q{q}", "-Fao=smoke.ao", "smoke.fm"], work):
        continue
    if not run(f"Q{q}/AO29-text", [aldor, f"-Q{q}", "-Ffm=roundtrip.fm", "smoke.ao"], work):
        continue
    if not run(f"Q{q}/AO29-reencode", [aldor, f"-Q{q}", "-Fao=roundtrip.ao", "roundtrip.fm"], work):
        continue
    if not run(f"Q{q}/AO29-redecode", [aldor, f"-Q{q}", "-Ffm=roundtrip2.fm", "roundtrip.ao"], work):
        continue
    same = (work / "roundtrip.fm").read_bytes() == (work / "roundtrip2.fm").read_bytes()
    results.append((f"Q{q}/AO29-canonical-text", same, 0, "" if same else "decoded text changed"))
    print(f"Q{q}/AO29-canonical-text: {'PASS' if same else 'FAIL'}")
    text = (work / "roundtrip.fm").read_text()
    required = ("RRFmt", "RRNew", "RRElt", "BoxHet", "UnboxHet", "IsBoxHet", "StoForceGC")
    ok = all(item in text for item in required)
    results.append((f"Q{q}/AO29-preserves-Het", ok, 0, "" if ok else "missing Het operation"))
    print(f"Q{q}/AO29-preserves-Het: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'}")
    run(f"Q{q}/interpreter", [aldor, f"-Q{q}", "-Ginterp", "-lfoamlib",
                              "-laxllib", "smoke.ao"], work)
    if run(f"Q{q}/C99-generation", [aldor, f"-Q{q}", "-Fc", "smoke.ao"], work):
        code = (work / "smoke.c").read_text()
        closure = re.search(r"extern FiClos (G_\w+_smoke);", code)
        init = re.search(r"\b(INIT__0_smoke)\(void\)", code)
        if closure and init:
            (work / "driver.c").write_text(
                f'#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;'
                f'fiInitialiseFpu();{init[1]}();fiVoidBlock(ok,exn,((void(*)(FiEnv))'
                f'{closure[1]}->prog->fun)({closure[1]}->env));return ok?0:1;}}\n')
            for cc, name, legacy in native_c_compilers():
                driver_source = "driver.c"
                if legacy:
                    if not run(f"Q{q}/{name}-legacy-generation",
                               [aldor, f"-Q{q}", "-Qno-musttail", "-Fc=smoke-legacy.c", "smoke.ao"], work):
                        continue
                    (work/"driver-legacy.c").write_text((work/"driver.c").read_text().replace(
                        '#include "smoke.c"', '#include "smoke-legacy.c"'))
                    driver_source = "driver-legacy.c"
                if run(f"Q{q}/{name}-compile", [*cc, "-std=c99", "-I"+str(root/"include"),
                        "-c", driver_source, "-o", f"{name}.o"], work):
                    libs = [*archive_group(str(root/"lib/libfoam.a"), str(root/"lib/libfoamlib.a"),
                            str(root/"lib/libaxllib.a")), "-lm", "-o", name]
                    if run(f"Q{q}/{name}-link", [*cxx_command(), f"{name}.o"]+libs, work):
                        run(f"Q{q}/{name}-execute", [work/name], work)
        else:
            results.append((f"Q{q}/C99-driver", False, 0, "missing generated entry point"))

    for backend, flag, ext, exe in (("SBCL", "-Scommon", "lsp", shutil.which("sbcl")),
                                    ("Guile", "-Sscheme", "scm", shutil.which("guile"))):
        if not exe:
            results.append((f"Q{q}/{backend}", False, 0, "runtime unavailable"))
            print(f"Q{q}/{backend}: FAIL (runtime unavailable)")
            continue
        if not run(f"Q{q}/{backend}-generation", [aldor, f"-Q{q}", flag,
                f"-Flsp=smoke.{ext}", "smoke.ao"], work):
            continue
        if backend == "SBCL":
            driver = r'''(load (second sb-ext:*posix-argv*))(let ((s (third sb-ext:*posix-argv*)))(if (equal (fourth sb-ext:*posix-argv*) "compiled") (load (compile-file s)) (load s)))(in-package "FOAM-USER")
(defun het-noop (&rest x) (declare (ignore x)) nil)
(setf |G-runtime| (cons #'het-noop nil) |G-noOperation| (cons #'het-noop nil) |G-machine| (cons #'het-noop nil) |G-langx| (cons #'het-noop nil) |G-rtLazyDomFrInit| (cons #'het-noop nil) |G-domainGetExport!| (cons #'het-noop nil) |G-rtDelayedInit!| (cons #'het-noop nil) |G-stdGetWordRetWord0| (cons (lambda (&rest x) (declare(ignore x)) (cons (lambda(o e)(declare(ignore e))o) nil)) nil))
(assert (null (multiple-value-list (|CCall| |G-smoke|))))(format t "HET PASS~%")
'''
            driverPath = work / "driver.lsp"
            driverPath.write_text(driver)
            for mode in ("source", "compiled"):
                run(f"Q{q}/SBCL-{mode}", [exe, "--noinform", "--no-userinit", "--no-sysinit",
                    "--script", sbcl_path(driverPath), sbcl_path(src/"aldor/lib/libfoam/foam_l.lsp"),
                    sbcl_path(work/"smoke.lsp"), mode], work)
        else:
            driver = r'''(use-modules (system base compile))(load (cadr (command-line)))(define source (caddr (command-line)))(if (string=? (cadddr (command-line)) "compiled") (load-compiled (compile-file source #:env (current-module) #:output-file (string-append source ".go"))) (load source))(define (noop . x) '())(define getter (cons (lambda(o e)o) '()))(for-each (lambda(x)(module-define! (current-module)(car x)(cdr x))) (list (cons '|G-runtime| (cons noop '()))(cons '|G-noOperation| (cons noop '()))(cons '|G-machine| (cons noop '()))(cons '|G-langx| (cons noop '()))(cons '|G-rtLazyDomFrInit!| (cons noop '()))(cons '|G-domainGetExport!| (cons noop '()))(cons '|G-rtDelayedInit!| (cons noop '()))(cons '|G-stdGetWordRetWord0| (cons (lambda x getter) '()))))(call-with-values (lambda()(|CCall| |G-smoke|))(lambda v (if (null? v) #t (error "initializer values" v))))(display "HET PASS\\n")
'''
            driverPath = work / "driver.scm"
            driverPath.write_text(driver)
            for mode in ("source", "compiled"):
                run(f"Q{q}/Guile-{mode}", [exe, "--no-auto-compile", "-s",
                    driverPath, src/"aldor/lib/libfoam/foam_s.scm",
                    work/"smoke.scm", mode], work)

print("Artifacts:", out)
print(f"PASS={sum(row[1] is True for row in results)} FAIL={sum(row[1] is False for row in results)} "
      f"SKIP={sum(x[1] is None for x in results)} elapsed={sum(row[2] for row in results):.2f}s")
result_file = os.getenv("ALDOR_PRIMITIVE_RESULT_FILE")
if result_file:
    rows = {label: dict(passed=int(ok is True), failed=int(ok is False), skipped=int(ok is None), reason=detail)
            for label, ok, _, detail in results}
    pathlib.Path(result_file).write_text(json.dumps({"results": rows}))
sys.exit(any(row[1] is False for row in results))
