#!/usr/bin/env python3
# optimized-compiler-metadata.py: Compile the complete compiler at O2/UBSan
# and execute the real Arr regression.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Compile the complete compiler at O2/UBSan and execute the real Arr regression.

The private clone retains the matching installed AO/runtime inputs, then replaces
ALL compiler implementation objects and executables using the normal incremental
builder. It never modifies or reseals the original full installation.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
from native_test_toolchain import cxx_command


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='optimized-metadata-',dir=scratch))
    private=out/'root';private.mkdir()
    for name in ('.aldor-distro-source',):
        shutil.copyfile(root/name,private/name)
    # This is a compiler-only clone, not a complete-installation acceptance seal.
    (private/'testout').mkdir()
    env=dict(os.environ,ALDORROOT=str(private),ALDORTMP=str(private/'tmp'),
             PYTHONDONTWRITEBYTECODE='1')
    results,commands={},[]
    def run(name,argv,environment):
        p=subprocess.run(list(map(str,argv)),env=environment,capture_output=True,text=True,timeout=1200)
        (out/(name+'.out')).write_text(p.stdout);(out/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=list(map(str,argv)),exit=p.returncode))
        return p
    # The cloned AO/runtime inputs retain their origin. Establish the current
    # compiler-only profile independently; never relabel the original install
    # or renew a complete-build seal after replacing compiler components.
    p=run('compiler-profile',['bash','-c',
        'source "$1"; aldor_require_build_profile build','compiler-profile',src/'build-fns.sh'],env)
    results['current-compiler-profile']=dict(passed=int(p.returncode==0),failed=int(p.returncode!=0),skipped=0)
    if p.returncode:
        raise SystemExit('Cannot establish private compiler profile; see '+str(out))
    for name in ('bin','include','lib','toolbin','share'):
        shutil.copytree(root/name,private/name,symlinks=True)
    # Test dispatchers are test dependencies, not products of the compiler
    # archive. Rebuild the actual driver rather than inherit an older -keep/
    # comparison implementation from the retained installation.
    toolsrc=src/'aldor/subcmd/testaldor'
    p=run('testaldor',['bash','-c',
        'source "$1"; ccCmd -I"$2/aldor/src" "$2/aldor/subcmd/testaldor/testaldor.c" "$2/aldor/subcmd/testaldor/util.c" -o "$3/toolbin/testaldor"',
        'test-driver',src/'build-fns.sh',src,private],env)
    results['current-testaldor-driver']=dict(passed=int(p.returncode==0 and not p.stderr),failed=int(p.returncode!=0 or bool(p.stderr)),skipped=0)
    shutil.copyfile(src/'build-fns.sh',private/'toolbin/build-fns.sh')
    flags=['-O2','-fsanitize=undefined','-fno-sanitize-recover=all']
    command=['bash',src/'compiler-incremental.sh','--rebuild',
             *['--extra-cxxflag='+f for f in flags],
             *['--extra-cflag='+f for f in flags]]
    p=run('build',command,env)
    clean_build=p.returncode==0 and not re.search(r'(?im)(?:warning:|error:|runtime error:)',p.stderr)
    results['complete-optimized-sanitized-compiler']=dict(passed=int(clean_build),failed=int(not clean_build),skipped=0)
    if not p.returncode:
        raw=out/'arr-results.json'
        # The actual Arr runner links metadata helpers against the instrumented
        # archive, so those helpers must link the same sanitizer runtime too.
        child=dict(env,HOST_CXX=shlex.join(cxx_command()+['-fsanitize=undefined']),
                   ALDOR_PRIMITIVE_RESULT_FILE=str(raw))
        p=run('arr',['python3',src/'modernization/tests/foam-arr-regression.py',private,src],child)
        if raw.is_file():
            data=json.loads(raw.read_text());results.update(data['results'])
        if p.returncode or not raw.is_file():
            results['real-Arr-regression-process']=dict(passed=0,failed=1,skipped=0)
        elif not any(row.get('failed') for row in results.values()):
            results['real-Arr-regression-process']=dict(passed=1,failed=0,skipped=0)
        packed=out/'packed-selector-results.json'
        child['ALDOR_PRIMITIVE_RESULT_FILE']=str(packed)
        command=['python3',src/'modernization/tests/foam-hosted-scalar-regression.py',
                 private,src,'--legacy-only','--jobs','2','--q-level','0','--q-level','3']
        for case in ('legacy-158-SFloToDFlo-positive-zero-bits',
                     'legacy-special-het-reference-operations',
                     'legacy-special-box-reference-additions'):
            command+=['--case',case]
        p=run('packed-selectors',command,child)
        if packed.is_file():
            data=json.loads(packed.read_text())
            results.update({'packed-selector/'+key:value for key,value in data['results'].items()})
        results['real-packed-selector-process']=dict(passed=int(p.returncode==0 and packed.is_file()),
            failed=int(p.returncode!=0 or not packed.is_file()),skipped=0)
        p=run('selftests',['bash','-c','cd -- \"$1\" && exec bash build.sh test','selftests',src/'aldor/test'],env)
        # Use the real dispatcher (which checks every registered identity),
        # not an inferred suite size or a hand-written compiler test list.
        observed=len(re.findall(r'^>> .+: \(script\) OK$',p.stdout,re.M))
        errors=len(re.findall(r'^>> .+: \(script\) (?:ERROR|DIFFERENT)$',p.stdout,re.M))
        okay=p.returncode==0 and not p.stderr and observed==29 and not errors
        results['optimized-sanitized-compiler-selftests']=dict(passed=observed,
            failed=errors if errors else int(not okay),skipped=0)
    counts={key:sum(row.get(key,0) for row in results.values()) for key in ('passed','failed','skipped','incomplete')}
    payload=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out),
                 compiler_sha256=hashlib.sha256((private/'bin/aldor').read_bytes()).hexdigest(),
                 scope='complete optimized/UBSan compiler, real compiler self-tests, Arr suite and unified-selector controls; counts overlap those suites')
    text=json.dumps(payload,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Optimized compiler metadata: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
