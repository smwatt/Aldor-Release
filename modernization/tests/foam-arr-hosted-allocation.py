#!/usr/bin/env python3
# foam-arr-hosted-allocation.py: Measure compiled SBCL/Guile Arr allocation
# with matched loop baselines.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Measure compiled SBCL/Guile Arr allocation with matched loop baselines."""
import json
import os
import re
from pathlib import Path
from native_test_toolchain import sbcl_path
import shutil
import shlex
import subprocess
import sys
import tempfile
import time


def run(command, label, work, commands):
    command = [str(arg) for arg in command]
    started = time.perf_counter()
    process = subprocess.run(command, capture_output=True, text=True, timeout=180)
    (work / (label + '.out')).write_text(process.stdout)
    (work / (label + '.err')).write_text(process.stderr)
    commands.append(dict(argv=command, label=label, returncode=process.returncode,
                         seconds=time.perf_counter() - started))
    print(f"{label}:")
    print(process.stdout, end="")
    if process.returncode:
        print(process.stderr[-4000:])
    print(f"{label} wall time: {time.perf_counter() - started:.3f}s")
    return process.returncode, process.stdout


def main():
    source = Path(__file__).resolve().parent
    runtime = Path(__file__).resolve().parents[2] / "aldor/lib/libfoam"
    results = {}
    work = Path(tempfile.mkdtemp(prefix="foam-arr-alloc-", dir=os.environ.get("ALDOR_GATE_SCRATCH")))
    commands = []

    def execute(command, label):
        return run(command, label, work, commands)

    def record(backend, output, rc, functional=False):
        operations = ["ANew-SInt-8", "AElt-SInt", "Set-AElt-SInt",
                      "BoxArr-existing", "UnboxArr-existing", "IsBoxArr-existing"]
        if backend == 'Guile':
            operations += ['Counter-only', 'Stats-reader-allocation-control', 'Allocating-AElt-control']
        for operation in operations:
            match = re.search(rf"^{re.escape(operation)} "+
                              (r"functional=PASS$" if functional else r"adjusted=(-?\d+)$"), output, re.M)
            if rc or not match:
                ok = False
            elif functional:
                ok = True
            else:
                amount = int(match.group(1))
                positive = operation in ('ANew-SInt-8', 'Stats-reader-allocation-control', 'Allocating-AElt-control')
                ok = amount > 0 if positive else amount == 0
            results[f"{backend}/{operation}"] = dict(
                passed=int(ok), failed=int(not ok), skipped=0)
            print(f"{backend}/{operation}: {'PASS' if ok else 'FAIL'}")

    sbcl = shutil.which("sbcl")
    if not sbcl:
        print("SBCL: SKIP (not installed)")
        for operation in ("ANew-SInt-8", "AElt-SInt", "Set-AElt-SInt",
                          "BoxArr-existing", "UnboxArr-existing", "IsBoxArr-existing"):
            results[f"SBCL/{operation}"] = dict(passed=0, failed=0, skipped=1)
    else:
        rc, output = execute([sbcl, "--dynamic-space-size", "4096", "--noinform", "--no-userinit", "--no-sysinit", "--script",
                          sbcl_path(source / "foam-arr-hosted-allocation.lsp"),
                          sbcl_path(runtime / "foam_l.lsp")], "SBCL")
        record("SBCL", output, rc)
    guile = shutil.which("guile")
    if not guile:
        print("Guile: SKIP (not installed)")
        for operation in ("ANew-SInt-8", "AElt-SInt", "Set-AElt-SInt",
                          "BoxArr-existing", "UnboxArr-existing", "IsBoxArr-existing"):
            results[f"Guile/{operation}"] = dict(passed=0, failed=0, skipped=1)
    else:
        # Retain the actual drivers, commands and both streams, even on success.
        # Installed Guile's headers are system headers, like the compiler SDK;
        # the test extension itself is checked as C++20 with warnings as errors.
        try:
            # Select the development helper beside this Guile, rather than an
            # unrelated pkg-config earlier on PATH (e.g. MacPorts/Homebrew).
            config = Path(guile).resolve().with_name('guile-config')
            if not config.is_file():
                # Debian alternatives can put the actual executable in a
                # multiarch directory and the helper beside the launcher.
                config = Path(guile).with_name('guile-config')
                rc, version = execute([guile, '-c', '(display (version))'],
                                      'Guile-version')
                if rc or not version.strip():
                    raise RuntimeError('Guile version unavailable')
                rc, banner = execute([config, '--version'], 'Guile-config-version')
                banner += (work / 'Guile-config-version.err').read_text()
                if rc or not banner.strip().endswith(' ' + version.strip()):
                    raise RuntimeError('Guile development helper version mismatch')
            options = []
            for mode in ('compile', 'link'):
                rc, output = execute([config, mode], 'Guile-flags-' + mode)
                if rc:
                    raise RuntimeError('Guile development flags unavailable')
                options += shlex.split(output)
            flags = [arg for flag in options for arg in
                     (['-isystem', flag[2:]] if flag.startswith('-I') else [flag])]
            suffix = '.dll' if sys.platform == 'cygwin' else '.so'
            extension = work / ('allocation-counter' + suffix)
            link = '-dynamiclib' if os.uname().sysname == 'Darwin' else '-shared'
            rc, _ = execute([*shlex.split(os.environ.get('HOST_CXX', 'c++')),
                              '-std=c++20', '-pedantic-errors', '-Wall', '-Wextra', '-Werror',
                              '-fPIC', link, source / 'foam-arr-allocation-counter.cpp',
                              *flags, '-o', extension], 'Guile-counter-build')
            if rc:
                raise RuntimeError('Guile allocation counter did not compile')
            for name in ("foam_s.scm", "foam_s_primitives.scm", "foam_s_records.scm", "foam_s_legacy.scm"):
                shutil.copyfile(runtime / name, work / name)
            shutil.copyfile(source / "foam-arr-hosted-allocation.scm", work / "bench.scm")
            shutil.copyfile(source / "foam-arr-hosted-functional.scm", work / "functional.scm")
            driver = work / "driver.scm"
            source_driver = work / "source-driver.scm"
            source_driver.write_text(
                f"(load {json.dumps(str(work / 'foam_s.scm'))})\n"
                f"(load {json.dumps(str(work / 'functional.scm'))})\n")
            rc, output = execute([guile, "--no-auto-compile", "-s", source_driver], "Guile-source")
            # Source evaluation has interpreter allocation overhead. Validate
            # its semantics here; retain the compiled zero-allocation contract.
            record("Guile-source", output, rc, functional=True)
            driver.write_text(
                "(use-modules (system base compile))\n"
                f"(load-extension {json.dumps(str(extension))} \"init_arr_allocation_counter\")\n"
                f"(load {json.dumps(str(work / 'foam_s_primitives.scm'))})\n"
                f"(compile-file {json.dumps(str(work / 'foam_s.scm'))} #:env (current-module) "
                f"#:output-file {json.dumps(str(work / 'foam_s.go'))})\n"
                f"(load-compiled {json.dumps(str(work / 'foam_s.go'))})\n"
                f"(compile-file {json.dumps(str(work / 'functional.scm'))} #:env (current-module) "
                f"#:output-file {json.dumps(str(work / 'functional.go'))})\n"
                f"(load-compiled {json.dumps(str(work / 'functional.go'))})\n"
                f"(compile-file {json.dumps(str(work / 'bench.scm'))} #:env (current-module) "
                f"#:output-file {json.dumps(str(work / 'bench.go'))})\n"
                f"(load-compiled {json.dumps(str(work / 'bench.go'))})\n")
            rc, output = execute([guile, "--no-auto-compile", "-s", driver], "Guile-compiled")
            record("Guile", output, rc)
        except (OSError, RuntimeError) as exc:
            print(str(exc))
            record('Guile', '', 1)
    data = dict(results=results, artifact_dir=str(work), commands=commands)
    (work / 'results.json').write_text(json.dumps(data, indent=2) + '\n')
    print('Allocation artifacts: ' + str(work))
    result_file = os.getenv("ALDOR_PRIMITIVE_RESULT_FILE")
    if result_file:
        Path(result_file).write_text(json.dumps(data, indent=2) + '\n')
    return int(any(item["failed"] for item in results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
