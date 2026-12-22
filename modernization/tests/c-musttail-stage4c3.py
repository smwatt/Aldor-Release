#!/usr/bin/env python3
# c-musttail-stage4c3.py: Separate-translation-unit ABI and compatibility
# tests for Strategy C.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Separate-translation-unit ABI and compatibility tests for Strategy C."""
import os
from pathlib import Path
from native_test_toolchain import DIRECT_BRANCH, INDIRECT_BRANCH, assembly_function
from native_test_toolchain import (archive_group, NM_GLOBAL, cc_command, cxx_command,
                                   has_thread_state_symbol, thread_state_definitions)
import re
import resource
import subprocess
import sys
import tempfile


def main():
    root, distro = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = Path(tempfile.mkdtemp(prefix="c-musttail-stage4c3-", dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), LIBPATH=str(root / "lib"),
               PATH=str(root / "bin") + os.pathsep + str(root / "toolbin") +
               os.pathsep + os.environ["PATH"])
    aldor = root / "bin/aldor"
    transfers = 65536 if os.environ.get('ALDOR_TEST_LEVEL','full')=='routine' else 2000000

    def run(args, cwd=out, timeout=300, **kwargs):
        return subprocess.run(list(map(str, args)), cwd=cwd, env=env, text=True,
                              capture_output=True, timeout=timeout, **kwargs)

    def source_text():
        formals = ", ".join(f"a{i}: SI" for i in range(104))
        actuals = ", ".join(f"a{i}" for i in range(104))
        total = " + ".join(f"a{i}" for i in range(104))
        provider = f'''#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
providerF(x: SI): SI == x + 10
providerLoop(back: SI, n: SI): SI == if n = 0 then 42 else
        (back pretend ((SI, SI) -> SI))(providerLoop pretend SI, n - 1)
providerWide({formals}): (SI, SI) == ({total}, {total} + 1)
makeCounter(seed: SI): (SI -> SI, SI -> SI) == {{
        local value: SI := seed;
        read: SI -> SI == (dummy: SI): SI +-> {{ free value; value }};
        write: SI -> SI == (next: SI): SI +-> {{ free value; value := next }};
        (read, write)
}}
'''
        client = f'''#pile
#include "axllib.as"
#library Provider "provider.ao"
import from Provider
macro SI == SingleInteger
import from SI
clientF(x: SI): SI == providerF(x)
clientApply(f: SI -> SI, x: SI): SI == f(x)
clientUseCounter(read: SI -> SI, write: SI -> SI): SI == {{ write(77); read(0) }}
clientLoop(back: SI, n: SI): SI == if n = 0 then 42 else
        (providerLoop pretend ((SI, SI) -> SI))(clientLoop pretend SI, n - 1)
clientWide({formals}): (SI, SI) == providerWide({actuals})
'''
        interp = '''#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI
interpEcho(x: SI): SI == x
interpApply(f: SI -> SI, x: SI): SI == f(x)
'''
        return provider, client, interp

    provider_source, client_source, interp_source = source_text()
    (out / "provider.as").write_text(provider_source)
    (out / "client.as").write_text(client_source)
    (out / "interpreted.as").write_text(interp_source)
    p = run([aldor, "-Qmusttail", "-Fao", "-Fc", "provider.as"])
    assert p.returncode == 0, (p.stdout, p.stderr)
    p = run([aldor, "-Qmusttail", "-Fc", "client.as"])
    assert p.returncode == 0, (p.stdout, p.stderr)
    p = run([aldor, "-Qmusttail", "-Fao", "interpreted.as"])
    assert p.returncode == 0, (p.stdout, p.stderr)

    # The option changes only C lowering; the serialized FOAM must remain exact.
    for stem, source in (("provider", "provider.as"), ("client", "client.as"),
                         ("interpreted", "interpreted.as")):
        off = run([aldor, "-Qno-musttail", "-Ffm=" + stem + "-off.fm", source])
        on = run([aldor, "-Qmusttail", "-Ffm=" + stem + "-on.fm", source])
        assert off.returncode == 0 and on.returncode == 0, (
            stem, off.stdout, off.stderr, on.stdout, on.stderr)
        assert (out / (stem + "-off.fm")).read_bytes() == \
               (out / (stem + "-on.fm")).read_bytes(), (
                   "-Qmusttail changed FOAM for " + stem)

    provider_c, client_c = (out / "provider.c").read_text(), (out / "client.c").read_text()
    assert "fiMustTailAbiN3V2" in provider_c and "fiMustTailAbiN3V2" in client_c, (
        "opt-in C units lack the versioned runtime link guard")
    assert "__attribute__((musttail))" in client_c

    def closure(c_text, name):
        prefix = re.escape(name[:12])
        matches = re.findall(r"(?m)^extern FiClos (G_[A-Za-z0-9_]*__" +
                             prefix + r"[A-Za-z0-9_]*);", c_text)
        assert len(matches) == 1, ("missing/ambiguous exported closure", name, matches)
        return matches[0]

    def module(c_text, name):
        m = re.search(r"(?m)^FiClos (G_[A-Za-z0-9_]+_" +
                      re.escape(name) + r")(?:\s*=|;)", c_text)
        assert m, "missing module initializer closure " + name
        return m.group(1)

    def init(c_text, name):
        m = re.search(r"(?m)^INIT__0_" + re.escape(name) + r"\(void\)", c_text)
        assert m, "missing C unit initializer " + name
        return m.group(0).split("(", 1)[0]

    names = {
        "PROVIDER_MODULE": module(provider_c, "provider"),
        "CLIENT_MODULE": module(client_c, "client"),
        "PROVIDER_F": closure(provider_c, "providerF"),
        "PROVIDER_LOOP": closure(provider_c, "providerLoop"),
        "PROVIDER_WIDE": closure(provider_c, "providerWide"),
        "MAKE_COUNTER": closure(provider_c, "makeCounter"),
        "CLIENT_F": closure(client_c, "clientF"),
        "CLIENT_APPLY": closure(client_c, "clientApply"),
        "CLIENT_COUNTER": closure(client_c, "clientUseCounter"),
        "CLIENT_LOOP": closure(client_c, "clientLoop"),
        "CLIENT_WIDE": closure(client_c, "clientWide"),
        "INIT_PROVIDER": init(provider_c, "provider"),
        "INIT_CLIENT": init(client_c, "client"),
    }
    host = r'''#include "axltop.h"
#include "archive.h"
#include "fint.h"
#include "foam_c.h"
#include <cstdio>
#include <vector>
#include <string>
#include <sys/resource.h>
#include <unistd.h>
extern String compRootDir;
extern "C" int INIT_PROVIDER(void);
extern "C" int INIT_CLIENT(void);
extern "C" FiClos PROVIDER_MODULE, CLIENT_MODULE;
extern "C" FiClos PROVIDER_F, PROVIDER_LOOP, PROVIDER_WIDE, MAKE_COUNTER;
extern "C" FiClos CLIENT_F, CLIENT_APPLY, CLIENT_COUNTER, CLIENT_LOOP, CLIENT_WIDE;
using Entry = FiGenericEntry;
static FiWord invoke(FiClos c, const std::vector<FiWord>& a) {
    if (!c || !c->prog || !c->prog->fcall || a.size() > 104) return ~FiWord(0);
    FiWord x[FI_GENERIC_ABI_N] = {0, 0, 0};
    for (unsigned i=0; i<a.size() && i<FI_GENERIC_ABI_N; ++i) x[i]=a[i];
    if (a.size() > FI_GENERIC_ABI_N) {
        unsigned long n=(unsigned long)(a.size()-FI_GENERIC_ABI_N);
        bool exceptional=n>FI_GENERIC_TRANSFER_WORDS;
        if (exceptional) fiMustTailEnsureExceptionalBuffer(n);
        FiWord *b=exceptional?fiThreadState.exceptionalBuffer:fiThreadState.argBuffer;
        for (unsigned i=FI_GENERIC_ABI_N; i<a.size(); ++i) b[i-FI_GENERIC_ABI_N]=a[i];
    }
    return ((Entry)c->prog->fcall)(c->env,x[0],x[1],x[2]);
}
static void moduleInit(FiClos c) { ((void (*)(FiEnv))c->prog->fun)(c->env); }
int main(int argc,char **argv) {
    if (argc!=2) return 64;
    osInit(); compRootDir=osGetEnv("ALDORROOT"); compInit();
    std::string root=compRootDir;
    arAddLibraryFile(strCopy((root+"/lib/libaxllib.al").c_str()));
    arAddLibraryFile(strCopy((root+"/lib/libaldor.al").c_str()));
    fintBridgePrepare(); fintFile(FileName::parse(argv[1]));
    FiClos interpreted=fintBridgeMakeClosure((char*)"interpApply");
    FiClos interpUnary=fintBridgeMakeClosure((char*)"interpEcho");
    if (!interpreted || !interpUnary || !interpreted->prog->fcall ||
        !interpUnary->prog->fcall) return 3;
    fintBridgeSetActive(1);
    if (INIT_PROVIDER()!=0 || INIT_CLIENT()!=0) return 4;
    moduleInit(PROVIDER_MODULE); moduleInit(CLIENT_MODULE);
    if (invoke(CLIENT_F,{32})!=42) return 5;
    if (invoke(CLIENT_APPLY,{(FiWord)PROVIDER_F,32})!=42) return 6;
    if (invoke(CLIENT_APPLY,{(FiWord)interpUnary,33})!=33) return 7;
    if (invoke(interpreted,{(FiWord)PROVIDER_F,32})!=42) return 8;
    FiWord readWord=invoke(MAKE_COUNTER,{5});
    FiClos read=(FiClos)readWord, write=(FiClos)fiThreadState.argBuffer[0];
    fiStoForceGC();
    if (!read || !write || invoke(CLIENT_COUNTER,{(FiWord)read,(FiWord)write})!=77 ||
        invoke(read,{0})!=77) return 9;
    // Reenter both adapters after collection, in reverse order.
    if (invoke(interpreted,{(FiWord)PROVIDER_F,33})!=43 ||
        invoke(CLIENT_APPLY,{(FiWord)interpUnary,34})!=34) return 13;
    std::vector<FiWord> wide(104,1);
    FiWord w0=invoke(CLIENT_WIDE,wide), w1=fiThreadState.argBuffer[0];
    if (w0!=104 || w1!=105) return 10;
    struct rlimit stackLimit={256*1024,256*1024};
    if (setrlimit(RLIMIT_STACK,&stackLimit)!=0) return 11;
    if (invoke(PROVIDER_LOOP,{(FiWord)CLIENT_LOOP,2000000})!=42) return 12;
    std::printf("cross-unit=pass interpreted=pass captured=pass wide=pass tail=pass tls=%p\n",
                (void*)&fiThreadState);
    fintBridgeSetActive(0); fintFini(); compFini(); return 0;
}
'''
    for key, value in names.items():
        host = host.replace(key, value)
    host = host.replace('2000000', str(transfers))
    (out / "host.cpp").write_text(host)

    for source, obj in (("provider.c", "provider.o"), ("client.c", "client.o")):
        p = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2",
                 "-I" + str(root / "include"), "-c", source, "-o", obj])
        assert p.returncode == 0, (source, p.stderr)
    p = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2", "-S",
             "-I" + str(root / "include"), "client.c", "-o", "client.s"])
    assert p.returncode == 0, p.stderr
    asm = (out / "client.s").read_text()
    for proc in ("clientLoop", "clientWide"):
        body = assembly_function(asm, r"CFU\d+_" + proc)
        assert body and re.search(INDIRECT_BRANCH, body.group(0)), (
            proc + " cross-unit tail edge lacks an indirect tail branch")
    p = run(cxx_command()+[ "-std=c++20", "-I" + str(root / "include"),
             "-I" + str(distro / "aldor/src"), "-c", "host.cpp", "-o", "host.o"])
    assert p.returncode == 0, p.stderr
    p = run(cxx_command()+[ "host.o", "provider.o", "client.o",
             root / "lib/libascomp.a", *archive_group(root / "lib/libfoam.a", root / "lib/libaxllib.a"),
             "-lm", "-lz", "-o", "cross-unit"])
    assert p.returncode == 0, p.stderr
    p = run([out / "cross-unit", out / "interpreted.ao"], timeout=300)
    assert p.returncode == 0 and "cross-unit=pass" in p.stdout, (p.returncode, p.stdout, p.stderr)

    nm = run([*NM_GLOBAL, "provider.o"])
    assert nm.returncode == 0 and has_thread_state_symbol(nm.stdout)
    nm2 = run([*NM_GLOBAL, "client.o"])
    assert nm2.returncode == 0 and has_thread_state_symbol(nm2.stdout)
    linked_nm = run([*NM_GLOBAL, "cross-unit"])
    assert linked_nm.returncode == 0
    state_defs = thread_state_definitions(linked_nm.stdout)
    assert len(state_defs) == 1, state_defs

    # Exercise both supported mixed-version directions. An opt-in caller may
    # use its guarded legacy typed fallback for a null-fcall provider; a legacy
    # caller must use the new provider's retained typed .fun entry.
    for provider_opt, client_opt, label in (
            ("-Qno-musttail", "-Qmusttail", "new-client-old-provider"),
            ("-Qmusttail", "-Qno-musttail", "old-client-new-provider")):
        case = out / label
        case.mkdir()
        (case / "provider.as").write_text(provider_source)
        (case / "client.as").write_text(client_source)
        p = run([aldor, provider_opt, "-Fao", "-Fc", "provider.as"], cwd=case)
        assert p.returncode == 0, (label, p.stdout, p.stderr)
        p = run([aldor, client_opt, "-Fc", "client.as"], cwd=case)
        assert p.returncode == 0, (label, p.stdout, p.stderr)
        pc, cc = (case / "provider.c").read_text(), (case / "client.c").read_text()
        if client_opt == "-Qno-musttail":
            assert "fiMustTailAbiN3V2" not in cc and "musttail" not in cc
        else:
            assert "fiMustTailAbiN3V2" in cc
        pm, cm = module(pc, "provider"), module(cc, "client")
        pf, cf = closure(pc, "providerF"), closure(cc, "clientF")
        pi, ci = init(pc, "provider"), init(cc, "client")
        compat_host = f'''#include "foam_c.h"
#include <cstdio>
extern "C" int {pi}(void); extern "C" int {ci}(void);
extern "C" FiClos {pm}, {cm}, {pf}, {cf};
static void init(FiClos c) {{ ((void (*)(FiEnv))c->prog->fun)(c->env); }}
int main() {{
 if ({pi}()!=0 || {ci}()!=0) return 2;
 init({pm}); init({cm});
 if (({pf}->prog->fcall != 0) != {"false" if provider_opt == "-Qno-musttail" else "true"}) return 3;
 FiWord result;
 if ({"true" if client_opt == "-Qmusttail" else "false"})
   result=((FiGenericEntry){cf}->prog->fcall)({cf}->env,32,0,0);
 else result=((FiWord (*)(FiEnv,FiWord)){cf}->prog->fun)({cf}->env,32);
 std::printf("compat={label}\\n"); return result==42?0:1;
}}
'''
        (case / "compat.cpp").write_text(compat_host)
        for src, obj in (("provider.c", "provider.o"), ("client.c", "client.o")):
            p = run(cc_command()+[ "-std=c99", "-pedantic-errors", "-O2",
                     "-I" + str(root / "include"), "-c", src, "-o", obj], cwd=case)
            assert p.returncode == 0, (label, src, p.stderr)
        p = run(cxx_command()+[ "-std=c++20", "-I" + str(root / "include"),
                 "-c", "compat.cpp", "-o", "compat.o"], cwd=case)
        assert p.returncode == 0, (label, p.stderr)
        p = run(cxx_command()+[ "compat.o", "provider.o", "client.o",
                 root / "lib/libascomp.a", *archive_group(root / "lib/libfoam.a",
                 root / "lib/libaxllib.a"), "-lm", "-lz", "-o", "compat"], cwd=case)
        assert p.returncode == 0, (label, p.stderr)
        p = run([case / "compat"], cwd=case)
        assert p.returncode == 0 and f"compat={label}" in p.stdout, (
            label, p.returncode, p.stdout, p.stderr)
    print("Stage 4C.3 separate-unit generic ABI: PASS")
    print(f"  independent provider/client C99 objects; indirect mixed tail chain: {transfers:,} on 256 KiB stack")
    print("  cross-unit exceptional 104-argument/two-result transfer and shared captured mutation PASS")
    print("  compiled/interpreted callbacks cross module boundary; one runtime TLS state definition")
    print("  versioned runtime link guard and optimized cross-unit tail branches PASS")
    print("  legacy typed caller/provider pairings in both ABI directions PASS")
    print("  artifacts: " + str(out))


if __name__ == "__main__":
    main()
