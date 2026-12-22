#!/usr/bin/env python3
# c-musttail-scalar-fixture-labels.py: Check FOAM label ranges for valid
# and malformed scalar-call fixtures.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Check FOAM label ranges for valid and malformed scalar-call fixtures."""
import os
from pathlib import Path
import sys
import tempfile
import subprocess


def main():
    root, src = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    fixture_dir = src / "modernization/tests"
    fixtures = [
        ("uniform", "foam-scalar-uniform-calls.fm",
         "(Prog 0 1 Bits64 0 0 0 0 0", 0),
        ("float", "foam-scalar-float-calls.fm",
         "(Prog 0 13 NOp 0 8192 0 0 0", 12),
        ("wide", "foam-scalar-wide-calls.fm",
         "(Prog 0 6 NOp 0 8192 0 0 0", 5),
        ("flo-minval", "foam-flo-minval.fm",
         "(Prog 0 2 NOp 0 8192 0 0 0", 1),
    ]

    out = Path(tempfile.mkdtemp(prefix="foam-label-validation-",
                                dir=os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")))
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") +
               os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    cases = []

    def run(label, profile, fixture, expect_valid, bad_label):
        work = out / label
        work.mkdir()
        (work / "fixture.fm").write_text(fixture)
        result = subprocess.run([str(aldor), profile, "-Fc", "fixture.fm"],
                                cwd=work, env=env, text=True,
                                capture_output=True, timeout=180)
        (out / (label + ".stdout")).write_text(result.stdout)
        (out / (label + ".stderr")).write_text(result.stderr)
        (out / (label + ".status")).write_text(str(result.returncode) + "\n")
        valid = result.returncode == 0
        diagnostics = result.stdout + result.stderr
        if not expect_valid:
            valid = (result.returncode != 0 and
                     f"invalid FOAM label {bad_label}: declared label range "
                     f"is [0, {bad_label})"
                     in diagnostics)
        cases.append((label, valid, diagnostics))

    for name, filename, valid_header, bad_label in fixtures:
        original = (fixture_dir / filename).read_text()
        if original.count(valid_header) != 1:
            raise SystemExit(f"{filename} must contain one expected Prog header")
        invalid_header = valid_header.replace(
                f"(Prog 0 {bad_label + 1} ", f"(Prog 0 {bad_label} ", 1)
        malformed = original.replace(valid_header, invalid_header, 1)
        run(f"{name}-n3v2-rejects-undeclared-label", "-Qmusttail",
            malformed, False, bad_label)
        run(f"{name}-legacy-rejects-undeclared-label", "-Qno-musttail",
            malformed, False, bad_label)
        run(f"{name}-n3v2-accepts-declared-label", "-Qmusttail",
            original, True, bad_label)
        run(f"{name}-legacy-accepts-declared-label", "-Qno-musttail",
            original, True, bad_label)

    failed = [case for case in cases if not case[1]]
    print(f"FOAM label validation: {len(cases)-len(failed)} PASS / "
          f"{len(failed)} FAIL / 0 SKIP")
    print("  uniform, float-control, wide-scalar and float-minval fixtures: malformed ranges "
          "rejected and corrected ranges accepted under N3V2 and legacy")
    print("  artifacts: " + str(out))
    for label, _, details in failed:
        print(f"  FAIL {label}: {details[-1600:]}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
