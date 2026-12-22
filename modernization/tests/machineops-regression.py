#!/usr/bin/env python3
# machineops-regression.py: Shared machine header, accelerated/portable
# C99/C++20 and installed closure.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Shared machine header, accelerated/portable C99/C++20 and installed closure."""
import argparse,json,os,re,subprocess,tempfile
from pathlib import Path
from native_test_toolchain import cc_command,cxx_command

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('source',type=Path);p.add_argument('--qualification',action='store_true');a=p.parse_args();root=a.root.resolve();src=a.source.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='machineops-',dir=scratch))
    results={};commands=[]
    def check(name,ok,n=1):results[name]=dict(passed=n if ok else 0,failed=int(not ok),skipped=0,incomplete=0)
    def run(label,args):
        args=list(map(str,args));v=subprocess.run(args,capture_output=True,timeout=180);(out/(label+'.out')).write_bytes(v.stdout);(out/(label+'.err')).write_bytes(v.stderr);commands.append(dict(argv=args,cwd=str(Path.cwd()),exit=v.returncode));return v
    for opt in range(4) if a.qualification else (2,):
        for lang in ('c99','c++20') if a.qualification else ('c99',):
            for fallback in (False,True):
                name=f'O{opt}-{lang}-'+('portable'if fallback else'native');cc=cc_command() if lang=='c99' else cxx_command();binary=out/name;flags=['-DALDOR_MACHINEOPS_TEST_PORTABLE']if fallback else[]
                if a.qualification:flags+=['-DP2_EXHAUSTIVE16']
                cmd=cc+['-std='+lang,'-x','c++'if lang=='c++20'else'c','-O'+str(opt),'-Wall','-Wextra','-Werror','-pedantic-errors',*flags,'-I'+str(root/'include'),src/'modernization/tests/machineops-check.c','-o',binary]
                v=run(name+'-build',cmd);check(name+'/build',v.returncode==0)
                if v.returncode==0:
                    v=run(name,[binary]);m=re.search(rb'PASS (\d+)',v.stdout);check(name+'/execute',v.returncode==0 and m is not None,int(m[1])if m else 1)
    # Actual dword.cpp, including the retained narrow/test-radix adaptation.
    for opt in range(4) if a.qualification else (2,):
        for fallback in (False,True):
            for reduced in (False,True):
                name=f'dword-O{opt}-'+('portable'if fallback else'native')+('-radix6'if reduced else'-word')
                flags=['-DALDOR_MACHINEOPS_TEST_PORTABLE']if fallback else[]
                if reduced:flags+=['-DBIGINT_TEST_BASE','-DP2_REDUCED_RADIX']
                binary=out/name;v=run(name+'-build',cxx_command()+['-std=c++20','-x','c++','-O'+str(opt),'-Wall','-Wextra','-Werror','-pedantic-errors',*flags,'-I'+str(root/'include'),'-I'+str(src/'aldor/src'),src/'aldor/src/dword.cpp',src/'modernization/tests/machineops-dword.c','-o',binary]);check(name+'/build',v.returncode==0)
                if v.returncode==0:
                    v=run(name,[binary]);m=re.search(rb'PASS (\d+)',v.stdout);check(name+'/execute',v.returncode==0 and m is not None,int(m[1])if m else 1)
    name='installed-lengths';binary=out/name
    v=run(name+'-build',cxx_command()+['-std=c++20','-O2','-I'+str(root/'include'),'-I'+str(src/'aldor/src'),src/'modernization/tests/machineops-length.cpp',root/'lib/libascomp.a','-lm','-lz','-o',binary]);check(name+'/build',v.returncode==0)
    if v.returncode==0:
        v=run(name,[binary]);m=re.search(rb'PASS (\d+)',v.stdout);check(name+'/execute',v.returncode==0 and m is not None,int(m[1])if m else 1)
    probe=out/'independent.c';probe.write_text('#include "machineops.h"\nunsigned f(uint64_t x){return machine_clz64(x)+machine_ctz64(x)+machine_popcount64(x);}\n')
    v=run('independent-header',cc_command()+['-std=c99','-Wall','-Wextra','-Werror','-pedantic-errors','-I'+str(root/'include'),'-c',probe,'-o',out/'independent.o']);check('installed/independent-header',v.returncode==0)
    report=dict(results=results,commands=commands,artifact_dir=str(out));encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(x[k]for x in results.values())for k in ('passed','failed','skipped','incomplete')};print('Machine operations:',totals,'artifacts='+str(out),flush=True);return int(totals['failed']!=0)
if __name__=='__main__':raise SystemExit(main())
