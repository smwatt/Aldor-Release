#!/usr/bin/env python3
# compiler-incremental.py: Persistent compiler objects; compiler depfiles,
# argv-based execution, staged outputs.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Persistent compiler objects; compiler depfiles, argv-based execution, staged outputs."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import shlex
import subprocess
import sys
import tempfile
import time

env = os.environ
distro = Path(sys.argv[1])
nflags = int(sys.argv[2])
flags = sys.argv[3:3+nflags]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--clean", action="store_true", help="remove only compiler cache")
parser.add_argument("--rebuild", action="store_true", help="ignore all cached compilation")
parser.add_argument("--extra-cxxflag", action="append", default=[], help="one extra argv element")
parser.add_argument("--extra-cflag", action="append", default=[], help="one extra C99 argv element")
args = parser.parse_args(sys.argv[3+nflags:])
flags += args.extra_cxxflag
root = Path(env["ALDORROOT"])
src = distro / "aldor/src"
cache = root / ".compiler-incremental"
# Lock lives outside the removable cache. flock is released even on failure.
lock = open(root / ".compiler-incremental.lock", "a")
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit("Another incremental compiler builder is running")
if args.clean:
    if cache.exists():
        shutil.rmtree(cache)
    print("Compiler cache cleaned; installed compiler retained")
    sys.exit(0)
cache.mkdir(exist_ok=True)
sources = env["ALDOR_INCREMENTAL_SOURCES"].split()
native_c=set(env.get("ALDOR_INCREMENTAL_NATIVE_C", "").split())
ldflags=shlex.split(env.get("ALDOR_INCREMENTAL_LDFLAGS", ""))
if env.get("ALDOR_GMP_LIB_DIR"):
    ldflags.insert(0, "-L"+env["ALDOR_GMP_LIB_DIR"])
cflags=shlex.split(env.get("ALDOR_INCREMENTAL_CFLAGS", "-std=c99"))+args.extra_cflag
if env.get("ALDOR_GMP_INCLUDE_DIR"):
    cflags.insert(0, "-I"+env["ALDOR_GMP_INCLUDE_DIR"])
if len({Path(s).stem for s in sources + ["main.cpp", "main_t.cpp"]}) != len(sources)+2:
    sys.exit("Duplicate compiler object basename")
archive = root / "lib" / ("libascomp." + env["ALDOR_LIBEXT"])
bins = [root / "bin" / (s + env["ALDOR_EXEEXT"]) for s in ("aldor", "aldor_t")]


def run(argv, **kw):
    return subprocess.run([str(x) for x in argv], check=True, **kw)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def identity(name):
    path = Path(shutil.which(name) or name).resolve()
    p = subprocess.run([str(path), "--version"], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT)
    return [str(path), path.stat().st_mtime_ns, digest(path), p.stdout.decode(errors="replace")]


def artifact(path):
    return [str(path), digest(path)] if path.exists() else [str(path), None]


def dependencies(path):
    # -MT uses a fixed target, so no colon/path ambiguity. Decode GCC make
    # escaping (spaces, #, backslashes, $$); no shell or make evaluation.
    text = path.read_text().replace("\\\n", "")
    text = text.split(":", 1)[1]
    return [Path(t.replace("$$", "$")) for t in
            re.findall(r"(?:\\.|[^\s])+", text)
            for t in [re.sub(r"\\(.)", r"\1", t)]]


started = time.monotonic()
state_path = cache / "state.json"
try:
    old = json.loads(state_path.read_text())
except (OSError, ValueError):
    old = {}
# Environment affecting compiler include search, target selection and linking.
config_env = {k: v for k, v in env.items()
              if k.startswith(("ALDOR_", "MACOSX_", "SDK", "CPATH", "CPLUS_INCLUDE",
                               "C_INCLUDE", "LIBRARY_PATH", "COMPILER_PATH", "GCC_EXEC_PREFIX",
                               "SOURCE_DATE_EPOCH", "DEVELOPER_DIR", "MACHINE"))}
policy = [flags, cflags, ldflags, sorted(native_c), identity(env["HOST_CC"]), identity(env["HOST_CXX"]), config_env, str(src), str(root),
          sources, digest(__file__), digest(distro / "build-fns.sh"),
          (root / "build.log").stat().st_mtime_ns if (root / "build.log").exists() else None,
          digest(src / "build.sh"), digest(src / "OkFiles.sh")]
if sys.platform == "darwin":
    sdk = Path(env.get("ALDOR_MACOS_SDK") or env.get("SDKROOT") or
               subprocess.check_output(["xcrun", "--show-sdk-path"]).decode().strip())
    policy.append([str(sdk.resolve()), sdk.stat().st_mtime_ns,
                   [artifact(sdk / f) for f in ("SDKSettings.json", "SDKSettings.plist")]])
policy = hashlib.sha256(json.dumps(policy, sort_keys=True).encode()).hexdigest()
tools = [identity(env[k]) for k in ("HOST_AR", "HOST_RANLIB") if env.get(k) != ":"]
tools += [artifact(distro / "aldor/tools/unix/doar"),
          artifact(distro / "aldor/tools/unix/doranlib")]
if env.get("ALDOR_LIBTOOL"):
    tools.append(identity(env["ALDOR_LIBTOOL"]))
tool_policy = hashlib.sha256(json.dumps(tools).encode()).hexdigest()
external = old.get("outputs") != [artifact(p) for p in [archive] + bins]
force = args.rebuild or old.get("policy") != policy or external
# Install exactly the full compiler's inputs, without gratuitous mtime changes.
for name in ("basic.typ aldor.conf sample.terminfo foam_c.h foam_c0.h cport.h "
             "platform.h cconfig.h fenvport.h optcfg.h foamopt.h "
             "foam_box.h machineops.h foamc_types.h foamc_core.h foamc_int.h foamc_bits.h foamc_float.h foamc_boxflo.h "
             "foamc_float16.h foamc_float128.h foamc_float128_arith.h foamc_char.h foamc_conv.h foamc_adapter.h foamc_chain.h").split():
    dest = root / "include" / name
    if not dest.exists() or digest(dest) != digest(src / name):
        shutil.copyfile(src / name, dest)

compiled = []
objects = {}
try:
    with tempfile.TemporaryDirectory(prefix="stage-", dir=cache) as td:
        stage = Path(td)
        for name in sources + ["main.cpp", "main_t.cpp"]:
            obj = cache / (Path(name).stem + "." + env["ALDOR_OBJEXT"])
            dep = obj.with_suffix(".d")
            signature = obj.with_suffix(".json")
            dirty = force or not obj.exists() or not dep.exists()
            if not dirty:
                try:
                    dirty = json.loads(signature.read_text()) != [digest(obj), digest(dep)]
                    dirty |= any(not p.exists() or p.stat().st_mtime_ns > obj.stat().st_mtime_ns
                                 for p in dependencies(dep))
                except (OSError, ValueError, IndexError):
                    dirty = True
            if dirty:
                # Invalidate completion before changing cached objects, including
                # when interrupted outside the handled exception paths.
                state_path.unlink(missing_ok=True)
                print("COMPILE", name, flush=True)
                out, df = stage / obj.name, stage / dep.name
                includes = ["-I" + str(src)] if name in ("main.cpp", "main_t.cpp") else [
                    "-I" + str(root / "include"), "-I" + str(src)]
                compiler=env["HOST_CC"] if name in native_c else env["HOST_CXX"]
                compile_flags=cflags if name in native_c else flags
                run([compiler] + compile_flags +
                    (["-x", "c++"] if name.endswith(".c") and name not in native_c else []) +
                    includes + ["-MD", "-MF", df, "-MT", "object", "-c", src/name, "-o", out],
                    cwd=root / "lib")
                os.replace(out, obj)
                os.replace(df, dep)
                signature.write_text(json.dumps([digest(obj), digest(dep)]))
                compiled.append(name)
            objects[name] = obj
        # Build products are staged together; failed compile/archive/link never
        # replaces a working installed compiler. Missing completion state retries.
        rebuild_archive = force or any(s in compiled for s in sources) or old.get("tools") != tool_policy
        staged_archive = stage / archive.name
        if rebuild_archive:
            state_path.unlink(missing_ok=True)
            print("ARCHIVE", archive.name, flush=True)
            run(["bash", distro/"aldor/tools/unix/doar", "r", staged_archive] +
                [objects[s] for s in sources])
            run(["bash", distro/"aldor/tools/unix/doranlib", staged_archive])
        links = []
        for name, binary in zip(("main.cpp", "main_t.cpp"), bins):
            if rebuild_archive or name in compiled or external:
                print("LINK", binary.name, flush=True)
                target = stage / binary.name
                run([env["HOST_CXX"]] + flags + ["-I"+str(src), "-o", target,
                    objects[name], staged_archive if rebuild_archive else archive] + ldflags + ["-lm", "-lz"])
                target.chmod(target.stat().st_mode | 0o111)
                if sys.platform == "darwin":
                    run(["codesign", "--force", "--sign", "-", target])
                links.append((target, binary))
        if rebuild_archive:
            os.replace(staged_archive, archive)
        for target, binary in links:
            os.replace(target, binary)
        state = {"policy": policy, "tools": tool_policy,
                 "outputs": [artifact(p) for p in [archive] + bins]}
        tmp = cache / "state.new"
        tmp.write_text(json.dumps(state, indent=2))
        os.replace(tmp, state_path)
        print(f"Compiled {len(compiled)}; archived {int(rebuild_archive)}; linked {len(links)}; "
              f"elapsed {time.monotonic()-started:.2f}s")
except (subprocess.CalledProcessError, OSError) as exc:
    # Objects published before a later failure must not suppress repair.
    state_path.unlink(missing_ok=True)
    sys.exit(str(exc))
