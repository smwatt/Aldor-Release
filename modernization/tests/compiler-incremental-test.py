#!/usr/bin/env python3
# compiler-incremental-test.py: Acceptance checks against an existing
# verified root; no library rebuild.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Acceptance checks against an existing verified root; no library rebuild."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

p = argparse.ArgumentParser()
p.add_argument("root", type=Path)
a = p.parse_args()
root = a.root.resolve()
distro = Path(__file__).resolve().parents[2]
src = distro / "aldor/src"
env = dict(os.environ, ALDORROOT=str(root))
out = root / "incremental-validation"
out.mkdir(exist_ok=True)
results = []


def build(label, options=(), expected=None, fail=False, extra_env=None):
    start = time.monotonic()
    r = subprocess.run(["bash", str(distro/"compiler-incremental.sh"), *options],
                       env=dict(env, **(extra_env or {})), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    (out/(label+".log")).write_text(r.stdout)
    units = re.findall(r"^COMPILE (.+)$", r.stdout, re.M)
    assert (r.returncode != 0) == fail, r.stdout
    if expected is not None:
        assert set(units) == set(expected), (label, units, expected)
    record = dict(label=label, seconds=round(time.monotonic()-start, 2),
                  compiled=len(units), archive=r.stdout.count("ARCHIVE "),
                  links=len(re.findall(r"^LINK ", r.stdout, re.M)), status=r.returncode)
    results.append(record)
    print(record, flush=True)
    return record


def touched(path, action):
    st = path.stat()
    try:
        path.touch()
        return action()
    finally:
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))


def hashes():
    return [hashlib.sha256(f.read_bytes()).hexdigest() for f in
            [root/"lib/libascomp.a", root/"bin/aldor", root/"bin/aldor_t"]]


assert build("noop", expected=[])["links"] == 0
# Observed populated depfiles provide the independent complete source inventory.
all_units = [d.stem + (".cpp" if (src/(d.stem+".cpp")).exists() else ".c")
             for d in (root/".compiler-incremental").glob("*.d")]
assert all_units and "foamc_core.c" in all_units and "foamc_dispatch.c" in all_units

r = touched(src/"buffer.cpp", lambda: build("source", expected=["buffer.cpp"]))
assert (r["archive"], r["links"]) == (1, 2)
touched(src/"foamc_core.c", lambda: build("C99-source", expected=["foamc_core.c"]))
for label,header in [("header",src/"xfloat.h"),("C99-header",src/"foamc_int.h")]:
    # Independent expected closure from compiler-generated depfiles before touching.
    expected = []
    for dep in (root/".compiler-incremental").glob("*.d"):
        text = dep.read_text().replace("\\\n", "")
        deps = [re.sub(r"\\(.)", r"\1", x).replace("$$", "$")
                for x in re.findall(r"(?:\\.|[^\s])+", text.split(":", 1)[1])]
        if str(header) in deps:
            name = dep.stem
            expected.append(name + (".cpp" if (src/(name+".cpp")).exists() else ".c"))
    assert expected
    touched(header, lambda: build(label, expected=expected))
r = build("C99-flags", ["--extra-cflag=-DBUILD36_C99_CACHE_CHECK=1"])
assert r["compiled"] == len(all_units)
assert build("C99-flags-noop", ["--extra-cflag=-DBUILD36_C99_CACHE_CHECK=1"], expected=[])["links"] == 0
r = build("flags", ["--extra-cxxflag=-DBUILD36_CACHE_CHECK=1"])
assert r["compiled"] == len(all_units)
r = build("flags-noop", ["--extra-cxxflag=-DBUILD36_CACHE_CHECK=1"], expected=[])
assert r["links"] == 0
before = hashes()
build("failure", ["--extra-cxxflag=-include", "--extra-cxxflag=build36-missing-header"], fail=True)
assert hashes() == before, "Failed compilation changed installed compiler"
assert build("recovery")["compiled"] == len(all_units)
# Fail the SECOND executable link, after the first has successfully staged.
# Preserve the archive and both executable hashes, not merely exit status.
with tempfile.TemporaryDirectory(prefix="link-failure-", dir=out) as td:
    wrapper = Path(td) / "cxx"
    wrapper.write_text("""#!/bin/bash
for arg in "$@"; do
    case "$arg" in
        */aldor_t) echo "Injected second-link failure" >&2; exit 1 ;;
    esac
done
exec "$ALDOR_LINK_TEST_CXX" "$@"
""")
    wrapper.chmod(0o755)
    before = hashes()
    real_cxx = env.get("ALDOR_CXX") or env.get("HOST_CXX") or env.get("CXX") or "c++"
    r = build("second-link-failure", fail=True, extra_env={
        "ALDOR_CXX": str(wrapper), "ALDOR_LINK_TEST_CXX": real_cxx})
    assert r["archive"] == 1 and r["links"] == 2
    assert "Injected second-link failure" in (out/"second-link-failure.log").read_text()
    assert hashes() == before, "Failed second link changed installed compiler"
    assert not (root/".compiler-incremental/state.json").exists()
assert build("link-recovery")["compiled"] == len(all_units)
assert build("final-noop", expected=[])["links"] == 0
(out/"results.json").write_text(json.dumps(results, indent=2)+"\n")
