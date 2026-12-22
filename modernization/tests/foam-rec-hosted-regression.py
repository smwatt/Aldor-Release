#!/usr/bin/env python3
# foam-rec-hosted-regression.py: Focused FOAM Rec hosted-layout and Box-
# identity regression.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused FOAM Rec hosted-layout and Box-identity regression."""
import importlib.util, json, os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, time
from native_test_toolchain import sbcl_path

root, src = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
tests = src / "modernization/tests"
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
out = pathlib.Path(tempfile.mkdtemp(prefix="foam-rec-", dir=scratch))
aldor = root / "bin/aldor"
env = dict(os.environ, ALDORROOT=str(root))
results = []
spec = importlib.util.spec_from_file_location('rec_foam_reader', tests / 'foam-nonassoc-backend-regression.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)

def walk(tree):
    if isinstance(tree, list):
        yield tree
        for child in tree:
            yield from walk(child)

def run(label, argv, cwd):
    started = time.monotonic()
    try:
        p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                           capture_output=True, text=True, timeout=180)
        ok = p.returncode == 0
        detail = (p.stderr or p.stdout)[-2500:]
    except Exception as error:
        ok, detail = False, repr(error)
    elapsed = time.monotonic() - started
    results.append((label, ok, elapsed))
    print(f"{label}: {'PASS' if ok else 'FAIL'} ({elapsed:.2f}s)")
    if not ok:
        print(detail)
    return ok

for q in (0, 3):
    work = out / f"q{q}"
    work.mkdir()
    shutil.copyfile(tests / "foam-rec-hosted-regression.as", work / "smoke.as")
    if not run(f"Q{q}/source-to-AO29", [aldor, f"-Q{q}", "-Fao", "-Ffm=smoke.fm", "smoke.as"], work):
        continue
    foam = (work / "smoke.fm").read_text()
    required = ("RNew", "RElt", "Set", "BoxRec", "UnboxRec", "IsBoxRec",
                "Pair_New", "BoxPair", "IsBoxPair", "StoForceGC")
    # B41.7: format numbers are local to the unit, not stable identities.
    # Resolve RMixed by all four field names/carriers, including the managed
    # child, then require its actual allocation and every field projection.
    tree = reader.read_foam(foam)
    signature = [('Bits32', 'code'), ('Bool', 'enabled'),
                 ('Bits32', 'amount'), ('Rec', 'child')]
    formats = [str(i) for i, fmt in enumerate(tree[1][1:])
               if isinstance(fmt, list) and fmt[:2] == ['DDecl', 'Records']
               and [(d[1], json.loads(d[2])) for d in fmt[2:]] == signature]
    nodes = list(walk(tree))
    okay = all(token in foam for token in required) and len(formats) == 1
    if okay:
        fmt = formats[0]
        okay = any(n == ['RNew', fmt] for n in nodes) and all(
            any(len(n) == 4 and n[:2] == ['RElt', fmt] and n[3] == str(i)
                for n in nodes) for i in range(4))
    results.append((f"Q{q}/FOAM-layout-and-Box", okay, 0.0))
    print(f"Q{q}/FOAM-layout-and-Box: {'PASS' if okay else 'FAIL'}")
    if not okay:
        continue
    if not run(f"Q{q}/AO29-roundtrip", [aldor, "-Q0", "-Ffm=roundtrip.fm", "smoke.ao"], work):
        continue
    roundtrip = (work / "roundtrip.fm").read_text()
    okay = all(token in roundtrip for token in required)
    results.append((f"Q{q}/AO29-preserves-Rec", okay, 0.0))
    print(f"Q{q}/AO29-preserves-Rec: {'PASS' if okay else 'FAIL'}")
    if run(f"Q{q}/AO29-text-to-binary", [aldor, "-Fao=from-text.ao", "roundtrip.fm"], work):
        if run(f"Q{q}/AO29-binary-to-text-again", [aldor, "-Ffm=from-text.fm", "from-text.ao"], work):
            text_again = (work / "from-text.fm").read_text()
            okay = all(token in text_again for token in required)
            results.append((f"Q{q}/AO29-text-binary-text-preserves-Rec", okay, 0.0))
            print(f"Q{q}/AO29-text-binary-text-preserves-Rec: {'PASS' if okay else 'FAIL'}")
    # Native C99/interpreter Rec controls are run by the existing Box and Pair regressions.
    hosted = (("SBCL", "-Scommon", "lsp", shutil.which("sbcl")),
              ("Guile", "-Sscheme", "scm", shutil.which("guile")))
    for backend, flag, ext, executable in hosted:
        if not executable:
            results.append((f"Q{q}/{backend}", False, 0.0))
            print(f"Q{q}/{backend}: FAIL (runtime unavailable)")
            continue
        if not run(f"Q{q}/{backend}-generation", [aldor, flag, f"-Flsp=smoke.{ext}", "smoke.ao"], work):
            continue
        if backend == "SBCL":
            driver = r'''(load (second sb-ext:*posix-argv*))(let ((s (third sb-ext:*posix-argv*)))(if (equal (fourth sb-ext:*posix-argv*) "compiled")(load (compile-file s))(load s)))(in-package "FOAM-USER")
(defun rec-test-noop (&rest x) (declare (ignore x)) nil)
(setf |G-runtime| (cons #'rec-test-noop nil) |G-noOperation| (cons #'rec-test-noop nil) |G-machine| (cons #'rec-test-noop nil) |G-langx| (cons #'rec-test-noop nil) |G-rtLazyDomFrInit| (cons #'rec-test-noop nil) |G-domainGetExport!| (cons #'rec-test-noop nil) |G-rtDelayedInit!| (cons #'rec-test-noop nil) |G-stdGetWordRetWord0| (cons (lambda (&rest x) (declare(ignore x)) (cons (lambda(o e)(declare(ignore e))o) nil)) nil))
(assert (null (multiple-value-list (|CCall| |G-smoke|))))(format t "REC PASS~%")
'''
            driver_path = work / "driver.lsp"
            driver_path.write_text(driver)
            for mode in ("source", "compiled"):
                run(f"Q{q}/SBCL-{mode}", [executable, "--noinform", "--no-userinit", "--no-sysinit",
                    "--script", sbcl_path(driver_path), sbcl_path(src / "aldor/lib/libfoam/foam_l.lsp"), sbcl_path(work / "smoke.lsp"), mode], work)
        else:
            driver = r'''(use-modules (system base compile))(load (cadr (command-line)))(define source (caddr (command-line)))(if (string=? (cadddr (command-line)) "compiled")(load-compiled (compile-file source #:env (current-module) #:output-file (string-append source ".go")))(load source))(define (noop . x) '())(define getter (cons (lambda(o e)o) '()))(for-each (lambda(x)(module-define! (current-module)(car x)(cdr x))) (list (cons '|G-runtime| (cons noop '()))(cons '|G-noOperation| (cons noop '()))(cons '|G-machine| (cons noop '()))(cons '|G-langx| (cons noop '()))(cons '|G-rtLazyDomFrInit| (cons noop '()))(cons '|G-domainGetExport!| (cons noop '()))(cons '|G-rtDelayedInit!| (cons noop '()))(cons '|G-stdGetWordRetWord0| (cons (lambda x getter) '()))))(call-with-values (lambda()(|CCall| |G-smoke|))(lambda v (if (null? v) #t (error "initializer values" v))))(display "REC PASS\n")
'''
            driver_path = work / "driver.scm"
            driver_path.write_text(driver)
            for mode in ("source", "compiled"):
                run(f"Q{q}/Guile-{mode}", [executable, "--no-auto-compile", "-s", driver_path,
                    src / "aldor/lib/libfoam/foam_s.scm", work / "smoke.scm", mode], work)

print("Artifacts:", out)
passed = sum(ok for _, ok, _ in results)
failed = len(results) - passed
print(f"PASS={passed} FAIL={failed} elapsed={sum(t for _, _, t in results):.2f}s")
result_file = os.getenv("ALDOR_PRIMITIVE_RESULT_FILE")
if result_file:
    pathlib.Path(result_file).write_text(json.dumps({"results": {
        label: {"passed": int(ok), "failed": int(not ok), "skipped": 0}
        for label, ok, _ in results
    }}))
sys.exit(int(failed != 0))
