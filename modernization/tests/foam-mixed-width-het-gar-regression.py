#!/usr/bin/env python3
# foam-mixed-width-het-gar-regression.py: Focused D084 mixed-width Het and
# Gar transport on four FOAM backends.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused D084 mixed-width Het and Gar transport on four FOAM backends."""
from native_test_toolchain import sbcl_path, archive_group, cxx_command, native_c_compilers
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
from native_box_support import deferred_native_execution, REASON

root = pathlib.Path(sys.argv[1]).resolve()
src = pathlib.Path(sys.argv[2]).resolve()
tests = src / "modernization/tests"
aldor = root / "bin/aldor"
env = dict(os.environ, ALDORROOT=str(root))
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
out = pathlib.Path(tempfile.mkdtemp(prefix="foam-mixed-het-gar-", dir=scratch))
results = []

def run(label, argv, cwd):
    start = time.monotonic()
    try:
        p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                           capture_output=True, text=True, timeout=180)
        ok, detail = p.returncode == 0, (p.stderr or p.stdout)[-2500:]
        if deferred_native_execution(label, p):
            ok, detail = None, REASON
    except Exception as e:
        ok, detail = False, repr(e)
    elapsed = time.monotonic() - start
    results.append((label, ok, elapsed, detail if not ok else ""))
    print(f"{label}: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'} ({elapsed:.2f}s)")
    if not ok:
        print(detail)
    return ok

def check(label, ok, detail=""):
    results.append((label, ok, 0.0, detail))
    print(f"{label}: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'}")
    if not ok:
        print(detail)

def run_fixture(kind, fixture, required_ops):
  for q in (0, 3):
    work = out / f"{kind}-q{q}"
    work.mkdir()
    shutil.copyfile(tests / fixture, work / "smoke.fm")
    # Pure wire roundtrip: Q3 execution below separately exercises folding.
    if not run(f"{kind}/Q{q}/AO29-generate",
               [aldor, "-Q0", "-Fao=smoke.ao", "smoke.fm"], work):
        continue
    if not run(f"{kind}/Q{q}/AO29-text",
               [aldor, "-Q0", "-Ffm=roundtrip.fm", "smoke.ao"], work):
        continue
    if not run(f"{kind}/Q{q}/AO29-reencode",
               [aldor, "-Q0", "-Fao=roundtrip.ao", "roundtrip.fm"], work):
        continue
    if not run(f"{kind}/Q{q}/AO29-redecode",
               [aldor, "-Q0", "-Ffm=roundtrip2.fm", "roundtrip.ao"], work):
        continue
    same = (work / "roundtrip.fm").read_bytes() == (work / "roundtrip2.fm").read_bytes()
    check(f"{kind}/Q{q}/AO29-canonical-text", same,
          "decoded FOAM text changed" if not same else "")
    decoded = (work / "roundtrip.fm").read_text()
    check(f"{kind}/Q{q}/AO29-preserves-operations",
          all(op in decoded for op in required_ops), "missing operation in decoded FOAM")

    run(f"{kind}/Q{q}/interpreter",
        [aldor, f"-Q{q}", "-Ginterp", "-lfoamlib", "-laxllib", "smoke.ao"], work)
    if run(f"{kind}/Q{q}/C99-generation", [aldor, f"-Q{q}", "-Fc", "smoke.ao"], work):
        code = (work / "smoke.c").read_text()
        closure = re.search(r"extern FiClos (G_\w+_smoke);", code)
        init = re.search(r"\b(INIT__0_smoke)\(void\)", code)
        if closure and init:
            if kind == "Het":
                layout_check = ("if (((FiWord*)GRRFmt0)[0]!=0 || ((FiWord*)GRRFmt0)[1]!=1 || "
                    "((FiWord*)GRRFmt0)[2]!=2 || ((FiWord*)GRRFmt0)[3]!=4 || "
                    "((FiWord*)GRRFmt0)[4]!=8 || ((FiWord*)GRRFmt0)[5]!=16 || "
                    "((FiWord*)GRRFmt0)[6]!=32 || ((FiWord*)GRRFmt0)[7]!=48) return 2;")
            else:
                layout_check = ("if (offsetof(struct Fmt5,X0_h8)!=0 || "
                    "offsetof(struct Fmt5,X1_h16)!=2 || offsetof(struct Fmt5,X2_h32)!=4 || "
                    "offsetof(struct Fmt5,X3_h64)!=8 || offsetof(struct Fmt5,X4_h128)!=16 || "
                    "offsetof(struct Fmt5,tail)!=32 || sizeof(struct TFmt5)!=16) return 2;")
            (work / "driver.c").write_text(
                f'#include <stddef.h>\n#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;'
                f'fiInitialiseFpu();{init[1]}();'
                f'fiVoidBlock(ok,exn,((void(*)(FiEnv))'
                f'{closure[1]}->prog->fun)({closure[1]}->env));if(!ok)return 1;'
                f'{layout_check}return 0;}}\n')
            for cc, name, legacy in native_c_compilers():
                driver_source = "driver.c"
                if legacy:
                    if not run(f"{kind}/Q{q}/{name}-legacy-generation",
                               [aldor, f"-Q{q}", "-Qno-musttail", "-Fc=smoke-legacy.c", "smoke.ao"], work):
                        continue
                    (work/"driver-legacy.c").write_text((work/"driver.c").read_text().replace(
                        '#include "smoke.c"', '#include "smoke-legacy.c"'))
                    driver_source = "driver-legacy.c"
                if run(f"{kind}/Q{q}/{name}-compile",
                       [*cc, "-std=c99", "-I"+str(root/"include"), "-c", driver_source, "-o", f"{name}.o"], work):
                    libs = [*archive_group(str(root/"lib/libfoam.a"), str(root/"lib/libfoamlib.a"),
                            str(root/"lib/libaxllib.a")), "-lm", "-o", name]
                    if run(f"{kind}/Q{q}/{name}-link",
                           [*cxx_command(), f"{name}.o"] + libs, work):
                        run(f"{kind}/Q{q}/{name}-execute", [work/name], work)
        else:
            check(f"{kind}/Q{q}/C99-driver", False, "missing generated initializer/closure")

    for backend, flag, ext, exe in (("SBCL", "-Scommon", "lsp", shutil.which("sbcl")),
                                    ("Guile", "-Sscheme", "scm", shutil.which("guile"))):
        if not exe:
            check(f"{kind}/Q{q}/{backend}", False, "required hosted runtime unavailable")
            continue
        if not run(f"{kind}/Q{q}/{backend}-generation",
                   [aldor, f"-Q{q}", flag, f"-Flsp=smoke.{ext}", "smoke.ao"], work):
            continue
        if backend == "SBCL":
            driver = r'''(load (second sb-ext:*posix-argv*))(let ((s (third sb-ext:*posix-argv*)))(if (equal (fourth sb-ext:*posix-argv*) "compiled") (load (compile-file s)) (load s)))(in-package "FOAM-USER")
(defun d084-noop (&rest x) (declare (ignore x)) nil)
(setf |G-runtime| (cons #'d084-noop nil) |G-noOperation| (cons #'d084-noop nil) |G-machine| (cons #'d084-noop nil) |G-langx| (cons #'d084-noop nil) |G-rtLazyDomFrInit!| (cons #'d084-noop nil) |G-domainGetExport!| (cons #'d084-noop nil) |G-rtDelayedInit!| (cons #'d084-noop nil) |G-stdGetWordRetWord0| (cons (lambda (&rest x) (declare(ignore x)) (cons (lambda(o e)(declare(ignore e))o) nil)) nil))
(assert (null (multiple-value-list (|CCall| |G-smoke|))))(format t "D084 PASS~%")
'''
            driver_path = work / "driver.lsp"
            driver_path.write_text(driver)
            for mode in ("source", "compiled"):
                run(f"{kind}/Q{q}/SBCL-{mode}",
                    [exe, "--noinform", "--no-userinit", "--no-sysinit", "--script",
                     sbcl_path(driver_path), sbcl_path(src/"aldor/lib/libfoam/foam_l.lsp"), sbcl_path(work/"smoke.lsp"), mode], work)
        else:
            driver = r'''(use-modules (system base compile))(load (cadr (command-line)))(define source (caddr (command-line)))(if (string=? (cadddr (command-line)) "compiled") (load-compiled (compile-file source #:env (current-module) #:output-file (string-append source ".go"))) (load source))(define (noop . x) '())(define getter (cons (lambda(o e)o) '()))(for-each (lambda(x)(module-define! (current-module)(car x)(cdr x))) (list (cons '|G-runtime| (cons noop '()))(cons '|G-noOperation| (cons noop '()))(cons '|G-machine| (cons noop '()))(cons '|G-langx| (cons noop '()))(cons '|G-rtLazyDomFrInit!| (cons noop '()))(cons '|G-domainGetExport!| (cons noop '()))(cons '|G-rtDelayedInit!| (cons noop '()))(cons '|G-stdGetWordRetWord0| (cons (lambda x getter) '()))))(call-with-values (lambda()(|CCall| |G-smoke|))(lambda v (if (null? v) #t (error "initializer values" v))))(display "D084 PASS\n")
'''
            driver_path = work / "driver.scm"
            driver_path.write_text(driver)
            for mode in ("source", "compiled"):
                run(f"{kind}/Q{q}/Guile-{mode}",
                    [exe, "--no-auto-compile", "-s", driver_path,
                     src/"aldor/lib/libfoam/foam_s.scm", work/"smoke.scm", mode], work)

run_fixture("Het", "foam-het-mixed-width-transport.fm",
            ("RRFmt", "RRNew", "RRElt", "BoxHet", "UnboxHet", "IsBoxHet", "Flo128_BitcastBits128"))
run_fixture("Gar", "foam-gar-mixed-width-transport.fm",
            ("TRNew", "IRElt", "TRElt", "BoxGar", "UnboxGar", "IsBoxGar"))

elapsed = sum(x[2] for x in results)
passed = sum(x[1] is True for x in results)
failed = sum(x[1] is False for x in results)
skipped = sum(x[1] is None for x in results)
print("Artifacts:", out)
print(f"PASS={passed} FAIL={failed} SKIP={skipped} elapsed={elapsed:.2f}s")
result_file = os.getenv("ALDOR_PRIMITIVE_RESULT_FILE")
if result_file:
    rows = {label: dict(passed=int(ok is True), failed=int(ok is False), skipped=int(ok is None),
                        reason=detail if not ok else "")
            for label, ok, _, detail in results}
    pathlib.Path(result_file).write_text(json.dumps({"results": rows}))
sys.exit(bool(failed))
