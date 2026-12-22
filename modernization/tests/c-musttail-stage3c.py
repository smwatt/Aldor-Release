#!/usr/bin/env python3
# c-musttail-stage3c.py: Exceptional transfer-buffer acceptance for the
# uniform generic C ABI.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exceptional transfer-buffer acceptance for the uniform generic C ABI."""
import os
import json
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, DIRECT_CALL, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import (NM_DEFINED, cc_command, cxx_command,
                                   has_thread_state_symbol, thread_state_definitions)
import re
import resource
import subprocess
import sys
import tempfile
import time
import platform


def make_source(tail_iterations=2000000):
    out = ["#pile", '#include "axllib.as"', "macro SI == SingleInteger",
           "import from SI, String",
           "import { StoForceGC: () -> () } from Builtin"]

    # Exercise each transition and both indirect and direct ordinary calls.
    for arity in (0, 1, 2, 3, 4, 103, 104, 105, 150, 256):
        names = [f"a{i}" for i in range(arity)]
        formals = ", ".join(f"{name}: SI" for name in names)
        expr = " + ".join(names) if names else "42"
        out.append(f"args{arity}({formals}): SI == {expr}")
    for arity in (104, 105, 150, 256):
        types = ", ".join("SI" for _ in range(arity))
        vals = ", ".join("1" for _ in range(arity))
        out += [f"argsRef{arity}: ({types}) -> SI == args{arity}",
                f"indirect{arity}(): SI == argsRef{arity}({vals})"]

    # Results 101/102 straddle the fixed/exceptional boundary; 103 and 128
    # exercise additional geometric capacities. Keep a String in the final
    # exceptional result slot to verify roots after immediate capture.
    for results in (101, 102, 103, 128):
        types = ", ".join("SI" for _ in range(results))
        values = ", ".join(str(i) for i in range(results))
        names = [f"r{results}x{i}" for i in range(results)]
        out.append(f"results{results}(): ({types}) == ({values})")
        out.append(f"consume{results}(): SI == {{ ({', '.join(names)}) := results{results}(); {' + '.join(names)} }}")

    names150 = [f"m{i}" for i in range(150)]
    out += [f"bothWide({', '.join(f'{x}: SI' for x in names150)}): "
            f"({', '.join('SI' for _ in range(128))}) == "
            f"({', '.join(names150[:128])})"]
    names104 = [f"g{i}" for i in range(103)]
    out.append(f"gcWide({', '.join(f'{x}: SI' for x in names104)}, s: String): SI == "
               "{ StoForceGC(); print << s << newline; 9 }")
    result_types = ", ".join(["SI"] * 101 + ["String"])
    result_names = [f"s{i}" for i in range(102)]
    result_values = ", ".join([str(i) for i in range(101)] + ["s"])
    out.append(f"gcResult(s: String): ({result_types}) == ({result_values})")
    out.append(f"gcResultCaller(): SI == {{ ({', '.join(result_names)}) := gcResult(\"exceptional-result-root\"); "
               "StoForceGC(); print << s101 << newline; s0 }")

    # Calls nested inside actuals must finish before the outer transfer is
    # published. A later wide call overwrites the secondary area, so the
    # results of the previous call have to have been captured into locals.
    out += ["nestedArg(): SI == args150(" + ", ".join("2" for _ in range(150)) + ")",
            "nestedWide(): SI == args104(" + ", ".join(
                ["nestedArg()"] + ["1"] * 103) + ")",
            "reuseWide(): SI == { x: SI := consume102(); y: SI := args256(" +
            ", ".join("1" for _ in range(256)) + "); x + y }"]

    # Mutual indirect tail recursion alternates 104- and 105-argument
    # closures; it returns 102 values, so both transfer areas are active.
    even_types = ", ".join(["SI"] * 104)
    odd_types = ", ".join(["SI"] * 105)
    tuple_types_102 = ", ".join(["SI"] * 102)
    terminal = ", ".join(str(i) for i in range(102))
    even_formals = [f"e{i}" for i in range(104)]
    odd_formals = [f"o{i}" for i in range(105)]
    out += [f"evenWideRef: ({even_types}) -> ({tuple_types_102}) == evenWide",
            f"oddWideRef: ({odd_types}) -> ({tuple_types_102}) == oddWide",
            f"evenWide({', '.join(f'{x}: SI' for x in even_formals)}): ({tuple_types_102}) == {{",
            "    if e0 = 0 then return (" + terminal + ");",
            "    return oddWideRef(e0 - 1, " + ", ".join(even_formals[1:]) + ", 7)",
            "}",
            f"oddWide({', '.join(f'{x}: SI' for x in odd_formals)}): ({tuple_types_102}) == {{",
            "    if o0 = 0 then return (" + terminal + ");",
            "    return evenWideRef(o0 - 1, " + ", ".join(odd_formals[1:104]) + ")",
            "}"]
    tail_names = [f"t{i}" for i in range(102)]
    out.append(f"tailWide(): SI == {{ ({', '.join(tail_names)}) := evenWideRef({tail_iterations}, "
               + ", ".join("1" for _ in range(103)) + "); "
               + " + ".join(tail_names) + " }")

    # Mix exceptional arguments/results and grow/reuse the per-thread area.
    both_names = [f"b{i}" for i in range(128)]
    out.append(f"combinedTransfer(): SI == {{ ({', '.join(both_names)}) := bothWide("
               + ", ".join("1" for _ in range(150)) + "); "
               + " + ".join(both_names) + " }")
    out.append("main(): SI == {")
    for arity in (0, 1, 2, 3, 4, 103, 104, 105, 150, 256):
        vals = ", ".join("1" for _ in range(arity))
        call = f"args{arity}({vals})" if arity else "args0()"
        out.append(f"    print << {call} << newline;")
    for arity in (104, 105, 150, 256):
        out.append(f"    print << indirect{arity}() << newline;")
    for results in (101, 102, 103, 128):
        out.append(f"    print << consume{results}() << newline;")
    out += ["    print << nestedWide() << newline;",
            "    print << reuseWide() << newline;",
            "    print << combinedTransfer() << newline;",
            "    print << gcWide(" + ", ".join("1" for _ in range(103)) +
            ", \"exceptional-argument-root\") << newline;",
            "    print << gcResultCaller() << newline;",
            "    print << tailWide() << newline;", "    0;", "}"]
    out += ["print << main() << newline"]
    return "\n".join(out) + "\n"


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage3c-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    tail_iterations = int(os.environ.get("ALDOR_STAGE3C_TAIL_ITERATIONS", "2000000"))
    if tail_iterations < 1:
        raise ValueError("ALDOR_STAGE3C_TAIL_ITERATIONS must be positive")
    source = make_source(tail_iterations)
    (out / "test.as").write_text(source)

    def run(argv, cwd=out, **kwargs):
        label = Path(str(argv[0])).name + " " + " ".join(map(str, argv[1:3]))
        started = time.perf_counter()
        usage0 = resource.getrusage(resource.RUSAGE_CHILDREN)
        try:
            result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, text=True,
                                    capture_output=True, timeout=600, **kwargs)
        except subprocess.TimeoutExpired:
            elapsed = time.perf_counter() - started
            usage1 = resource.getrusage(resource.RUSAGE_CHILDREN)
            rssUnit = "bytes" if platform.system() == "Darwin" else "KiB"
            print(f"PROFILE timeout {label}: wall={elapsed:.3f}s "
                  f"child_cpu={(usage1.ru_utime-usage0.ru_utime)+(usage1.ru_stime-usage0.ru_stime):.3f}s "
                  f"child_user={usage1.ru_utime-usage0.ru_utime:.3f}s "
                  f"child_system={usage1.ru_stime-usage0.ru_stime:.3f}s "
                  f"child_peak_rss_highwater={usage1.ru_maxrss} {rssUnit}", flush=True)
            raise
        elapsed = time.perf_counter() - started
        usage1 = resource.getrusage(resource.RUSAGE_CHILDREN)
        rssUnit = "bytes" if platform.system() == "Darwin" else "KiB"
        print(f"PROFILE {label}: wall={elapsed:.3f}s "
              f"child_cpu={(usage1.ru_utime-usage0.ru_utime)+(usage1.ru_stime-usage0.ru_stime):.3f}s "
              f"child_user={usage1.ru_utime-usage0.ru_utime:.3f}s "
              f"child_system={usage1.ru_stime-usage0.ru_stime:.3f}s "
              f"child_peak_rss_highwater={usage1.ru_maxrss} {rssUnit} exit={result.returncode}", flush=True)
        return result

    off = run([aldor, "-Qno-musttail", "-Qno-self-tail", "-Qno-inline", "-Ffm=off.fm", "test.as"])
    on = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Qno-inline", "-Ffm=on.fm", "test.as"])
    assert off.returncode == on.returncode == 0, (off.stdout, off.stderr, on.stdout, on.stderr)
    assert (out / "off.fm").read_bytes() == (out / "on.fm").read_bytes(), "musttail changed FOAM"

    generated = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Qno-inline", "-Fc", "test.as"])
    assert generated.returncode == 0, (generated.stdout, generated.stderr)
    ctext = (out / "test.c").read_text()
    assert "fiMustTailEnsureExceptionalBuffer" in ctext
    assert "fiMustTailPrepareExtraBuffer" in ctext
    assert "FI_THREAD_LOCAL FiThreadState fiThreadState" in (root / "include/foam_c.h").read_text()
    symbols = run([*NM_DEFINED, str(root / "lib/libfoam.a")])
    assert symbols.returncode == 0 and has_thread_state_symbol(symbols.stdout), (
        "libfoam does not export the common thread-state symbol")
    assert "(*fiMustTailExtraBufferRef())[100" in ctext
    assert "fiThreadState.argBuffer[99" in ctext
    assert "__attribute__((musttail)) return fiCallUniform3" in ctext
    for name in ("args103", "results101"):
        body = re.search(r"(?ms)^CFU\d+_" + name + r"\(.*?^\}", ctext)
        assert body, "missing uniform function " + name
        assert "fiMustTailEnsureExceptionalBuffer" not in body.group(0)
        assert "fiMustTailPrepareExtraBuffer" not in body.group(0)
        assert "fiMustTailExtraBufferRef" not in body.group(0)
        assert "fiThreadState.exceptionalBuffer" not in body.group(0)
    if os.environ.get("ALDOR_STAGE3C_REQUIRE_STACK_ENV_OPT", "1") == "1":
        for name in ("evenWide", "oddWide"):
            body = re.search(r"(?ms)^CFU\d+_" + name + r"\(.*?^\}", ctext)
            assert body, "missing uniform tail procedure " + name
            assert "localEnvStorage" in body.group(0), name + " did not use a C-stack activation environment"
            assert "fi0New(struct Fmt" not in body.group(0) and "fiEnvPush(" not in body.group(0), (
                name + " still allocates an activation environment on every tail transfer")

    built = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Qno-inline",
                 "-Fx=stage3c", "-laxllib", "test.as"])
    assert built.returncode == 0, (built.stdout, built.stderr)

    started = time.perf_counter()
    # Use a clean helper process so RUSAGE_CHILDREN reports this executable's
    # peak RSS, not the maximum from earlier compiler and linker subprocesses.
    profile_helper = out / "profile-native.py"
    profile_helper.write_text(
        "import json, resource, subprocess, sys\n"
        "def small_stack():\n"
        "    resource.setrlimit(resource.RLIMIT_STACK, (256*1024, 256*1024))\n"
        "p = subprocess.run([sys.argv[1]], preexec_fn=small_stack, capture_output=True, text=True)\n"
        "u = resource.getrusage(resource.RUSAGE_CHILDREN)\n"
        "open(sys.argv[2], 'w').write(json.dumps({'user':u.ru_utime,'system':u.ru_stime,'rss':u.ru_maxrss}))\n"
        "sys.stdout.write(p.stdout); sys.stderr.write(p.stderr); sys.exit(p.returncode)\n")
    native_metrics = out / "native-metrics.json"
    native = run([sys.executable, profile_helper, out / "stage3c", native_metrics])
    elapsed = time.perf_counter() - started
    expected_lines = [str(x) for x in (42, 1, 2, 3, 4, 103, 104, 105, 150, 256,
                      104, 105, 150, 256, sum(range(101)), sum(range(102)),
                      sum(range(103)), sum(range(128)), 403,
                      sum(range(102)) + 256, 128)]
    expected_lines += ["exceptional-argument-root", "9",
                       "exceptional-result-root", "0", str(sum(range(102))), "0"]
    assert native.returncode == 0 and native.stdout.splitlines() == expected_lines, (
        native.returncode, native.stdout, native.stderr, expected_lines)
    metrics = json.loads(native_metrics.read_text())

    clang = run(cc_command()+[ "--version"])
    assert clang.returncode == 0 and bool(clang.stdout.strip()), clang.stdout
    asm_result = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                      "-I" + str(root / "include"), "test.c", "-o", "test.s"])
    assert asm_result.returncode == 0, asm_result.stderr
    assembly = (out / "test.s").read_text()
    for name in ("evenWide", "oddWide"):
        body = assembly_function(assembly, r"CFU\d+_" + name)
        assert body and re.search(INDIRECT_BRANCH, body.group(0)), name + " lacks a tail branch"
        assert not re.search(DIRECT_CALL + r"_?CFU\d+_(?:evenWide|oddWide)\b", body.group(0)), (
            name + " has a recursive call")

    # A fixed-path-only unit must not acquire exceptional reserve checks.
    low = '#pile\n#include "axllib.as"\nmacro SI == SingleInteger\nimport from SI\nlow(a: SI): SI == a+1\nprint << low(1) << newline\n'
    (out / "low.as").write_text(low)
    low_build = run([aldor, "-Qmusttail", "-Fc", "low.as"])
    assert low_build.returncode == 0, low_build.stderr
    low_c = (out / "low.c").read_text()
    assert "fiMustTailEnsureExceptionalBuffer" not in low_c
    assert "fiMustTailPrepareExtraBuffer" not in low_c
    assert "fiMustTailExtraBufferRef" not in low_c
    assert "fiThreadState.exceptionalBuffer" not in low_c
    assert "fiThreadState.argBuffer" not in low_c
    low_asm = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                   "-I" + str(root / "include"), "low.c", "-o", "low.s"])
    assert low_asm.returncode == 0, low_asm.stderr
    assert "fiThreadState" not in (out / "low.s").read_text(), (
        "arity-0..3 single-result assembly references common TLS state")

    print(f"Clang C musttail stage 3C: exceptional argument/result transfer and {tail_iterations:,} mixed-arity multi-result tails PASS")
    print("  arguments 0-256; results 0-128; 103/104 and 101/102 transitions; byte-identical FOAM")
    print("  nested/reused transfer storage; exceptional pointer argument/result across forced GC")
    metrics = json.loads(native_metrics.read_text())
    native_cpu = metrics["user"] + metrics["system"]
    print(f"  256 KiB stack; native wall: {elapsed:.6f}s; CPU: {native_cpu:.6f}s; "
          f"peak RSS: {metrics['rss']} {('bytes' if platform.system() == 'Darwin' else 'KiB')}")
    print("  optimized C99 assembly has indirect tail branches and no recursive calls")
    print("  " + clang.stdout.splitlines()[0])
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
