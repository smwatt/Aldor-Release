#!/usr/bin/env python3
# c-musttail-result-arity.py: N3V2 generic-call result count follows the
# FOAM result format.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""N3V2 generic-call result count follows the FOAM result format."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


SOURCE = r'''#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
Identity(T: Type): with { id: T -> T } == add { id(x: T): T == x }
import from Identity(SI)
main(): SI == id(42)
print << main() << newline
'''


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    out = Path(tempfile.mkdtemp(prefix="c-musttail-result-arity-",
                                dir=os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")))
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") +
               os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    clang = os.environ.get("HOST_CC", "/usr/bin/clang")
    cases = []

    def run(name, argv, cwd):
        result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                                text=True, capture_output=True, timeout=180)
        (out / (name + ".out")).write_text(result.stdout)
        (out / (name + ".err")).write_text(result.stderr)
        (out / (name + ".status")).write_text(str(result.returncode) + "\n")
        cases.append((name, result.returncode == 0,
                      result.stdout + result.stderr))
        return result

    def check(name, ok, detail=""):
        cases.append((name, bool(ok), detail))

    n3 = out / "n3v2"
    n3.mkdir()
    (n3 / "identity.as").write_text(SOURCE)
    generated = run("n3v2-generate", [aldor, "-Qmusttail", "-Qno-cc",
                                      "-Fc", "identity.as"], n3)
    if generated.returncode == 0 and (n3 / "identity.c").is_file():
        ctext = (n3 / "identity.c").read_text()
        definition = re.search(
            r"(?m)^#define fiCallUniform3Multi_2_2\(fn,a0,a1,t0,t1,r0,r1\)",
            ctext)
        invocation = re.search(
            r"fiCallUniform3Multi_2_2\([^\n]*&[^,\n]+,[^,\n]+\)", ctext)
        check("N3V2 macro has two logical result types and destinations",
              bool(definition), "expected fiCallUniform3Multi_2_2 signature")
        check("N3V2 cache-check call uses two-result helper",
              bool(invocation) and "fiCallUniform3Multi_2_1" not in ctext,
              "the generic Identity constructor lowers rtCacheCheck as Ptr, Boolean")
        strict = run("n3v2-strict-c99", [clang, "-std=c99", "-pedantic-errors",
                                         "-Wno-deprecated-non-prototype",
                                         "-Wno-unused-value", "-Wno-int-conversion",
                                         "-I" + str(root / "include"), "-c",
                                         "identity.c", "-o", "identity.o"], n3)
    else:
        check("N3V2 macro has two logical result types and destinations", False,
              generated.stdout + generated.stderr)
        check("N3V2 cache-check call uses two-result helper", False,
              "C generation did not produce identity.c")
        strict = None

    built = run("n3v2-build", [aldor, "-Qmusttail", "-Fx=identity-n3v2",
                               "-laxllib", "identity.as"], n3)
    if built.returncode == 0:
        executed = run("n3v2-execute", [n3 / "identity-n3v2"], n3)
        check("N3V2 returned value", executed.returncode == 0 and
              executed.stdout == "42\n", executed.stdout + executed.stderr)
    else:
        check("N3V2 returned value", False, built.stdout + built.stderr)

    legacy = out / "legacy"
    legacy.mkdir()
    (legacy / "identity.as").write_text(SOURCE)
    generated_legacy = run("legacy-generate", [aldor, "-Qno-musttail",
                                               "-Qno-cc", "-Fc", "identity.as"], legacy)
    if generated_legacy.returncode == 0 and (legacy / "identity.c").is_file():
        ltext = (legacy / "identity.c").read_text()
        check("legacy profile retains typed call lowering",
              "fiCallUniform3Multi_" not in ltext and "musttail" not in ltext,
              "-Qno-musttail must not select N3V2 helper macros")
        strict_legacy = run("legacy-strict-c99", [clang, "-std=c99",
                                                   "-pedantic-errors",
                                                   "-I" + str(root / "include"), "-c",
                                                   "identity.c", "-o", "identity.o"], legacy)
    else:
        check("legacy profile retains typed call lowering", False,
              generated_legacy.stdout + generated_legacy.stderr)
        strict_legacy = None
    legacy_built = run("legacy-build", [aldor, "-Qno-musttail",
                                        "-Fx=identity-legacy", "-laxllib",
                                        "identity.as"], legacy)
    if legacy_built.returncode == 0:
        legacy_run = run("legacy-execute", [legacy / "identity-legacy"], legacy)
        check("legacy returned value", legacy_run.returncode == 0 and
              legacy_run.stdout == "42\n", legacy_run.stdout + legacy_run.stderr)
    else:
        check("legacy returned value", False,
              legacy_built.stdout + legacy_built.stderr)

    failed = [case for case in cases if not case[1]]
    passed = len(cases) - len(failed)
    print(f"N3V2 result-arity regression: {passed} PASS / {len(failed)} FAIL / 0 SKIP")
    print("  generic Identity domain reproduces the Debug Library's two-result "
          "rtCacheCheck call; N3V2, strict C99 and legacy values are checked")
    for name, ok, detail in failed:
        print(f"  FAIL {name}: {detail[-1600:]}", file=sys.stderr)
    print("  artifacts: " + str(out))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
