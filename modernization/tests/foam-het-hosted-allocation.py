#!/usr/bin/env python3
# foam-het-hosted-allocation.py: Run compiled SBCL and Guile D078 Het
# allocation probes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Run compiled SBCL and Guile D078 Het allocation probes."""
import json, pathlib, shutil, subprocess, tempfile, time

tests = pathlib.Path(__file__).resolve().parent
runtime = pathlib.Path(__file__).resolve().parents[2] / "aldor/lib/libfoam"
started = time.monotonic()
with tempfile.TemporaryDirectory(prefix="foam-het-alloc-") as temporary:
    work = pathlib.Path(temporary)
    sbcl = shutil.which("sbcl")
    if sbcl:
        t = time.monotonic()
        p = subprocess.run([sbcl, "--noinform", "--no-userinit", "--no-sysinit",
                            "--script", tests / "foam-het-hosted-allocation.lsp",
                            runtime / "foam_l.lsp"], capture_output=True, text=True, timeout=180)
        print("SBCL:", p.stdout, p.stderr[-1500:] if p.returncode else "", sep="\n")
        print(f"SBCL probe wall={time.monotonic()-t:.3f}s rc={p.returncode}")
        if p.returncode: raise SystemExit(p.returncode)
    else:
        print("SBCL: SKIP (not installed)")
    guile = shutil.which("guile")
    if guile:
        for name in ("foam_s.scm", "foam_s_primitives.scm", "foam_s_records.scm", "foam_s_legacy.scm"):
            shutil.copyfile(runtime / name, work / name)
        shutil.copyfile(tests / "foam-het-hosted-allocation.scm", work / "bench.scm")
        driver = work / "driver.scm"
        driver.write_text(
            "(use-modules (system base compile))\n"
            f"(load {json.dumps(str(work / 'foam_s_primitives.scm'))})\n"
            f"(compile-file {json.dumps(str(work / 'foam_s.scm'))} #:env (current-module) "
            f"#:output-file {json.dumps(str(work / 'foam_s.go'))})\n"
            f"(load-compiled {json.dumps(str(work / 'foam_s.go'))})\n"
            f"(compile-file {json.dumps(str(work / 'bench.scm'))} #:env (current-module) "
            f"#:output-file {json.dumps(str(work / 'bench.go'))})\n"
            f"(load-compiled {json.dumps(str(work / 'bench.go'))})\n")
        t = time.monotonic()
        p = subprocess.run([guile, "--no-auto-compile", "-s", driver],
                           capture_output=True, text=True, timeout=180)
        print("Guile:", p.stdout, p.stderr[-1500:] if p.returncode else "", sep="\n")
        print(f"Guile probe wall={time.monotonic()-t:.3f}s rc={p.returncode}")
        if p.returncode: raise SystemExit(p.returncode)
    else:
        print("Guile: SKIP (not installed)")
print(f"Allocation probe total wall={time.monotonic()-started:.3f}s")
