#!/usr/bin/env python3
# native-allocator-audit.py: Exercise the canonical mixed-storage workload
# with effective assertions.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise the canonical mixed-storage workload with effective assertions."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

from native_test_toolchain import cxx_command


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    tests=src/'modernization/tests';implementation=src/'aldor/src'
    parent=Path(os.environ.get('ALDOR_TEST_OUTPUT_ROOT',root/'testout'));parent.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix='native-allocator-audit-',dir=os.environ.get('ALDOR_GATE_SCRATCH', parent)))
    profile=dict(line.split('=',1)for line in(root/'.aldor-build-profile').read_text().splitlines()if '=' in line)
    if profile.get('boxing') not in ('1','2'):raise RuntimeError('verified Box profile required')
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    inputs={str(p):sha(p)for p in [implementation/'store.cpp',implementation/'sto_btree.c0',implementation/'store1_t.c',implementation/'cport.h',root/'lib/libfoam.a',root/'.aldor-build-profile',Path(__file__)]}
    commands=[];results={};products={};env=dict(os.environ,ALDORROOT=str(root));cxx=cxx_command()
    def run(label,argv,cwd):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=cwd,env=env,text=True,capture_output=True,timeout=120)
        (out/(label+'.out')).write_text(p.stdout);(out/(label+'.err')).write_text(p.stderr)
        commands.append(dict(label=label,argv=argv,cwd=str(cwd),exit=p.returncode))
        return p
    def check(label,ok,reason=''):
        results[label]=dict(passed=int(ok),failed=int(not ok),skipped=0,reason=reason)
        return ok
    # The original source file supplies the workload; no copied allocator test body.
    (out/'driver.cpp').write_text('#include <csignal>\n#include <cstdlib>\n#define TEST_STORE1 1\n#include '+json.dumps(str(implementation/'store1_t.c'))+'\nextern unsigned long arithAuditMultiGroups;\nstatic void assertionExit(int){std::_Exit(97);}\nint main(){std::signal(SIGABRT,assertionExit);_dont_assert=0;stoRepeatedMixed();std::printf("AUDIT MULTI %lu\\n",arithAuditMultiGroups);return 0;}\n')
    flags=['-std=c++20','-O','-UNDEBUG','-UQASSERT','-DFOAM_RTS','-DSTO_USER_CAN_TRACE=1','-DFOAM_BOX_REP='+profile['boxing'],'-I'+str(implementation)]
    for variant in ['positive','negative','corrupt']:
        work=out/variant;work.mkdir();shutil.copyfile(implementation/'store.cpp',work/'store.cpp')
        text=(implementation/'sto_btree.c0').read_text()
        anchor='ULong          stoBytesOwn;'
        if text.count(anchor)!=1:raise RuntimeError('allocator declaration identity changed')
        text=text.replace(anchor,'unsigned long arithAuditMultiGroups;\n'+anchor,1)
        entry='stoAuditDLL(Length nbytes, MxMemDLL *dll)\n{'
        if text.count(entry)!=1:raise RuntimeError('equal-size audit entry identity changed')
        probe='\n        if (dll && dll->pieces && dll->pieces->body.free.linkA) {\n                ++arithAuditMultiGroups;\n'
        if variant=='corrupt':
            probe+='                volatile MxMem *next = dll->pieces->body.free.linkA;\n                next->body.free.linkB = 0;\n'
        probe+='        }\n'
        text=text.replace(entry,entry+probe,1)
        if variant=='negative':
            marker='stoAuditAll(void)\n{'
            if text.count(marker)!=1:raise RuntimeError('audit entry identity changed')
            text=text.replace(marker,marker+'\n        assert(false && "allocator audit negative control");',1)
        (work/'sto_btree.c0').write_text(text)
        p=run(variant+'-store',cxx+flags+['-c',work/'store.cpp','-o',work/'store.o'],work)
        if not check(variant+'-store',p.returncode==0):continue
        p=run(variant+'-assertion-symbol',['nm','-u',work/'store.o'],work)
        if not check(variant+'-assertion-symbol',p.returncode==0 and '_do_assert' in p.stdout,'assert calls must survive compilation; NDEBUG is deliberately absent only in this diagnostic'):continue
        p=run(variant+'-link',cxx+flags+[out/'driver.cpp',work/'store.o',root/'lib/libfoam.a','-lm','-o',work/'program'],work)
        if not check(variant+'-link',p.returncode==0):continue
        products[variant]={name:sha(work/name)for name in ['store.cpp','sto_btree.c0','store.o','program']}
        p=run(variant+'-execute',[work/'program'],work)
        if variant=='positive':
            check('live-mixed-audit',p.returncode==0 and p.stdout.startswith('Repeated mixed storage: OK\n') and not p.stderr)
            groups=re.fullmatch(r'Repeated mixed storage: OK\nAUDIT MULTI ([0-9]+)\n',p.stdout)
            check('nonempty-equal-group-audit',p.returncode==0 and bool(groups) and int(groups[1])>0,'actual active audits traverse a nonempty multi-node equal-size group')
        elif variant=='negative':check('assertion-negative-control',p.returncode==97 and 'allocator audit negative control' in p.stdout+p.stderr,'the actual assertion must reject; the private signal handler avoids a crash-report side effect')
        else:check('reciprocal-link-corruption-control',p.returncode==97 and 'A->body.free.linkB == P' in p.stdout+p.stderr,'private volatile corruption is rejected by the existing forward reciprocal-link assertion, not a synthetic assert(false)')
    check('inputs-unchanged',all(sha(p)==h for p,h in inputs.items()))
    totals={k:sum(r[k]for r in results.values())for k in ['passed','failed','skipped']}
    data=dict(results=results,totals=totals,commands=commands,products=products,artifact_dir=str(out),sourceHashes=inputs,profile=profile,flags=flags,scope='Canonical live mixed/equal allocation workload in an explicit audit-enabled diagnostic store object, with observed multi-node equal-size traversal, executed assertion-negative and reciprocal-link-corruption controls. Production optimizer/assertion/GC/root flags and mathematical products are unchanged. Not timing or a global fragmentation bound.')
    encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Native allocator audit: '+str(totals)+' artifacts='+str(out))
    return int(bool(totals['failed']))

if __name__=='__main__':raise SystemExit(main())
