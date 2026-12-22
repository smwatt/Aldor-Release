#!/usr/bin/env python3
# c-musttail-stage4b.py: Stage 4B interpreter-owned closure bridge smoke
# and ABI controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Stage 4B interpreter-owned closure bridge smoke and ABI controls."""
import os
from pathlib import Path
from native_test_toolchain import cc_command, cxx_command, has_thread_state_symbol, thread_state_definitions
import subprocess
import sys
import tempfile


def main():
    root = Path(sys.argv[1]).resolve()
    source_root = Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage4b-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    source = source_root / "modernization/tests/mixed-interpreter-bridge.as"
    (out / "test.as").write_text(source.read_text())

    def run(argv, **kwargs):
        return subprocess.run(list(map(str, argv)), cwd=out, env=env,
                              text=True, capture_output=True, timeout=180, **kwargs)

    # The interpreter-only baseline intentionally runs with the option off;
    # the opt-in bridge is exercised by Stage 4B.1's same-process C/FOAM test.
    interpreted = run([aldor, "-Qno-musttail", "-ginterp", "test.as"])
    expected = "40\n41\n20\n10\n41\n40\n"
    assert interpreted.returncode == 0 and interpreted.stdout == expected, (
        interpreted.returncode, interpreted.stdout, interpreted.stderr)

    foam_off = run([aldor, "-Qno-musttail", "-Ffm=off.fm", "test.as"])
    foam_on = run([aldor, "-Qmusttail", "-Ffm=on.fm", "test.as"])
    assert foam_off.returncode == foam_on.returncode == 0, (foam_off.stderr, foam_on.stderr)
    assert (out / "off.fm").read_bytes() == (out / "on.fm").read_bytes(), (
        "-Qmusttail changed FOAM output")

    # A separately generated caller retains the normal uniform closure route;
    # raw/foreign paths remain covered by the preceding stage gates.
    generated = run([aldor, "-Qmusttail", "-Fc", "test.as"])
    assert generated.returncode == 0, generated.stderr
    ctext = (out / "test.c").read_text()
    assert "fiCallUniform3_0" in ctext and "fiCallUniform3_1" in ctext
    compile_c = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-fsyntax-only",
                     "-I" + str(root / "include"), "test.c"])
    assert compile_c.returncode == 0, compile_c.stderr

    version = run(cc_command()+[ "--version"])
    assert version.returncode == 0 and bool(version.stdout.strip())
    print("Stage 4B option-off interpreter controls and opt-in generated caller: PASS")
    print("  arities 0-3; closures passed, returned, stored and nested; generated caller C99 compiles")
    print("  byte-identical FOAM with -Qmusttail on/off")
    print("  this gate validates interpreter-host bridge calls; mixed native executable linking remains unsupported")
    print("  " + version.stdout.splitlines()[0])
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
