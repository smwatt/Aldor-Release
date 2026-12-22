#!/usr/bin/env python3
# foam-rec-word-transport.py: Run focused native FOAM Rec/Word transport
# cases at Q0 and Q3.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Run focused native FOAM Rec/Word transport cases at Q0 and Q3."""
import argparse
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from native_box_support import deferred_native_execution, REASON

parser = argparse.ArgumentParser()
parser.add_argument("build_root", type=pathlib.Path)
parser.add_argument("source_root", type=pathlib.Path)
parser.add_argument("--case", choices=("reduced", "full"), default="full")
args = parser.parse_args()
root, src = args.build_root.resolve(), args.source_root.resolve()
tests = src / "modernization/tests"
fixture = tests / ("foam-rec-word-transport.as" if args.case == "reduced"
                   else "foam-rec-hosted-regression.as")
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
out = pathlib.Path(tempfile.mkdtemp(prefix="foam-rec-word-", dir=scratch))
aldor = root / "bin/aldor"
env = dict(os.environ, ALDORROOT=str(root))
cc = shlex.split(os.getenv("HOST_CC", "cc"))
cxx = shlex.split(os.getenv("HOST_CXX", "c++"))
results = []

def run(label, argv, cwd):
    start = time.monotonic()
    try:
        p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                           capture_output=True, text=True, timeout=180)
        okay = p.returncode == 0
        detail = (p.stderr or p.stdout)[-1800:]
        if deferred_native_execution(label, p):
            okay, detail = None, REASON
    except Exception as error:
        okay, detail = False, repr(error)
    elapsed = time.monotonic() - start
    results.append((label, okay, elapsed))
    print(f"{label}: {'SKIP' if okay is None else 'PASS' if okay else 'FAIL'} ({elapsed:.2f}s)")
    if not okay:
        print(detail)
    return okay

for q in (0, 3):
    work = out / f"q{q}"
    work.mkdir()
    shutil.copyfile(fixture, work / "smoke.as")
    if not run(f"Q{q}/source-to-FOAM", [aldor, f"-Q{q}", "-Fao", "-Ffm=smoke.fm", "smoke.as"], work):
        continue
    foam = (work / "smoke.fm").read_text()
    if args.case == "reduced":
        # The Record constructor carries the concrete Rec through Word.
        cast = re.search(r"\(Cast\s+Word\s+\(Loc \d+\)\)", foam)
        ok = cast is not None and "(RNew " in foam and "(RElt " in foam
    else:
        ok = "(Cast Box (BCall UnboxRec" not in foam and "(Cast Word" in foam
    results.append((f"Q{q}/FOAM-transport-form", ok, 0.0))
    print(f"Q{q}/FOAM-transport-form: {'PASS' if ok else 'FAIL'}")
    if not ok:
        continue
    ao = work / "smoke.ao"
    run(f"Q{q}/interpreter", [aldor, f"-Q{q}", "-Ginterp", "-lfoamlib", ao], work)
    if run(f"Q{q}/C99-generation", [aldor, f"-Q{q}", "-Fc", ao], work):
        code = (work / "smoke.c").read_text()
        closure = re.search(r"extern FiClos (G_\w+_smoke);", code)
        init = re.search(r"\b(INIT__0_smoke)\(void\)", code)
        if closure and init:
            (work / "driver.c").write_text(
                f'#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;'
                f'fiInitialiseFpu();{init[1]}();fiVoidBlock(ok,exn,((void(*)(FiEnv))'
                f'{closure[1]}->prog->fun)({closure[1]}->env));return ok?0:1;}}\n')
            if run(f"Q{q}/C99-compile", cc + ["-std=c99", "-I" + str(root / "include"),
                    "-c", "driver.c", "-o", "driver.o"], work):
                libs = [root / "lib/libfoam.a", root / "lib/libfoamlib.a",
                        root / "lib/libaxllib.a", "-lm", "-o", "driver"]
                if run(f"Q{q}/C99-link", cxx + ["driver.o"] + libs, work):
                    run(f"Q{q}/C99-execute", [work / "driver"], work)
        else:
            results.append((f"Q{q}/C99-driver", False, 0.0))
            print(f"Q{q}/C99-driver: FAIL (initializer missing)")

passed = sum(ok is True for _, ok, _ in results)
failed = sum(ok is False for _, ok, _ in results)
skipped = sum(ok is None for _, ok, _ in results)
print(f"Artifacts: {out}")
print(f"PASS={passed} FAIL={failed} SKIP={skipped} elapsed={sum(t for _, _, t in results):.2f}s")
result_file = os.getenv("ALDOR_PRIMITIVE_RESULT_FILE")
if result_file:
    pathlib.Path(result_file).write_text(json.dumps({"results": {
        label: {"passed": int(ok is True), "failed": int(ok is False), "skipped": int(ok is None),
                "reason": REASON if ok is None else ""}
        for label, ok, _ in results
    }}))
sys.exit(int(failed != 0))
