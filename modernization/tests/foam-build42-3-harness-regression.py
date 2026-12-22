#!/usr/bin/env python3
# foam-build42-3-harness-regression.py: Build42.3: pretty-printer tokens,
# native roles and noninteractive width probes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build42.3: pretty-printer tokens, native roles and noninteractive width probes."""
import argparse,json,os,signal,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from native_box_support import contains_builtin
from native_test_toolchain import cxx_command,source_calling_flag

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build42-3-harness-',dir=scratch))
    results={}
    def check(name,ok):results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0)
    for label,text,ok in [('space','(BCall BoxInt32 (SInt 1))',True),('newline','(BCall\n BoxInt32\n (SInt 1))',True),('tab','(BCall\tBoxInt32 (SInt 1))',True),('prefix','(BCall BoxInt32Checked (SInt 1))',False),('other','(BCall UnboxInt32 (Par 0))',False)]:
        check('token/'+label,contains_builtin(text,'BoxInt32')==ok)
    for profile,want in [('default','-Qno-musttail'),('legacy','-Qno-musttail'),('n3v2','-Qmusttail')]:
        with patch.dict(os.environ,{'ALDOR_CALLING_CONVENTION':profile}):check('calling/'+profile,source_calling_flag()==want)
    with patch.dict(os.environ,{},clear=True):check('calling/unset',source_calling_flag()=='-Qno-musttail')
    with patch.dict(os.environ,{'ALDOR_CALLING_CONVENTION':'misspelled'}):
        try:source_calling_flag();ok=False
        except ValueError:ok=True
        check('calling/invalid-rejected',ok)
    with patch.dict(os.environ,{'HOST_CXX':'"/path with spaces/g++" -g','ALDOR_MACOS_CXX_COMPAT_FLAG':'-D_Static_assert=static_assert','ALDOR_MACOS_SDK_ARG':'-isysroot "/SDK with spaces"'},clear=True):
        check('cxx/role-and-flags',cxx_command()==['/path with spaces/g++','-g','-D_Static_assert=static_assert','-isysroot','/SDK with spaces'])
    # Deliberately retain an open, empty inherited input pipe. Width-only child
    # probes must explicitly send EOF instead of waiting for a terminal or pipe.
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',ALDORROOT=str(root),ALDOR_PRIMITIVE_RESULT_FILE=str(out/'wide.json'))
    argv=[sys.executable,str(src/'modernization/tests/primitive-wide-oracle.py'),str(root),str(src)]
    with (out/'wide.out').open('w') as so,(out/'wide.err').open('w') as se:
        p=subprocess.Popen(argv,env=env,stdin=subprocess.PIPE,stdout=so,stderr=se,start_new_session=True)
        try:p.wait(timeout=30);ok=p.returncode==0
        except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait();ok=False
        finally:p.stdin.close()
    check('wide/open-inherited-input',ok)
    if (out/'wide.json').exists():
        data=json.loads((out/'wide.json').read_text());check('wide/all-12640-cases-preserved',data.get('failed_assertions')==0 and set(data.get('results',{}))=={'portable','runtime'} and all(row['cases']==12640 and row['exact_pass']==12640 and row['identity_range_pass']==12640 for row in data['results'].values()))
    else:check('wide/all-12640-cases-preserved',False)
    counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped')}
    data=dict(results=results,counts=counts,artifact_dir=str(out),commands=[dict(argv=argv,exit=p.returncode)])
    encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Build42.3 harness',counts,'artifacts',out);return int(bool(counts['failed']))
if __name__=='__main__':raise SystemExit(main())
