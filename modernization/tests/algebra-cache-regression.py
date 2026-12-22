#!/usr/bin/env python3
# algebra-cache-regression.py: Exercise Algebra matrix cache fingerprints
# with a synthetic toolchain.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise Algebra matrix cache fingerprints with a synthetic toolchain."""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

distro = pathlib.Path(sys.argv[1]).resolve()
matrix = distro / "modernization/algebra-matrix.sh"
started = time.monotonic()


def write(path, data, executable=False):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data)
    if executable:
        path.chmod(0o755)


def make_fixture(base):
    base = pathlib.Path(base)
    root = base / "root"
    src = base / "source"
    out = base / "out"
    (root / "bin").mkdir(parents=True)
    (root / "toolbin").mkdir()
    for name in ("aldor", "libaldor.al", "libaldor.a", "libalgebra.al",
                 "libalgebra.a", "libalgebra-gmp.al", "libalgebra-gmp.a",
                 "libfoam.a", "libfoam-gmp.a"):
        path = root / ("bin/aldor" if name == "aldor" else "lib/" + name)
        write(path, "#!/bin/sh\n" if name == "aldor" else "synthetic " + name + "\n",
              executable=name == "aldor")
    extract = root / "toolbin/extract"
    write(extract, "#!/bin/sh\ncp \"$4\" \"$3\"\n", executable=True)
    # The production invocation is: extract -mALDORTEST -o output source.
    testcmp = root / "toolbin/testcmp"
    write(testcmp, "#!/bin/sh\ncmp \"$1\" \"$2\"\n", executable=True)
    (src / "lib/algebra/src").mkdir(parents=True)
    (src / "lib/algebra/test/testout").mkdir(parents=True)
    (src / "modernization/baselines").mkdir(parents=True)
    write(src / "modernization/algebra-matrix.sh", matrix.read_text())
    write(src / "lib/algebra/test/build.sh", "#!/bin/sh\nexit 0\n")
    write(src / "modernization/baselines/v0.04-algebra-std-gmp.tsv", "baseline\n")
    make_test(src, "alpha", "source one\n", "matrix-output\n")
    compiler_dir = base / "compiler"
    compiler_dir.mkdir()
    compiler = compiler_dir / "cc-probe"
    write(compiler, "#!/bin/sh\necho synthetic compiler A\n", executable=True)
    gmp = base / "gmp"
    write(gmp / "lib/libgmp.a", "synthetic GMP library\n")
    write(gmp / "include/gmp.h", "/* synthetic GMP header */\n")
    return root, src, out, compiler, gmp


def make_test(src, name, source, expected):
    write(src / "lib/algebra/src" / (name + ".as"), "-- ALDORTEST\n" + source)
    write(src / "lib/algebra/test/testout" / (name + ".out"), expected)


def run(root, src, out, compiler, gmp):
    env = os.environ.copy()
    env.update({
        "PATH": str(root / "toolbin") + os.pathsep + env.get("PATH", ""),
        "ALDOR_CC": str(compiler), "ALDOR_CXX": str(compiler),
        "ALDOR_GMP_PREFIX": str(gmp), "ALDOR_TOOLCHAIN": "synthetic",
    })
    proc = subprocess.run(["bash", str(matrix), "synthetic", str(root),
                           str(src), str(out), "5"], env=env,
                          text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT)
    if proc.returncode:
        raise AssertionError("matrix runner failed:\n" + proc.stdout)
    return proc.stdout


def assert_rows(out, names):
    rows = (out / "results.tsv").read_text().splitlines()[1:]
    found = [(row.split("\t")[1], row.split("\t")[2], row.split("\t")[5])
             for row in rows]
    expected = [(backend, name, "YES") for backend in ("std", "gmp")
                for name in names]
    assert found == expected, (found, expected)


def no_resume(output):
    assert "resumed" not in output, output


def all_resume(output, count):
    assert output.count("resumed") == count, output


with tempfile.TemporaryDirectory(prefix="aldor-algebra-cache-") as temp:
    base = pathlib.Path(temp) / "one"
    root, src, out, compiler, gmp = make_fixture(base)

    # Aldor emits a tiny executable for the synthetic extracted input.
    write(root / "bin/aldor", """#!/bin/sh
testfile=
for arg do case "$arg" in *.test.as) testfile=$arg;; esac; done
name=${testfile%.test.as}
cat > "$name.test" <<'DRIVER'
#!/bin/sh
echo matrix-output
DRIVER
chmod +x "$name.test"
""", executable=True)

    out1 = run(root, src, out, compiler, gmp)
    no_resume(out1)
    assert_rows(out, ["alpha"])
    out2 = run(root, src, out, compiler, gmp)
    all_resume(out2, 2)

    # A reference-only change invalidates the prior YES; restoration is stable.
    ref = src / "lib/algebra/test/testout/alpha.out"
    ref.write_text("obsolete\n")
    no_resume(run(root, src, out, compiler, gmp))
    assert "\tNO\t" in (out / "results.tsv").read_text()
    ref.write_text("matrix-output\n")
    no_resume(run(root, src, out, compiler, gmp))
    all_resume(run(root, src, out, compiler, gmp), 2)

    # A source-only change also invalidates and then resumes normally.
    source = src / "lib/algebra/src/alpha.as"
    source.write_text(source.read_text() + "-- changed source\n")
    no_resume(run(root, src, out, compiler, gmp))
    all_resume(run(root, src, out, compiler, gmp), 2)

    # Adding and removing a registered test both change the complete inventory.
    make_test(src, "beta", "source two\n", "matrix-output\n")
    no_resume(run(root, src, out, compiler, gmp))
    assert_rows(out, ["alpha", "beta"])
    all_resume(run(root, src, out, compiler, gmp), 4)
    (src / "lib/algebra/src/beta.as").unlink()
    (src / "lib/algebra/test/testout/beta.out").unlink()
    no_resume(run(root, src, out, compiler, gmp))
    assert_rows(out, ["alpha"])

    # Extractor implementation and selected host compiler identity are inputs.
    extract = root / "toolbin/extract"
    extract.write_text(extract.read_text() + "# implementation revision\n")
    no_resume(run(root, src, out, compiler, gmp))
    all_resume(run(root, src, out, compiler, gmp), 2)
    compiler_b = compiler.parent / "cc-probe-b"
    write(compiler_b, "#!/bin/sh\necho synthetic compiler B\n", executable=True)
    no_resume(run(root, src, out, compiler_b, gmp))
    all_resume(run(root, src, out, compiler_b, gmp), 2)

    # Identical inputs at different absolute roots produce the same key.
    other_base = pathlib.Path(temp) / "two"
    root2, src2, out2, compiler2, gmp2 = make_fixture(other_base)
    write(root2 / "bin/aldor", (root / "bin/aldor").read_text(), executable=True)
    write(root2 / "toolbin/extract", extract.read_text(), executable=True)
    write(root2 / "toolbin/testcmp", (root / "toolbin/testcmp").read_text(), executable=True)
    compiler2.unlink()
    compiler2 = compiler2.parent / compiler_b.name
    write(compiler2, compiler_b.read_text(), executable=True)
    # Match the source edits and expected output of the first fixture.
    (src2 / "lib/algebra/src/alpha.as").write_text(source.read_text())
    key1 = (out / "input.sha256").read_text()
    run(root2, src2, out2, compiler2, gmp2)
    key2 = (out2 / "input.sha256").read_text()
    assert key1 == key2, (key1, key2)

print("Algebra cache fingerprint regressions: 7 PASS")
print("elapsed: %.3fs" % (time.monotonic() - started))
