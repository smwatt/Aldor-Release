#!/usr/bin/env python3
# c-musttail-stage3a.py: Fixed transfer-buffer acceptance for the opt-in
# generic C ABI.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Fixed transfer-buffer acceptance for the opt-in generic C ABI."""
import os
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, DIRECT_CALL, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import cc_command, cxx_command, has_thread_state_symbol, thread_state_definitions
import re
import resource
import subprocess
import sys
import tempfile


def source_for(arities):
    out = ["#pile", '#include "axllib.as"', "macro SI == SingleInteger",
           "import from SI, String",
           "import { StoForceGC: () -> () } from Builtin", ""]
    for arity in arities:
        names = [f"a{i}" for i in range(arity)]
        formals = ", ".join(f"{name}: SI" for name in names)
        total = " + ".join(names) if names else "42"
        out.append(f"arity{arity}({formals}): SI == {total}")
    wide_names = [f"w{i}" for i in range(103)]
    wide_formals = ", ".join(f"{name}: SI" for name in wide_names)
    wide_types = ", ".join("SI" for _ in wide_names)
    wide_values = ", ".join(str(i + 1) for i in range(103))
    out += [f"wideRef: ({wide_types}) -> SI == arity103",
            f"closureWide(): SI == {{ x: SI := wideRef({wide_values}); x + 1 }}",
            f"relayWide({wide_formals}): SI == {{ return wideRef({', '.join(wide_names)}) }}"]
    out += ["", "effectCount: SI := 0",
            "bump(): SI == { free effectCount; effectCount := effectCount + 1; effectCount }",
            "nestedSeed(): SI == arity4(1, 2, 3, 4)",
            "ordinaryNested(): SI == arity6(1, 2, nestedSeed(), 4, 5, 6)",
            "ordinaryClosure(n: SI): SI == oddRef(n, nestedSeed(), 2, 3, 4) + 1",
            "effectCall(): SI == arity6(1, 2, bump(), bump(), bump(), bump())",
            "gcWord(a: SI, b: SI, c: SI, s: String): SI == { StoForceGC(); print << s; 1 }",
            "self4(n: SI, a: SI, b: SI, c: SI): SI == {",
            "    if n = 0 then return a + b + c;",
            "    return self4(n - 1, a, b, c)", "}",
            "evenRef: (SI, SI, SI, SI) -> SI == even4",
            "oddRef: (SI, SI, SI, SI, SI) -> SI == odd5",
            "even4(n: SI, a: SI, b: SI, c: SI): SI == {",
            "    if n = 0 then return a + b + c;",
            "    return oddRef(n - 1, a, b, c, a)", "}",
            "odd5(n: SI, a: SI, b: SI, c: SI, d: SI): SI == {",
            "    if n = 0 then return a + b + c + d;",
            "    return evenRef(n - 1, a, b, c)", "}",
            "", "print << arity0() << newline"]
    for arity in range(1, 7):
        vals = ", ".join(str(i + 1) for i in range(arity))
        out.append(f"print << arity{arity}({vals}) << newline")
    for arity in (50, 103):
        vals = ", ".join(str(i + 1) for i in range(arity))
        out.append(f"print << arity{arity}({vals}) << newline")
    out += ["print << ordinaryNested() << newline",
            "print << effectCall() << newline",
            "print << effectCount << newline",
            'print << gcWord(1, 2, 3, "transfer-root") << newline',
            "print << ordinaryClosure(0) << newline",
            "print << closureWide() << newline",
            f"print << relayWide({wide_values}) << newline",
            "print << self4(2000000, 10, 20, 30) << newline",
            "print << evenRef(2000000, 10, 20, 30) << newline"]
    return "\n".join(out) + "\n"


def main():
    root, src = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage3a-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"

    def run(argv, cwd=out, **kwargs):
        return subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                              text=True, capture_output=True, timeout=240, **kwargs)

    (out / "test.as").write_text(source_for((0, 1, 2, 3, 4, 5, 6, 50, 103)))
    off = run([aldor, "-Qno-musttail", "-Qno-self-tail", "-Ffm=off.fm", "test.as"])
    on = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Ffm=on.fm", "test.as"])
    assert off.returncode == on.returncode == 0, (
        off.returncode, off.stdout, off.stderr, on.returncode, on.stdout, on.stderr)
    assert (out / "off.fm").read_bytes() == (out / "on.fm").read_bytes(), "musttail modified FOAM"

    generated = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fc", "test.as"])
    assert generated.returncode == 0, generated.stderr
    c = (out / "test.c").read_text()
    (out / "tail.c").write_text(c)
    assert "fiThreadState.argBuffer" in c, "overflow arguments were not packed"
    assert "fiCallUniform3_103" in c, "arity-103 indirect uniform closure dispatch missing"
    assert re.search(r"fiThreadState\.argBuffer\[99L?\]", c), (
        "arity 103 did not use all 100 overflow words")
    built = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fx=stage3a", "-laxllib", "test.as"])
    assert built.returncode == 0, built.stderr

    def small_stack():
        resource.setrlimit(resource.RLIMIT_STACK, (256 * 1024, 256 * 1024))

    native = run([out / "stage3a"], preexec_fn=small_stack)
    expected = ("42\n1\n3\n6\n10\n15\n21\n1275\n5356\n"
                "28\n13\n4\ntransfer-root1\n20\n5357\n5356\n60\n60\n")
    assert native.returncode == 0 and native.stdout == expected, (
        native.returncode, native.stdout, native.stderr)

    # With the feature disabled, the legacy typed backend remains selected.
    legacy = run([aldor, "-Qno-musttail", "-Qno-self-tail", "-Fc", "test.as"])
    assert legacy.returncode == 0, legacy.stderr
    legacy_c = (out / "test.c").read_text()
    assert "fiThreadState.argBuffer" not in legacy_c and "musttail" not in legacy_c

    # Stage 3C extends the transfer area beyond the fixed Stage 3A boundary.
    args = ", ".join(f"a{i}: SI" for i in range(104))
    vals = ", ".join("1" for _ in range(104))
    (out / "overflow.as").write_text(
        '#pile\n#include "axllib.as"\nmacro SI == SingleInteger\nimport from SI\n'
        f'tooWide({args}): SI == a0\nprint << tooWide({vals}) << newline\n')
    wide = run([aldor, "-Qmusttail", "-Fx=overflow", "-laxllib", "overflow.as"])
    assert wide.returncode == 0, (wide.stdout, wide.stderr)
    wide_native = run([out / "overflow"])
    assert wide_native.returncode == 0 and wide_native.stdout == "1\n", (
        wide_native.returncode, wide_native.stdout, wide_native.stderr)

    clang = run(cc_command()+[ "--version"])
    assert clang.returncode == 0 and bool(clang.stdout.strip()), clang.stdout
    asm_result = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                      "-I" + str(root / "include"), "tail.c", "-o", "tail.s"])
    assert asm_result.returncode == 0, asm_result.stderr
    asm = (out / "tail.s").read_text()
    for name in ("self4", "even4", "odd5", "relayWide"):
        function = assembly_function(asm, r"CFU\d+_" + name)
        assert function and re.search(INDIRECT_BRANCH, function.group(0)), (
            name + " lacks a tail branch in optimized assembly")
        assert not re.search(DIRECT_CALL + r"_?CFU\d+_(?:self4|even4|odd5)\b", function.group(0)), (
            name + " retains a recursive call")
    assert "fiThreadState" in asm, "overflow transfer missing from optimized machine code"

    # A separate arity-0..3 unit must not even reference the TLS symbol.
    low = "#pile\n#include \"axllib.as\"\nmacro SI == SingleInteger\nimport from SI\n"
    for n in range(4):
        params = ", ".join(f"x{i}: SI" for i in range(n))
        vals = ", ".join("1" for _ in range(n))
        low += f"low{n}({params}): SI == {(' + '.join(f'x{i}' for i in range(n))) if n else '42'}\n"
        low += f"print << low{n}({vals}) << newline\n"
    (out / "low.as").write_text(low)
    low_generated = run([aldor, "-Qmusttail", "-Fc", "low.as"])
    assert low_generated.returncode == 0, low_generated.stderr
    assert "fiThreadState.argBuffer" not in (out / "low.c").read_text(), (
        "arity-0..3 generated C accesses transfer storage")
    low_asm_result = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                          "-I" + str(root / "include"), "low.c", "-o", "low.s"])
    assert low_asm_result.returncode == 0, low_asm_result.stderr
    assert "fiThreadState" not in (out / "low.s").read_text(), (
        "arity-0..3 assembly references TLS transfer storage")

    print("Clang C musttail stage 3A: transfer buffer, arities 0-103, 2,000,000 mixed-arity tails PASS")
    print("  byte-identical FOAM, nested/effectful arguments, GC-sensitive word, 104-argument overflow")
    print("  " + clang.stdout.splitlines()[0])
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
