#!/usr/bin/env python3
# c-musttail-stage1.py: Focused Aldor C backend test for compiler-enforced
# direct OCall tail calls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused Aldor C backend test for compiler-enforced direct OCall tail calls."""
import argparse
import os
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, DIRECT_CALL, assembly_function
from native_test_toolchain import (gcc14_command, cc_command, cxx_command,
                                   has_thread_state_symbol, thread_state_definitions)
import re
import resource
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("build_root", type=Path)
    ap.add_argument("source_root", type=Path)
    args = ap.parse_args()
    root = args.build_root.resolve()
    source = args.source_root.resolve() / "modernization/tests/c-musttail-stage1.as"
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage1-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    text = source.read_text()
    (out / "test.as").write_text(text)

    def run(argv, cwd=out, **kwargs):
        return subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                              text=True, capture_output=True, timeout=120, **kwargs)

    generated = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fc", "test.as"])
    assert generated.returncode == 0, generated.stderr
    c_source = (out / "test.c").read_text()
    assert c_source.count("__attribute__((musttail)) return CF") >= 1, "self mandatory tail return missing"

    built = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fx=tail-enabled", "-laxllib", "test.as"])
    assert built.returncode == 0, built.stderr

    def small_stack():
        resource.setrlimit(resource.RLIMIT_STACK, (256 * 1024, 256 * 1024))

    native = run([out / "tail-enabled"], preexec_fn=small_stack)
    expected = "42\n7\n42\n2000000\n50\n"
    assert native.returncode == 0 and native.stdout == expected, (native.returncode, native.stdout, native.stderr)

    # The compiler-enforced attribute also compiles independently as C99 and
    # leaves a direct branch at the tail site in optimized assembly.
    cc = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
              "-I" + str(root / "include"), "test.c", "-o", "test.s"])
    assert cc.returncode == 0, cc.stderr
    asm = (out / "test.s").read_text()
    fn = assembly_function(asm, r"CFU\d+_tailCount")
    assert fn and not re.search(DIRECT_CALL + r"_?CFU\d+_tailCount\b", fn.group(0)), "tail site retained a recursive call"
    assert re.search(DIRECT_BRANCH + r"(?:\.?LBB\d+_\d+|\.?L\d+)\b", fn.group(0)), "assembly has no branch at the tail site"

    gcc14 = gcc14_command()
    if gcc14:
        unsupported = run([*gcc14, "-std=c99", "-pedantic-errors", "-I" + str(root / "include"),
                           "-c", "test.c", "-o", "test-gcc14.o"])
        assert unsupported.returncode != 0 and "musttail attribute support" in unsupported.stderr, unsupported.stderr

    # Default/legacy backend control at safe depth; it must not emit the new
    # attribute and must retain its ordinary result.
    baseline = text.replace("2000000", "100")
    (out / "baseline.as").write_text(baseline)
    legacy_src = out / "legacy-source"
    legacy_src.mkdir()
    (legacy_src / "baseline.as").write_text(baseline)
    oldgen = run([aldor, "-Qno-musttail", "-Qno-self-tail", "-Fc", "baseline.as"], cwd=legacy_src)
    assert oldgen.returncode == 0 and "musttail" not in (legacy_src / "baseline.c").read_text(), oldgen.stderr
    legacy = run([aldor, "-Qno-musttail", "-Qno-self-tail", "-Fx=legacy", "-laxllib", "baseline.as"])
    assert legacy.returncode == 0, legacy.stderr
    old = run([out / "legacy"], preexec_fn=small_stack)
    assert old.returncode == 0 and old.stdout == expected.replace("2000000", "100"), (old.returncode, old.stdout, old.stderr)

    compiler_check = "+ GCC 14 unsupported-feature diagnostic" if gcc14 else "+ GCC 14 SKIP (not installed)"
    print("C musttail stage 1: 9 PASS / 0 FAIL / 0 SKIP" if gcc14 else "C musttail stage 1: 8 PASS / 0 FAIL / 1 SKIP")
    print("  generated attribute, C99 compile, 2,000,000 self transfers at 256 KiB stack,")
    print("  arities 0/1/2/3 ordinary controls, non-tail control, opt-out path, assembly tail branch")
    print("  " + compiler_check)
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
