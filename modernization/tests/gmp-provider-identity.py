#!/usr/bin/env python3
# gmp-provider-identity.py: The actual GMP preflight executes its selected
# provider and rejects mismatch.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""The actual GMP preflight executes its selected provider and rejects mismatch.

Negative headers include the real ABI declarations and deliberately change only
metadata. They never fabricate a GMP implementation or numerical result.
"""
import argparse,json,os,re,shlex,subprocess,tempfile
from pathlib import Path


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='gmp-provider-identity-',dir=scratch))
    results={};commands=[]
    env=dict(os.environ,ALDORROOT=str(root))
    def check(name,ok):results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0)
    def run(name,argv,e=env,stdin=None):
        p=subprocess.run(list(map(str,argv)),cwd=out,env=e,input=stdin,capture_output=True,timeout=120);(out/(name+'.out')).write_bytes(p.stdout);(out/(name+'.err')).write_bytes(p.stderr);commands.append(dict(argv=list(map(str,argv)),exit=p.returncode));return p
    p=run('configuration',['bash','-c','source "$1"; printf "%s\\0" "$ALDOR_GMP_INCLUDE_DIR" "$ALDOR_GMP_LIB_DIR" "$HOST_CC" "$GLOBAL_CFLAGS"','gmp-configuration',src/'build-fns.sh'])
    check('configuration',p.returncode==0 and not p.stderr)
    inc,lib,cc,flags=p.stdout.decode().split('\0')[:-1]
    header=Path(inc)/'gmp.h' if inc else None
    if header is None:
        p=run('real-header-discovery',[cc,*shlex.split(flags),'-E','-x','c','-'],stdin=b'#include <gmp.h>\n')
        paths=re.findall(r'^#\s+\d+\s+"([^"]*/gmp\.h)"',p.stdout.decode(),re.M)
        header=Path(paths[0]) if paths else None
        check('actual-header-discovery',p.returncode==0 and header is not None and header.is_file())
    if header is None or not header.is_file():raise SystemExit('Cannot discover selected real GMP header; see '+str(out))
    for label,change in [('actual',''),('mismatched-version','#undef __GNU_MP_VERSION\n#define __GNU_MP_VERSION 999\n'),('mismatched-limbs','#undef GMP_LIMB_BITS\n#define GMP_LIMB_BITS 63\n')]:
        e=dict(env,ALDOR_GMP_INCLUDE_DIR=inc,ALDOR_GMP_LIB_DIR=lib)
        if change:
            prefix=out/(label+' with spaces');prefix.mkdir();(prefix/'gmp.h').write_text('#include '+json.dumps(str(header.resolve()))+'\n'+change);e['ALDOR_GMP_INCLUDE_DIR']=str(prefix)
        prior=set((root/'diagnostics').glob('gmp-probe.*')) if (root/'diagnostics').exists() else set()
        p=run(label,['bash','-c','source "$1"; requireGmp','actual-gmp-preflight',src/'build-fns.sh'],e)
        products=set((root/'diagnostics').glob('gmp-probe.*'))-prior
        check(label+'/retained-probe',len(products)==1)
        if len(products)!=1:continue
        evidence=products.pop();status=(evidence/'status').read_text().strip()
        check(label+'/process',p.returncode==(0 if not change else 2) and not p.stdout and (not p.stderr if not change else b'Cannot compile, link and verify' in p.stderr))
        check(label+'/actual-runtime-result',status==('0' if not change else '3') and not (evidence/'compile.err').read_bytes() and not (evidence/'execute.err').read_bytes())
        commands[-1]['probe']=str(evidence)
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')};payload=dict(results=results,counts=counts,commands=commands,actual_header=str(header),artifact_dir=str(out));text=json.dumps(payload,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('GMP provider identity: '+str(counts)+'; artifacts: '+str(out));return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
