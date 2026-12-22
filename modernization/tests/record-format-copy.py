#!/usr/bin/env python3
# record-format-copy.py: Imported mutable record callbacks retain their
# relocated result format.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Imported mutable record callbacks retain their relocated result format."""
import argparse, hashlib, json, os, re, shlex, shutil, subprocess, tempfile
from pathlib import Path

CLIENT = '''#include "axllib"
#library Provider "provider.ao"
import from Provider,SingleInteger,String;
checks:SingleInteger:=0;
verify(ok:Boolean):()=={free checks;if not ok then error "Record format mismatch";checks:=checks+1;}
f:=factory SingleInteger;
(a,b):=f(17,42);verify(a=42);verify(b=17);
g:=factory String;
(c,d):=g("alpha","beta");verify(c="beta");verify(d="alpha");
print << "Record formats PASS=" << checks << " FAIL=0 SKIP=0" << newline;
'''


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path);ap.add_argument('source',type=Path)
    ap.add_argument('--output',type=Path)
    a=ap.parse_args();root,source=a.root.resolve(),a.source.resolve()
    fixture=source/'lib/aldorstd/test/referrals/record-callback-format/provider.as'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=(a.output or Path(tempfile.mkdtemp(prefix='record-format-copy-',dir=scratch))).resolve()
    out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH'])
    inputs=[Path(__file__).resolve(),fixture]
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    hashes={str(p):sha(p) for p in inputs};compiler=sha(root/'bin/aldor')
    rows,commands=[],[]
    def check(case,ok,n=1):rows.append(dict(case=case,passed=n if ok else 0,failed=int(not ok),skipped=0));return ok
    def run(w,name,argv):
        argv=list(map(str,argv))
        try:r=subprocess.run(argv,cwd=w,env=env,text=True,capture_output=True,timeout=90)
        except subprocess.TimeoutExpired:r=subprocess.CompletedProcess(argv,124,'','Timed out\n')
        except OSError as e:r=subprocess.CompletedProcess(argv,127,'',str(e)+'\n')
        (w/(name+'.out')).write_text(r.stdout);(w/(name+'.err')).write_text(r.stderr)
        commands.append(dict(cwd=str(w),argv=argv,exit=r.returncode));return r
    def clean(r):return r.returncode==0 and not r.stderr and not any(t in r.stdout for t in ('(Error)','(Fatal Error)','Program fault','Compiler bug'))
    base=fixture.read_text()
    variants={'record':base,
      'array-word':base.replace('factory(T:Type)','factory(T:BasicType)').replace('#include "axllib"','#include "axllib"\nimport from SingleInteger;').replace('W == Record(value:T);','W == Array T;').replace('copy(x:T):W == [x];','copy(x:T):W == new(2,x);').replace('w.value','w.1'),
      'trailing-word':base.replace('#include "axllib"','#include "axllib"\nimport from SingleInteger;').replace('W == Record(value:T);','W == TrailingArray((T), (T));').replace('copy(x:T):W == [x];','copy(x:T):W == trailing(1,(x),(x));').replace('w.value','w()')}
    for q in (0,3):
        for name,provider in variants.items():
            w=out/('Q'+str(q))/name;w.mkdir(parents=True,exist_ok=True)
            (w/'provider.as').write_text(provider);(w/'client.as').write_text(CLIENT)
            flags=[root/'bin/aldor','-laxllib','-Q'+str(q)]
            if not check(f'Q{q}/{name}/provider',clean(run(w,'provider', [*flags,'-Fao','-Fo','provider.as']))):continue
            native=check(f'Q{q}/{name}/C99',clean(run(w,'client', [*flags,'-Fao','-Fc','-Ffm','-Fx=client','client.as','provider.o'])))
            if native:
                r=run(w,'native',[w/'client']);check(f'Q{q}/{name}/native',clean(r) and r.stdout=='Record formats PASS=4 FAIL=0 SKIP=0\n',4)
            if (w/'client.ao').exists():
                iw=w/'interpreter';iw.mkdir(exist_ok=True)
                for n in ('provider.ao','client.ao'):shutil.copyfile(w/n,iw/n)
                r=run(iw,'interpreter',[*flags,'-Ginterp','client.ao']);check(f'Q{q}/{name}/interpreter',clean(r) and r.stdout=='Record formats PASS=4 FAIL=0 SKIP=0\n',4)
            if native and q==3:
                code=(w/'client.c').read_text()
                copies=re.findall(r'static\s+(PFmt\d+|FiWord)\s+CF\d+_copy\([^;]*?\)\s*\{(.*?)\n\}',code,re.S)
                if name=='record':
                    ok=bool(copies) and all((m:=re.search(r'fi0RecNew\(struct Fmt(\d+)',body)) is not None and ret=='PFmt'+m[1] for ret,body in copies)
                else:ok=bool(copies) and all(ret=='FiWord' for ret,body in copies)
                check(f'Q{q}/{name}/result-protocol',ok)
        # The raw record remains live across collection inside its copy callback.
        w=out/('Q'+str(q))/'record-GC';w.mkdir(parents=True,exist_ok=True)
        provider=base.replace('#include "axllib"','#include "axllib"\nimport {recordCollect:()->();} from Foreign C;').replace('copy(x:T):W == [x];','copy(x:T):W == {w:W:=[x];recordCollect();w;}')
        (w/'provider.as').write_text(provider);(w/'client.as').write_text(CLIENT.replace('g(\"alpha\",\"beta\")','g(concat(\"al\",\"pha\"),concat(\"be\",\"ta\"))'))
        (w/'control.c').write_text('#include "foam_c.h"\nvoid recordCollect(void){fiStoForceGC();}\n')
        box='2' if 'boxing=2' in (root/'.aldor-build-profile').read_text() else '1'
        cc=shlex.split(env.get('HOST_CC','cc'))
        flags=[root/'bin/aldor','-laxllib','-Q'+str(q)]
        good=check(f'Q{q}/GC/control',clean(run(w,'control',[*cc,'-std=c99','-DFOAM_BOX_REP='+box,'-I'+str(root/'include'),'-c','control.c','-o','control.o'])))
        good=check(f'Q{q}/GC/provider',clean(run(w,'provider', [*flags,'-Fao','-Fo','provider.as']))) and good
        if good and check(f'Q{q}/GC/C99',clean(run(w,'client', [*flags,'-Fao','-Fc','-Fx=client','client.as','provider.o','control.o']))):
            r=run(w,'native',[w/'client']);check(f'Q{q}/GC/native',clean(r) and r.stdout=='Record formats PASS=4 FAIL=0 SKIP=0\n',4)
    check('frozen-inputs',all(sha(p)==hashes[str(p)] for p in inputs) and sha(root/'bin/aldor')==compiler)
    totals={k:sum(r[k] for r in rows) for k in ('passed','failed','skipped')}
    payload=dict(totals=totals,results={r['case']:{k:r[k] for k in ('passed','failed','skipped')} for r in rows},commands=commands,sourceHashes=hashes,compilerSha256=compiler,
                 scope='Record result relocation; ordinary Array/TrailingArray Word protocol controls, not natural TR representation acceptance')
    encoded=json.dumps(payload,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Record format copy:',totals,';',out);return int(totals['failed']!=0)


if __name__=='__main__':raise SystemExit(main())
