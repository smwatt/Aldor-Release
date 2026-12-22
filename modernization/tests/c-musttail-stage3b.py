#!/usr/bin/env python3
# c-musttail-stage3b.py: Shared-buffer multiple-result acceptance for the
# opt-in generic C ABI.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Shared-buffer multiple-result acceptance for the opt-in generic C ABI."""
import os
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, DIRECT_CALL, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import cc_command, cxx_command, has_thread_state_symbol, thread_state_definitions
import re
import resource
import statistics
import subprocess
import sys
import tempfile
import time


def source():
    return """#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
zero(): () == ()
zeroRef: () -> () == zero
one(x: SI): SI == x + 1
scalar(x: SI): SI == x + 1
pair(x: SI): (SI, SI) == (scalar(x), scalar(x+1))
triple(x: SI): (SI, SI, SI) == (x, x+1, x+2)
quad(x: SI): (SI, SI, SI, SI) == (x, x+1, x+2, x+3)
overflow(a: SI,b: SI,c: SI,d: SI,e: SI): (SI, SI) == (d,e)
nested(x: SI): (SI, SI) == { (a,b) := pair(x+1); (a+1,b+1) }
evenRef: (SI, SI, SI, SI) -> (SI, SI) == evenStep
oddRef: (SI, SI, SI, SI, SI) -> (SI, SI) == oddStep
evenStep(n: SI, a: SI, b: SI, c: SI): (SI, SI) == { if n = 0 then return (11, 22); return oddRef(n-1, n, a, b, c) }
oddStep(n: SI, x: SI, a: SI, b: SI, c: SI): (SI, SI) == { if n = 0 then return (x, 44); return evenRef(n-1, x, a, b) }
directEven(n: SI): (SI, SI, SI) == { if n = 0 then return (3, 4, 5); return directOdd(n-1) }
directOdd(n: SI): (SI, SI, SI) == { if n = 0 then return (5, 6, 7); return directEven(n-1) }
main(): SI == {
    zero();
    zeroRef();
    a: SI := one(1);
    (b,c) := pair(a);
    (d,e,f) := triple(b);
    (g,h,i,j) := quad(d);
    (k,l) := nested(j);
    (p,q) := overflow(1,2,3,4,5);
    (m,n) := evenRef(2000000, 1, 2, 3);
    (r,s,t) := directEven(2000000);
    a+b+c+d+e+f+g+h+i+j+k+l+p+q+m+n+r+s+t
}
print << main() << newline
"""


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage3b-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    (out / "test.as").write_text(source())

    def run(argv, cwd=out, **kwargs):
        return subprocess.run(list(map(str, argv)), cwd=cwd, env=env, text=True,
                              capture_output=True, timeout=240, **kwargs)

    off = run([aldor, "-Qno-musttail", "-Qno-self-tail", "-Ffm=off.fm", "test.as"])
    on = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Ffm=on.fm", "test.as"])
    assert off.returncode == on.returncode == 0, (off.stderr, on.stderr)
    assert (out / "off.fm").read_bytes() == (out / "on.fm").read_bytes(), "musttail changed FOAM"

    generated = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fc", "test.as"])
    assert generated.returncode == 0, generated.stderr
    ctext = (out / "test.c").read_text()
    assert "fiCallUniform3Multi_4_2" in ctext, "indirect multiple-result closure dispatch missing"
    assert ctext.count("__attribute__((musttail)) return") >= 4, (
        "indirect multi-result mutual tail calls missing")
    built = run([aldor, "-Qmusttail", "-Qno-self-tail", "-Fx=stage3b", "-laxllib", "test.as"])
    assert built.returncode == 0, built.stderr

    def small_stack():
        resource.setrlimit(resource.RLIMIT_STACK, (256 * 1024, 256 * 1024))

    native_started = time.perf_counter()
    native = run([out / "stage3b"], preexec_fn=small_stack)
    multi_tail_elapsed = time.perf_counter() - native_started
    assert native.returncode == 0 and native.stdout == "112\n", (
        native.returncode, native.stdout, native.stderr)

    clang = run(cc_command()+[ "--version"])
    assert clang.returncode == 0 and bool(clang.stdout.strip()), clang.stdout
    asm_result = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                      "-I" + str(root / "include"), "test.c", "-o", "test.s"])
    assert asm_result.returncode == 0, asm_result.stderr
    assembly = (out / "test.s").read_text()
    partners = {"evenStep": "oddStep", "oddStep": "evenStep",
                "directEven": "directOdd", "directOdd": "directEven"}
    for name, partner in partners.items():
        body = assembly_function(assembly, r"CFU\d+_" + name)
        assert body and (re.search(INDIRECT_BRANCH, body.group(0)) or
                         re.search(DIRECT_BRANCH + r"_?CFU\d+_" + partner + r"\b", body.group(0))), (
            name + " lacks an optimized tail branch")
        assert not re.search(DIRECT_CALL + r"_?CFU\d+_(?:evenStep|oddStep|directEven|directOdd)\b", body.group(0)), (
            name + " retains a recursive call")

    legacy_text = source().replace("evenRef(2000000, 1, 2, 3)", "evenRef(10, 1, 2, 3)")
    legacy_text = legacy_text.replace("directEven(2000000)", "directEven(10)")
    (out / "legacy.as").write_text(legacy_text)
    legacy = run([aldor, "-Qno-musttail", "-Qno-self-tail", "-Fc", "legacy.as"])
    assert legacy.returncode == 0, legacy.stderr
    legacy_c = (out / "legacy.c").read_text()
    assert "fiThreadState.argBuffer" not in legacy_c and "musttail" not in legacy_c
    legacy_built = run([aldor, "-Qno-musttail", "-Qno-self-tail", "-Fx=legacy", "-laxllib", "legacy.as"])
    assert legacy_built.returncode == 0, legacy_built.stderr
    legacy_native = run([out / "legacy"])
    assert legacy_native.returncode == 0 and legacy_native.stdout == "112\n", (
        legacy_native.returncode, legacy_native.stdout, legacy_native.stderr)

    low = """#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
low0(): SI == 0
low1(a: SI): SI == a
low2(a: SI,b: SI): SI == a+b
low3(a: SI,b: SI,c: SI): SI == a+b+c
print << low0() + low1(1) + low2(1,2) + low3(1,2,3) << newline
"""
    (out / "low.as").write_text(low)
    low_result = run([aldor, "-Qmusttail", "-Fc", "low.as"])
    assert low_result.returncode == 0, low_result.stderr
    low_c = (out / "low.c").read_text()
    assert "fiThreadState.argBuffer" not in low_c, "single-result <=3 path touches transfer buffer"
    low_asm = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                   "-I" + str(root / "include"), "low.c", "-o", "low.s"])
    assert low_asm.returncode == 0, low_asm.stderr
    assert "fiThreadState" not in (out / "low.s").read_text(), (
        "single-result <=3 optimized assembly references transfer storage")

    # The final supported logical result count fills all 100 extra slots.
    values = [str(i) for i in range(101)]
    names101 = [f"v{i}" for i in range(101)]
    result_type = ", ".join("SI" for _ in values)
    (out / "many101.as").write_text(
        '#pile\n#include "axllib.as"\nmacro SI == SingleInteger\nimport from SI\n'
        f'many101(): ({result_type}) == ({", ".join(values)})\n'
        f'main(): SI == {{ ({", ".join(names101)}) := many101(); '
        f'{" + ".join(names101)} }}\nprint << main() << newline\n')
    many_result = run([aldor, "-Qmusttail", "-Fx=many101", "-laxllib", "many101.as"])
    assert many_result.returncode == 0, (many_result.stdout, many_result.stderr)
    many_native = run([out / "many101"])
    assert many_native.returncode == 0 and many_native.stdout == "5050\n", (
        many_native.returncode, many_native.stdout, many_native.stderr)

    gc_case = out / "gc-result"
    gc_case.mkdir()
    (gc_case / "test.as").write_text('''#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI, String
import { StoForceGC: () -> () } from Builtin
keepString(s: String): (SI, String) == (7, s)
main(): SI == { (v,s) := keepString("gc-result-root"); StoForceGC(); print << s; v }
print << main() << newline
''')
    gc_build = run([aldor, "-Qmusttail", "-Fx=gc-result", "-laxllib", "test.as"], cwd=gc_case)
    assert gc_build.returncode == 0, (gc_build.stdout, gc_build.stderr)
    gc_native = run([gc_case / "gc-result"], cwd=gc_case)
    assert gc_native.returncode == 0 and gc_native.stdout == "gc-result-root7\n", (
        gc_native.returncode, gc_native.stdout, gc_native.stderr)

    # pack3 exercises the source-level raw mapping S ->* S. Its caller is not
    # eligible for the uniform entry, so the typed FiProg.fun call path remains
    # in place even though generated targets may also expose fcall.
    raw_case = out / "raw-map"
    raw_case.mkdir()
    raw_source = distro / "lib/axllib/test/pack3.as"
    raw_text_source = raw_source.read_text()
    raw_text_source = raw_text_source.replace(
        "increment(x: SI):* SI == x + 1;",
        "increment(x: SI):* SI == x + 1;\ndirectRaw(x: SI): SI == increment x;")
    raw_text_source = raw_text_source.replace(
        "print << applyPacked(SI, increment, 41) << newline;",
        "print << applyPacked(SI, increment, 41) << newline;\n        print << directRaw(41) << newline;")
    (raw_case / "pack3.as").write_text(raw_text_source)
    raw_c = run([aldor, "-Qmusttail", "-Fc", "pack3.as"], cwd=raw_case)
    assert raw_c.returncode == 0, (raw_c.stdout, raw_c.stderr)
    raw_text = (raw_case / "pack3.c").read_text()
    raw_body = re.search(r"(?ms)^CF\d+_applyPacked\(.*?^}", raw_text)
    assert raw_body and "fiCall(FiWord" in raw_body.group(0)
    assert "fiCallUniform3" not in raw_body.group(0), "raw mapping routed through uniform closure ABI"
    assert not re.search(r"CFU\d+_increment", raw_text), "raw mapping acquired a uniform entry"
    # Nested C scopes around the shared stack activation environment mean a
    # line-oriented first-`}` matcher can stop before the call.  Check the
    # typed raw entry invocation directly instead.
    direct = re.search(r"(?m)^CFU?\d+_directRaw\(", raw_text)
    assert direct, "direct raw caller missing"
    start = raw_text.index('{', direct.end())
    end, depth = start + 1, 1
    while depth and end < len(raw_text):
        depth += (raw_text[end] == '{') - (raw_text[end] == '}')
        end += 1
    assert depth == 0, "unterminated raw caller"
    body = raw_text[start:end]
    typed = re.search(r"\bCF\d+_increment\((\w+),", body)
    assert typed, "raw direct call did not retain its typed entry"
    selected_env = typed.group(1)
    assert selected_env == 'e1' or re.search(
        r"\b" + re.escape(selected_env) + r"\s*=\s*e1;", body[:typed.start()]), (
        "typed raw call did not preserve its selected environment")
    raw_build = run([aldor, "-Qmusttail", "-Fx=pack3", "-laxllib", "pack3.as"], cwd=raw_case)
    assert raw_build.returncode == 0, (raw_build.stdout, raw_build.stderr)
    raw_native = run([raw_case / "pack3"], cwd=raw_case)
    assert raw_native.returncode == 0 and raw_native.stdout == "42\n42\ntrue\n", (
        raw_native.returncode, raw_native.stdout, raw_native.stderr)

    # Record a local, non-gating comparison of hot ordinary calls and the
    # recursive tail path. No timing threshold is imposed on shared CI hosts.
    bench_source = '''#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
unary(x: SI): SI == x + 1
binary(x: SI,y: SI): SI == x + y
ternary(x: SI,y: SI,z: SI): SI == x + y + z
pair(x: SI): (SI, SI) == (x + 1, x + 2)
ordinary(n: SI): SI == { x: SI := 0; for i: SI in 1..n repeat { x := unary(x); x := binary(x,1); x := ternary(x,1,2); (x,y) := pair(x); x := (x+y) rem 997 }; x }
print << ordinary(250000) << newline
'''
    tail_source = '''#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
tail(n: SI,x: SI): SI == { if n = 0 then return x; return tail(n-1,(x+1) rem 997) }
print << tail(TAIL_COUNT,0) << newline
'''
    ordinary_timings, tail_timings, ordinary_outputs = {}, {}, {}
    for mode, tail_count in (("legacy", 3000), ("uniform", 2000000)):
        flag = "-Qmusttail" if mode == "uniform" else "-Qno-musttail"
        case = out / ("bench-" + mode)
        case.mkdir()
        (case / "bench.as").write_text(bench_source)
        built_bench = run([aldor, flag, "-Qno-self-tail", "-Qno-inline",
                           "-Fx=bench", "-laxllib", "bench.as"], cwd=case)
        assert built_bench.returncode == 0, (mode, built_bench.stdout, built_bench.stderr)
        samples = []
        for _ in range(3):
            started = time.perf_counter()
            measured = run([case / "bench"], cwd=case)
            samples.append(time.perf_counter() - started)
            assert measured.returncode == 0, (mode, measured.stdout, measured.stderr)
            ordinary_outputs[mode] = measured.stdout
        ordinary_timings[mode] = statistics.median(samples)

        tail_case = out / ("tail-bench-" + mode)
        tail_case.mkdir()
        (tail_case / "tail.as").write_text(tail_source.replace("TAIL_COUNT", str(tail_count)))
        built_tail = run([aldor, flag, "-Qno-self-tail", "-Qno-inline",
                          "-Fx=tail-bench", "-laxllib", "tail.as"], cwd=tail_case)
        assert built_tail.returncode == 0, (mode, built_tail.stdout, built_tail.stderr)
        tail_samples = []
        for _ in range(3):
            started = time.perf_counter()
            measured = run([tail_case / "tail-bench"], cwd=tail_case)
            tail_samples.append(time.perf_counter() - started)
            expected = f"{tail_count % 997}\n"
            assert measured.returncode == 0 and measured.stdout == expected, (
                mode, measured.returncode, measured.stdout, measured.stderr)
        tail_timings[mode] = statistics.median(tail_samples)
    assert ordinary_outputs["legacy"] == ordinary_outputs["uniform"]

    names = [f"r{i}" for i in range(102)]
    formals = ", ".join(f"{n}: SI" for n in names)
    results = ", ".join(names)
    (out / "many102.as").write_text(
        '#pile\n#include "axllib.as"\nmacro SI == SingleInteger\nimport from SI\n'
        f'many102(): ({", ".join("SI" for _ in names)}) == ({", ".join(str(i) for i in range(102))})\n'
        f'main(): SI == {{ ({results}) := many102(); {" + ".join(names)} }}\n'
        'print << main() << newline\n')
    many102_build = run([aldor, "-Qmusttail", "-Fx=many102", "-laxllib", "many102.as"])
    assert many102_build.returncode == 0, (many102_build.stdout, many102_build.stderr)
    many102_native = run([out / "many102"])
    assert many102_native.returncode == 0 and many102_native.stdout == "5151\n", (
        many102_native.returncode, many102_native.stdout, many102_native.stderr)

    print("Clang C musttail stage 3B: 0-4 results, indirect multi-result tails, 2,000,000 transfers PASS")
    print("  byte-identical FOAM; 256 KiB stack; C99 assembly tail branches; legacy mode preserved")
    print(f"  combined 2M two-result indirect + 2M three-result direct tails: {multi_tail_elapsed:.6f}s")
    print(f"  ordinary unary/binary/ternary/pair benchmark (250k iterations): legacy {ordinary_timings['legacy']:.6f}s, uniform {ordinary_timings['uniform']:.6f}s")
    legacy_ns = tail_timings["legacy"] * 1e9 / 3000
    uniform_ns = tail_timings["uniform"] * 1e9 / 2000000
    print(f"  isolated tail benchmark: 3k legacy {tail_timings['legacy']:.6f}s ({legacy_ns:.1f} ns/transfer), 2M uniform {tail_timings['uniform']:.6f}s ({uniform_ns:.1f} ns/transfer)")
    print("  " + clang.stdout.splitlines()[0])
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
