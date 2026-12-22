#!/usr/bin/env python3
# foam-pair-regression.py: Focused Pair BCall source-to-FOAM and four-
# backend acceptance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused Pair BCall source-to-FOAM and four-backend acceptance."""
from native_test_toolchain import archive_group
import os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, time
from native_box_support import deferred_native_execution, REASON
from hosted_runtime_inputs import execute_source_initializer, source_linker

root, src = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
tests = src / "modernization/tests"
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
out = pathlib.Path(tempfile.mkdtemp(prefix="foam-pair-", dir=scratch))
aldor = root / "bin/aldor"
env = dict(os.environ, ALDORROOT=str(root))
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
    if not ok:
        print(detail)
    return ok

linker = source_linker(root, src, out/"hosted-cache")

for q in (0, 3):
    work = out / f"q{q}"
    work.mkdir()
    shutil.copyfile(tests / "foam-pair-regression.as", work / "smoke.as")
    label = f"Q{q}"
    if not run(f"{label}/source-to-AO29", [aldor, f"-Q{q}", "-Fao", "-Ffm=smoke.fm", "smoke.as"], work):
        continue
    foam = (work / "smoke.fm").read_text()
    required = ("Pair_New", "Pair_Car", "Pair_Cdr", "Pair_SetCar", "Pair_SetCdr",
                "BoxPair", "UnboxPair", "IsBoxPair", "BoxRec", "StoForceGC")
    ok = all(op in foam for op in required)
    results.append((f"{label}/FOAM-BCalls", ok, 0, "" if ok else "missing Pair/Box operations"))
    print(f"{label}/FOAM-BCalls: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'}")
    if not run(f"{label}/AO29-roundtrip", [aldor, "-Q0", "-Ffm=roundtrip.fm", "smoke.ao"], work):
        continue
    roundtrip = (work / "roundtrip.fm").read_text()
    ok = all(op in roundtrip for op in required)
    results.append((f"{label}/AO29-preserves-Pair", ok, 0, "" if ok else "Pair operations lost"))
    print(f"{label}/AO29-preserves-Pair: {'SKIP' if ok is None else 'PASS' if ok else 'FAIL'}")
    run(f"{label}/interpreter", [aldor, f"-Q{q}", "-Ginterp", "-lfoamlib", "smoke.ao"], work)
    if run(f"{label}/C99-generation", [aldor, f"-Q{q}", "-Fc", "smoke.ao"], work):
        cfile = work / "smoke.c"
        code = cfile.read_text()
        closure = re.search(r"extern FiClos (G_\w+_smoke);", code)
        init = re.search(r"\b(INIT__0_smoke)\(void\)", code)
        if closure and init:
            (work / "driver.c").write_text(
                f'#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;'
                f'fiInitialiseFpu();{init[1]}();fiVoidBlock(ok,exn,((void(*)(FiEnv))'
                f'{closure[1]}->prog->fun)({closure[1]}->env));return ok?0:1;}}\n')
            cc = shlex.split(os.getenv("HOST_CC", "cc"))
            cxx = shlex.split(os.getenv("HOST_CXX", "c++"))
            if run(f"{label}/C99-compile", cc + ["-std=c99", "-I" + str(root / "include"),
                    "-c", "driver.c", "-o", "driver.o"], work):
                libs = [*archive_group(str(root / "lib/libfoam.a"), str(root / "lib/libfoamlib.a"),
                        str(root / "lib/libaxllib.a")), "-lm", "-o", "driver"]
                if run(f"{label}/C99-link", cxx + ["driver.o"] + libs, work):
                    run(f"{label}/C99-execute", [work / "driver"], work)
        else:
            results.append((f"{label}/C99-driver", False, 0, "generated initializer missing"))

    try:
        plan = linker.resolve(work/"smoke.ao", archives=[root/"lib/libfoamlib.al"])
    except RuntimeError as error:
        results.append((f"{label}/hosted-dependencies", False, 0, str(error)))
        print(f"{label}/hosted-dependencies: FAIL: {error}")
        continue
    for backend, flag, ext, exe in (("SBCL", "-Scommon", "lsp", shutil.which("sbcl")),
                                    ("Guile", "-Sscheme", "scm", shutil.which("guile"))):
        if not exe:
            results.append((f"{label}/{backend}", False, 0, "runtime unavailable"))
            continue
        if not run(f"{label}/{backend}-generation", [aldor, flag, f"-Flsp=smoke.{ext}", "smoke.ao"], work):
            continue
        for mode in ("source", "compiled"):
            okay, seconds, detail = execute_source_initializer(
                linker, plan, backend, mode, work/(backend+"-"+mode))
            results.append((f"{label}/{backend}-{mode}", okay, seconds, detail))
            print(f"{label}/{backend}-{mode}: {'PASS' if okay else 'FAIL'} ({seconds:.2f}s)")
            if not okay:
                print(detail)

print("Artifacts:", out)
print(f"PASS={sum(x[1] is True for x in results)} FAIL={sum(x[1] is False for x in results)} "
      f"SKIP={sum(x[1] is None for x in results)} elapsed={sum(x[2] for x in results):.2f}s")
result_file = os.getenv("ALDOR_PRIMITIVE_RESULT_FILE")
if result_file:
    import json
    pathlib.Path(result_file).write_text(json.dumps({"results": {
        label: {"passed": int(ok is True), "failed": int(ok is False), "skipped": int(ok is None),
                "reason": detail}
        for label, ok, _, detail in results
    }}) + "\n")
sys.exit(any(x[1] is False for x in results))
