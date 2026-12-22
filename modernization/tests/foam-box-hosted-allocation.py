#!/usr/bin/env python3
# foam-box-hosted-allocation.py: Run warmed allocation probes for the SBCL
# and Guile hosted Box helpers.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Run warmed allocation probes for the SBCL and Guile hosted Box helpers."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source_root", type=Path)
    args = ap.parse_args()
    src = args.source_root.resolve()
    tests = src / "modernization/tests"
    runtime = src / "aldor/lib/libfoam"
    started = time.perf_counter()
    failed = False

    sbcl = shutil.which("sbcl")
    if not sbcl:
        print("SBCL: SKIP (not installed)")
    else:
        t0 = time.perf_counter()
        p = subprocess.run(
            [sbcl, "--noinform", "--no-userinit", "--no-sysinit", "--script",
             tests / "foam-box-hosted-allocation.lsp", runtime / "foam_l.lsp"],
            capture_output=True, text=True, timeout=120)
        print("SBCL allocation probe (bytes per 1,000,000 calls):")
        print(p.stdout, end="")
        if p.returncode:
            print(p.stderr[-3000:])
            failed = True
        print(f"SBCL probe wall time: {time.perf_counter() - t0:.3f}s")

    guile = shutil.which("guile")
    if not guile:
        print("Guile: SKIP (not installed)")
    else:
        t0 = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="foam-box-alloc-") as td:
            work = Path(td)
            for name in ("foam_s.scm", "foam_s_primitives.scm", "foam_s_records.scm", "foam_s_legacy.scm"):
                shutil.copyfile(runtime / name, work / name)
            shutil.copyfile(tests / "foam-box-hosted-allocation.scm",
                            work / "foam-box-hosted-allocation.scm")
            driver = work / "driver.scm"
            driver.write_text(
                "(use-modules (system base compile))\n"
                f"(load {json.dumps(str(work / 'foam_s_primitives.scm'))})\n"
                f"(compile-file {json.dumps(str(work / 'foam_s.scm'))} #:env (current-module) "
                f"#:output-file {json.dumps(str(work / 'foam_s.go'))})\n"
                f"(load-compiled {json.dumps(str(work / 'foam_s.go'))})\n"
                f"(compile-file {json.dumps(str(work / 'foam-box-hosted-allocation.scm'))} "
                f"#:env (current-module) #:output-file {json.dumps(str(work / 'bench.go'))})\n"
                f"(load-compiled {json.dumps(str(work / 'bench.go'))})\n")
            p = subprocess.run([guile, "--no-auto-compile", "-s", driver],
                               capture_output=True, text=True, timeout=180)
        print("Guile compiled-runtime allocation probe (bytes per 1,000,000 calls):")
        print(p.stdout, end="")
        if p.returncode:
            print(p.stderr[-4000:])
            failed = True
        print(f"Guile probe wall time: {time.perf_counter() - t0:.3f}s")

    print(f"Allocation benchmark wall time: {time.perf_counter() - started:.3f}s")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
