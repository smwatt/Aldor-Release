#!/usr/bin/env python3
# c-musttail-stage2b.py: Indirect closure musttail acceptance for the
# experimental Aldor C ABI.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Indirect closure musttail acceptance for the experimental Aldor C ABI."""
import os
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, DIRECT_CALL, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import cc_command, cxx_command, has_thread_state_symbol, thread_state_definitions
import re
import resource
import subprocess
import sys
import tempfile


def main():
    root = Path(sys.argv[1]).resolve()
    source_root = Path(sys.argv[2]).resolve()
    source = source_root / "modernization/tests/c-musttail-stage2b.as"
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage2b-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    text = source.read_text()
    (out / "test.as").write_text(text)

    def run(argv, cwd=out, **kwargs):
        return subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                              text=True, capture_output=True, timeout=180, **kwargs)

    # Strategy C is a C calling-convention change only. Verify it cannot alter
    # the serialized/textual FOAM that feeds other backends.
    foam_off = run([aldor, "-Qno-musttail", "-Qno-self-tail", "-Ffm=off.fm", "test.as"])
    foam_on = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Ffm=on.fm", "test.as"])
    assert foam_off.returncode == foam_on.returncode == 0, (foam_off.stderr, foam_on.stderr)
    assert (out / "off.fm").read_bytes() == (out / "on.fm").read_bytes(), "musttail changed FOAM output"

    generated = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fc", "test.as"])
    assert generated.returncode == 0, generated.stderr
    c_source = (out / "test.c").read_text()
    assert c_source.count("__attribute__((musttail)) return fiCallUniform3") >= 2, "indirect mutual tail calls missing"
    assert c_source.count("->prog->fcall != 0L") >= 2, "uniform-entry guards missing"
    assert "else" in c_source and re.search(
        r"return (?:\(FiWord\) )?fiCall\(FiWord", c_source), \
        "legacy null-fcall fallback missing"
    for arity in range(4):
        assert f"fiCallUniform3_{arity}(FiWord" in c_source, f"uniform closure arity {arity} missing"
    assert re.search(r"= \(FiWord\).*fiCallUniform3_[0123]\(FiWord", c_source), (
        "ordinary closure call does not retain its result for subsequent work")
    built = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fx=tail-enabled", "-laxllib", "test.as"])
    assert built.returncode == 0, built.stderr

    def small_stack():
        resource.setrlimit(resource.RLIMIT_STACK, (256 * 1024, 256 * 1024))

    native = run([out / "tail-enabled"], preexec_fn=small_stack)
    assert native.returncode == 0 and native.stdout == "2000000\n20\n20\n42\n20\n20\n", (
        native.returncode, native.stdout, native.stderr)

    clang = cc_command()
    version = run(clang+[ "--version"])
    assert version.returncode == 0 and bool(version.stdout.strip()), version.stdout
    asm_run = run(clang+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                   "-I" + str(root / "include"), "test.c", "-o", "test.s"])
    assert asm_run.returncode == 0, asm_run.stderr
    asm = (out / "test.s").read_text()
    for name in ("evenStep", "oddStep"):
        match = assembly_function(asm, r"CFU\d+_" + name)
        assert match and re.search(INDIRECT_BRANCH, match.group()), f"{name} lacks indirect tail branch"
        assert not re.search(DIRECT_CALL + r"_?CFU\d+_(?:evenStep|oddStep)\b", match.group()), (
            f"{name} retains a recursive call")

    # A foreign PCall in an otherwise uniform eligible procedure retains its
    # declared typed C ABI and is never routed through the closure entry.
    foreign = out / "foreign"
    foreign.mkdir()
    foreign_source = source_root / "modernization/tests/nonassoc-retype-sfloat.as"
    (foreign / "test.as").write_text(foreign_source.read_text())
    foreign_c = run([aldor, "-Qmusttail", "-Fc", "test.as"], cwd=foreign)
    assert foreign_c.returncode == 0, foreign_c.stderr
    foreign_text = (foreign / "test.c").read_text()
    assert "extern FiWord opaque(FiWord P0);" in foreign_text
    # Zero-result generic closure calls now emit the uniform-dispatch helper
    # in this unit, so the presence of its macro is no longer a useful foreign
    # ABI sentinel. The foreign PCall itself must remain a direct typed call.
    assert "T0_w = opaque(P0_x);" in foreign_text
    assert not re.search(r"fiCallUniform3[^\n]*opaque|opaque[^\n]*fiCallUniform3", foreign_text)

    # Fluid restoration, exception continuations, and captured lexical
    # environments must keep their post-call semantics with the option on.
    for stem, expected in (
            ("foam-tail-fluid-exn", "1\n77\nfinally\n88\n"),
            ("foam-tail-boundaries", "42\n1\n2\n3\n42\n3\ninner-finally\nouter-finally\n17\n11,22\n")):
        case = out / stem
        case.mkdir()
        (case / "test.as").write_text(
            (source_root / "modernization/tests" / (stem + ".as")).read_text())
        compiled = run([aldor, "-Qmusttail", "-Qno-self-tail",
                        "-Fx=stage2b", "-laxllib", "test.as"], cwd=case)
        assert compiled.returncode == 0, compiled.stderr
        executed = run([case / "stage2b"], cwd=case)
        assert executed.returncode == 0 and executed.stdout == expected, (
            stem, executed.returncode, executed.stdout, executed.stderr)
        generated = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fc", "test.as"], cwd=case)
        assert generated.returncode == 0, generated.stderr
        c_source = (case / "test.c").read_text()
        restricted = (("boundStep", "throwBoundStep", "exceptionTest")
                      if stem == "foam-tail-fluid-exn" else
                      ("throwStep", "inner", "outer", "withY", "withX", "pairTest"))
        for name in restricted:
            match = re.search(r"(?ms)^CFU\d+_" + re.escape(name) + r"\(.*?^\}", c_source)
            assert match and "__attribute__((musttail))" not in match.group(0), (
                stem + ": unsafe musttail in " + name)

    # Closures capture stable fluid cells across GC and later fluid shadowing.
    cells = out / "foam-fluid-cells"
    cells.mkdir()
    (cells / "test.as").write_text(
        (source_root / "modernization/tests/foam-fluid-cells.as").read_text())
    compiled = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fx=stage2c-cells",
                    "-laxllib", "test.as"], cwd=cells)
    assert compiled.returncode == 0, compiled.stderr
    executed = run([cells / "stage2c-cells"], cwd=cells)
    expected_cells = "12\n13\n14\n99\n14\n6\n8\n20\n22\n"
    assert executed.returncode == 0 and executed.stdout == expected_cells, (
        executed.returncode, executed.stdout, executed.stderr)

    # Keep the previously accepted direct-call path in the same gate.
    stage1 = run([sys.executable, source_root / "modernization/tests/c-musttail-stage1.py",
                  root, source_root])
    assert stage1.returncode == 0, stage1.stdout + stage1.stderr
    print("C musttail stage 2B: 11 PASS / 0 FAIL / 0 SKIP")
    print("  indirect mixed-arity mutual closures, 2,000,000 transfers at 256 KiB,")
    print("  guarded legacy closure fallback, nested ordinary closure calls,")
    print("  C99 musttail indirect branches, byte-identical FOAM, foreign ABI control,")
    print("  exception/fluid/lexical-environment controls, Stage 1 regression")
    print("  " + version.stdout.splitlines()[0])
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
