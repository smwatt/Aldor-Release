# c-musttail-stage4b3.py: First-class compiled/interpreted generic closure
# integration regression.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""First-class compiled/interpreted generic closure integration regression."""
import os
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import (archive_group, cc_command, cxx_command,
                                   has_thread_state_symbol, thread_state_definitions)
import re
import resource
import subprocess
import sys
import tempfile


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage4b3-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), LIBPATH=str(root / "lib"),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") + os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"

    def run(argv, **kwargs):
        return subprocess.run(list(map(str, argv)), cwd=out, env=env, text=True,
                              capture_output=True, timeout=600, **kwargs)

    for stem in ("compiled", "interpreted"):
        source = distro / ("modernization/tests/musttail-stage4b3-" + stem + ".as")
        (out / (stem + ".as")).write_text(source.read_text())
        off = run([aldor, "-Qno-musttail", "-Ffm=" + stem + "-off.fm", stem + ".as"])
        on = run([aldor, "-Qmusttail", "-Ffm=" + stem + "-on.fm", stem + ".as"])
        assert off.returncode == on.returncode == 0, (off.stdout, off.stderr, on.stdout, on.stderr)
        assert (out / (stem + "-off.fm")).read_bytes() == (out / (stem + "-on.fm")).read_bytes(), (
            "-Qmusttail changed FOAM for " + stem)

    off_control = run([aldor, "-Qno-musttail", "-ginterp", "-laxllib", "interpreted.as"])
    assert off_control.returncode == 0, (off_control.stdout, off_control.stderr)
    ao = run([aldor, "-Qmusttail", "-Fao", "interpreted.as"])
    assert ao.returncode == 0 and (out / "interpreted.ao").exists(), (ao.stdout, ao.stderr)
    generated = run([aldor, "-Qmusttail", "-Fc", "compiled.as"])
    assert generated.returncode == 0, (generated.stdout, generated.stderr)
    ctext = (out / "compiled.c").read_text()

    def closure_symbol(proc):
        match = re.search(r"(?s)(G_[A-Za-z0-9_]+)\s*=\s*fiClosMake\(e0,\s*C\d+_" +
                          re.escape(proc) + r"\);", ctext)
        assert match, "generated closure missing for " + proc
        return match.group(1)

    module_init = next((name for name in re.findall(r"extern FiClos (G_[A-Za-z0-9_]+);", ctext)
                        if name.endswith("_compiled")), None)
    init = re.search(r"(?m)^INIT__0_[A-Za-z0-9_]+\(void\)", ctext)
    assert module_init and init, "compiled C module initializer missing"
    substitutions = {
        "COMPILED_MODULE_INIT": module_init,
        "COMPILED_APPLY": closure_symbol("compiledApply"),
        "COMPILED_RETURN": closure_symbol("compiledReturn"),
        "COMPILED_FORWARD": closure_symbol("compiledForward1"),
        "COMPILED_CHAIN_A": closure_symbol("compiledChainA"),
        "COMPILED_CHAIN_C": closure_symbol("compiledChainC"),
        "COMPILED_STEP": closure_symbol("compiledStep"),
        "COMPILED_INC": closure_symbol("compiledInc"),
        "INIT_NAME": init.group(0).split("(", 1)[0],
    }
    host = (distro / "modernization/tests/musttail-stage4b3-host.cpp").read_text()
    for key, value in substitutions.items():
        host = host.replace(key, value)
    (out / "host.cpp").write_text(host)

    clang = run(cc_command()+[ "--version"])
    assert clang.returncode == 0 and bool(clang.stdout.strip()), clang.stdout
    ccompile = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2",
                    "-I" + str(root / "include"), "-c", "compiled.c", "-o", "compiled.o"])
    assert ccompile.returncode == 0, ccompile.stderr
    assembly = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
                    "-I" + str(root / "include"), "compiled.c", "-o", "compiled.s"])
    assert assembly.returncode == 0, assembly.stderr
    asm = (out / "compiled.s").read_text()
    body = assembly_function(asm, r"CFU\d+_compiledStep")
    assert body and re.search(INDIRECT_BRANCH, body.group(0)), (
        "closure-valued compiled tail call is not an indirect tail branch")

    host_obj = run(cxx_command()+[ "-std=c++20", "-I" + str(root / "include"),
                    "-I" + str(distro / "aldor/src"), "-c", "host.cpp", "-o", "host.o"])
    assert host_obj.returncode == 0, host_obj.stderr
    link = run(cxx_command()+[ "host.o", "compiled.o",
                root / "lib/libascomp.a", *archive_group(root / "lib/libfoam.a", root / "lib/libaxllib.a"),
                "-lm", "-lz", "-o", "mixed-host"])
    assert link.returncode == 0, link.stderr

    def small_stack():
        resource.setrlimit(resource.RLIMIT_STACK, (256 * 1024, 256 * 1024))

    quick = run([out / "mixed-host", 100])
    expected = "callbacks=pass\nreturns=pass\nforwarding=pass\nnested=44\ntail=42\n"
    assert quick.returncode == 0 and quick.stdout == expected, (
        quick.returncode, quick.stdout, quick.stderr)
    native = run([out / "mixed-host", 2000000], preexec_fn=small_stack)
    assert native.returncode == 0 and native.stdout == expected, (
        native.returncode, native.stdout, native.stderr)

    print("Stage 4B.3 first-class compiled/interpreted closures: PASS")
    print("  callback arguments both directions; closure returns and forwarding both directions")
    print("  ordinary four-level Compiled→Interpreted→Compiled→Interpreted nesting PASS")
    print("  2,000,000 closure-valued alternating tail transfers; 256 KiB stack PASS")
    print("  strict C99 and optimized compiled-step indirect branch PASS")
    print("  FOAM byte identity and option-off interpreter control PASS")
    print("  " + clang.stdout.splitlines()[0])
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
