#!/usr/bin/env python3
# c-musttail-zero-arg-tail.py: Zero-argument closure tail calls use the
# fixed-prototype compatibility helper.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Zero-argument closure tail calls use the fixed-prototype compatibility helper."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


SOURCE = r'''#pile
#include "axllib.as"
import from Boolean

invoke(f: (() -> Boolean)): Boolean == {
        z: (() -> Boolean) == f;
        z();
}

answer(): Boolean == true
main(): Boolean == invoke(answer)
if main() then print << "zero-call-ok" << newline else never
'''


def main():
    root = Path(sys.argv[1]).resolve()
    out = Path(tempfile.mkdtemp(prefix="c-musttail-zero-arg-tail-",
                                dir=os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")))
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") +
               os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    clang = os.environ.get("HOST_CC", "/usr/bin/clang")
    passed = failed = 0

    def run(label, argv, cwd):
        nonlocal passed, failed
        result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                                text=True, capture_output=True, timeout=180)
        (out / (label + ".stdout")).write_text(result.stdout)
        (out / (label + ".stderr")).write_text(result.stderr)
        (out / (label + ".status")).write_text(str(result.returncode) + "\n")
        if result.returncode:
            failed += 1
            raise AssertionError(f"{label} exit {result.returncode}: "
                                 f"{result.stdout}\n{result.stderr}")
        passed += 1
        return result

    def check(label, condition, detail):
        nonlocal passed, failed
        if not condition:
            failed += 1
            raise AssertionError(label + ": " + detail)
        passed += 1

    n3 = out / "n3v2"
    n3.mkdir()
    (n3 / "zero-call.as").write_text(SOURCE)
    run("n3-generate", [aldor, "-Qmusttail", "-Qno-cc", "-Fc",
                        "zero-call.as"], n3)
    code = (n3 / "zero-call.c").read_text()
    check("N3V2 uniform entry and legacy fallback",
          "fiCallUniform3(FiWord" in code and
          re.search(r"return \(FiWord\) fiCall0\(FiWord, T\d+\);", code) and
          not re.search(r"return \(FiWord\) fiCall\(FiWord, T\d+\);", code),
          "zero-argument tail fallback must use fiCall0")
    run("n3-strict-c99", [clang, "-std=c99", "-pedantic-errors",
                          "-Wno-deprecated-non-prototype", "-Wno-unused-value",
                          "-Wno-int-conversion", "-I" + str(root / "include"),
                          "-c", "zero-call.c", "-o", "zero-call.o"], n3)
    run("n3-build", [aldor, "-Qmusttail", "-Fx=zero-call-n3v2",
                      "-laxllib", "zero-call.as"], n3)
    n3_run = run("n3-run", [n3 / "zero-call-n3v2"], n3)
    check("N3V2 value", n3_run.stdout == "zero-call-ok\n",
          n3_run.stdout + n3_run.stderr)

    legacy = out / "legacy"
    legacy.mkdir()
    (legacy / "zero-call.as").write_text(SOURCE)
    run("legacy-generate", [aldor, "-Qno-musttail", "-Qno-cc", "-Fc",
                            "zero-call.as"], legacy)
    legacy_code = (legacy / "zero-call.c").read_text()
    check("legacy typed nullary call",
          bool(re.search(r"fiCall0\(FiWord, [^,\n]+\)", legacy_code)) and
          "fiCallUniform3" not in legacy_code and "musttail" not in legacy_code,
          "legacy mode must keep the fixed-prototype fiCall0 path")
    run("legacy-strict-c99", [clang, "-std=c99", "-pedantic-errors",
                              "-I" + str(root / "include"), "-c", "zero-call.c",
                              "-o", "zero-call.o"], legacy)
    run("legacy-build", [aldor, "-Qno-musttail", "-Fx=zero-call-legacy",
                         "-laxllib", "zero-call.as"], legacy)
    legacy_run = run("legacy-run", [legacy / "zero-call-legacy"], legacy)
    check("legacy value", legacy_run.stdout == "zero-call-ok\n",
          legacy_run.stdout + legacy_run.stderr)

    print(f"N3V2 zero-argument tail regression: {passed} PASS / "
          f"{failed} FAIL / 0 SKIP")
    print("  strict C99, uniform fcall, typed fiCall0 fallback, and runtime values")
    print("  artifacts: " + str(out))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
