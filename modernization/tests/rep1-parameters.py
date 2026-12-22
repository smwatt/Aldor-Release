#!/usr/bin/env python3
# rep1-parameters.py: Compile and execute the REP1 parameter contract as
# C99 and C++20.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Compile and execute the REP1 parameter contract as C99 and C++20."""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_root", type=Path)
    parser.add_argument("source_root", type=Path)
    args = parser.parse_args()
    root, source = args.build_root.resolve(), args.source_root.resolve()
    (root / "testout").mkdir(parents=True, exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="rep1-parameters-", dir=scratch))
    results, commands = {}, []
    for language, compiler, standard in (
        ("C99", os.environ.get("HOST_CC", "cc"), "c99"),
        ("C++20", os.environ.get("HOST_CXX", "c++"), "c++20"),
    ):
        for representation in ("LOBOX", "NANBOX"):
            key = f"{language}/{representation}"
            executable = out / f"{standard}-{representation}"
            argv = shlex.split(compiler) + [
                "-x", "c++" if language == "C++20" else "c", f"-std={standard}",
                "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                f"-DFOAM_BOX_REP=FOAM_BOX_{representation}",
                "-I" + str(source / "aldor/src"),
                str(source / "modernization/tests/rep1-parameters.c"),
                "-o", str(executable),
            ]
            for phase, command in (("compile", argv), ("execute", [str(executable)])):
                label = key + "/" + phase
                try:
                    process = subprocess.run(command, capture_output=True, text=True, timeout=60)
                    safe = label.replace("/", "-")
                    (out / (safe + ".out")).write_text(process.stdout)
                    (out / (safe + ".err")).write_text(process.stderr)
                    commands.append(dict(label=label, argv=command, exit=process.returncode))
                    match = re.fullmatch(r"REP1 parameters PASS=(\d+) FAIL=0 SKIP=0\n", process.stdout)
                    ok = process.returncode == 0 and (phase == "compile" or match is not None)
                    count = int(match[1]) if ok and phase == "execute" else 1
                    detail = (process.stderr or process.stdout)[-4000:]
                except (OSError, subprocess.TimeoutExpired) as error:
                    ok, count, detail = False, 1, str(error)
                    commands.append(dict(label=label, argv=command, error=detail))
                results[label] = dict(passed=count if ok else 0, failed=0 if ok else 1,
                                      skipped=0, detail="" if ok else detail)
                if not ok:
                    break
    report = dict(results=results, errors=[], commands=commands, artifact_dir=str(out))
    (out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    if os.environ.get("ALDOR_PRIMITIVE_RESULT_FILE"):
        Path(os.environ["ALDOR_PRIMITIVE_RESULT_FILE"]).write_text(json.dumps(report, indent=2) + "\n")
    totals = {name: sum(result[name] for result in results.values())
              for name in ("passed", "failed", "skipped")}
    print(f"REP1 parameters: PASS={totals['passed']} FAIL={totals['failed']} SKIP={totals['skipped']}")
    print("Artifacts: " + str(out))
    return int(totals["failed"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
