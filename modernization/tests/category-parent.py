#!/usr/bin/env python3
# category-parent.py: Category-valued parent dependencies preserve
# operations, self and identity.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Category-valued parent dependencies preserve operations, self and identity."""
import argparse,hashlib,json,os,re,shutil,subprocess,tempfile
from pathlib import Path

PROVIDER='''#include "axllib"
import from SingleInteger;
define Readable:Category == with {read:%->SingleInteger;}
define OtherReadable:Category == with {read:%->SingleInteger;}
define DefaultReadable:Category == with {
 read:%->SingleInteger;
 default {read(x:%):SingleInteger==42;}
}
define WithMarker(C:Category):Category == C with {marker:SingleInteger;}
define Layered(D:Category):Category == WithMarker(D) with {outer:SingleInteger;}
define Joined(A:Category,B:Category):Category == Join(A,B);
define WithBody(C:Category):Category == with {C;marker:SingleInteger;}
'''
READER='''#include "axllib"
#library Transformers "transformers.ao"
import from Transformers,SingleInteger;
readGeneric(T:Readable,x:T):SingleInteger == read(x)$T;
'''


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path);ap.add_argument('source',type=Path);ap.add_argument('--output',type=Path)
    a=ap.parse_args();root,source=a.root.resolve(),a.source.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=(a.output or Path(tempfile.mkdtemp(prefix='category-parent-',dir=scratch))).resolve()
    out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH'])
    inputs=[Path(__file__).resolve(),source/'lib/aldorstd/src/base/pretend.as',
            source/'lib/aldorstd/test/referrals/category-parent/pretend-candidate.as']
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    compiler_hash=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()
    rows,commands=[],[]
    def check(name,ok,n=1):rows.append(dict(case=name,passed=n if ok else 0,failed=int(not ok),skipped=0));return ok
    def run(w,name,argv):
        argv=list(map(str,argv))
        try:r=subprocess.run(argv,cwd=w,env=env,text=True,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired:r=subprocess.CompletedProcess(argv,124,'','Timeout\n')
        except OSError as e:r=subprocess.CompletedProcess(argv,127,'',str(e))
        (w/(name+'.out')).write_text(r.stdout);(w/(name+'.err')).write_text(r.stderr)
        commands.append(dict(cwd=str(w),argv=argv,exit=r.returncode));return r
    def clean(r):return r.returncode==0 and not r.stderr and not any(x in r.stdout for x in ('(Error)','(Fatal Error)','Compiler bug','Program fault'))
    for q in (0,3):
        w=out/('Q'+str(q));w.mkdir(exist_ok=True);flags=[root/'bin/aldor','-laxllib','-laldorstd','-Q'+str(q)]
        (w/'transformers.as').write_text(PROVIDER);(w/'reader.as').write_text(READER)
        good=True
        for name in ('transformers','reader'):
            good=check(f'Q{q}/{name}',clean(run(w,name,[*flags,'-Fao','-Fo',name+'.as']))) and good
        if not good:continue
        pre='''#include "axllib"
#library Transformers "transformers.ao"
#library Reader "reader.ao"
import from Transformers,Reader,SingleInteger;
verify(ok:Boolean):()=={if not ok then error "Category parent value failure";}
'''
        (w/'mixed.as').write_text('#include "axllib"\ndefine WithMarker(n:SingleInteger):Category==with {marker:SingleInteger;}\n')
        check(f'Q{q}/mixed-provider',clean(run(w,'mixed-provider', [*flags,'-Fao','-Fo','mixed.as'])))
        forms={'overloaded':('WithMarker(Readable)','marker:SingleInteger==7;'),'base':('WithMarker(Readable)','marker:SingleInteger==7;'),
               'layered':('Layered(Readable)','marker:SingleInteger==7;outer:SingleInteger==11;'),
               'body':('WithBody(Readable)','marker:SingleInteger==7;'),
               'join':('Joined(Readable,WithMarker(Readable))','marker:SingleInteger==7;'),
               'anonymous':('WithMarker(with {read:%->SingleInteger;})','marker:SingleInteger==7;'),
               'compound':('WithMarker(Join(Readable,OtherReadable))','marker:SingleInteger==7;')}
        for name,(category,extra) in forms.items():
            prefix=pre+('#library Mixed \"mixed.ao\"\nimport from Mixed;\n' if name=='overloaded' else '')
            text=prefix+f'D:{category} with {{make:()->%;}} == add {{\n'+'''Rep==SingleInteger;import from Rep;
make():%==per 42;read(x:%):SingleInteger==rep x;
'''+extra+'''}
x:D:=make()$D;
verify(read(x)$D=42);verify(readGeneric(D,x)=42);
verify(D has WithMarker(Readable));
verify(not(D has WithMarker(OtherReadable)));
print << "Category parent PASS=4 FAIL=0 SKIP=0" << newline;
'''
            # WithBody has an independent named marker, rather than WithMarker.
            if name=='body':text=text.replace('D has WithMarker(Readable)','D has WithBody(Readable)').replace('D has WithMarker(OtherReadable)','D has WithBody(OtherReadable)')
            if name=='anonymous':
                text=text.replace('verify(readGeneric(D,x)=42);','verify(marker$D=7);').replace('verify(D has WithMarker(Readable));','').replace('verify(not(D has WithMarker(OtherReadable)));','')
                text=text.replace('PASS=4','PASS=2')
            if name=='compound':
                text=text.replace('verify(D has WithMarker(Readable));','verify(marker$D=7);').replace('verify(not(D has WithMarker(OtherReadable)));','')
                text=text.replace('PASS=4','PASS=3')
            (w/'client.as').write_text(text)
            compiled=run(w,name+'-compile',[*flags,'-Fao','-Fx=client','client.as','transformers.o','reader.o',*(['mixed.o'] if name=='overloaded' else [])])
            if not check(f'Q{q}/{name}/compile',clean(compiled)):continue
            interp=w/(name+'-interpreter');interp.mkdir(exist_ok=True)
            for n in ('transformers.ao','reader.ao','client.ao','mixed.ao'):shutil.copyfile(w/n,interp/n)
            count=2 if name=='anonymous' else 3 if name=='compound' else 4
            for mode,cwd,argv in [('native',w,[w/'client']),('interpreter',interp,[*flags,'-Ginterp','client.ao'])]:
                r=run(cwd,name+'-'+mode,argv);check(f'Q{q}/{name}/{mode}',clean(r) and r.stdout==f'Category parent PASS={count} FAIL=0 SKIP=0\n',count)
        # Dynamic has on compound/anonymous category arguments has an independent
        # inherited backend failure; see test/referrals/category-runtime/.
        # The cases above qualify inherited operations, not that runtime path.
        default=pre+'''D:WithMarker(DefaultReadable) with {make:()->%;} == add {
Rep==SingleInteger;import from Rep;make():%==per 0;marker:SingleInteger==7;
}
verify(read(make()$D)$D=42);
print << "Category default PASS=1 FAIL=0 SKIP=0" << newline;
'''
        (w/'default.as').write_text(default)
        if check(f'Q{q}/default/compile',clean(run(w,'default-compile',[*flags,'-Fao','-Fx=default','default.as','transformers.o']))):
            r=run(w,'default-native',[w/'default']);check(f'Q{q}/default/native',clean(r) and r.stdout=='Category default PASS=1 FAIL=0 SKIP=0\n')
        (w/'duplicate.as').write_text('#include "axllib"\ndefine WithMarker(C:Category):Category==C with {marker:SingleInteger;}\n')
        if check(f'Q{q}/duplicate-provider',clean(run(w,'duplicate-provider', [*flags,'-Fao','duplicate.as']))):
            (w/'ambiguous.as').write_text(pre+'#library Duplicate "duplicate.ao"\nimport from Duplicate;\nD:WithMarker(Readable)==add{marker:SingleInteger==7;read(x:%):SingleInteger==42;}\n')
            r=run(w,'ambiguous', [*flags,'-Fao','ambiguous.as'])
            check(f'Q{q}/ambiguous-diagnostic',r.returncode>0 and '(Error)' in r.stdout and '2 meanings' in r.stdout and not any(x in r.stdout+r.stderr for x in ('Compiler bug','Program fault','(Fatal Error)')))
        # An unconditional negative control ensures Q3 checks are executable.
        (w/'guard.as').write_text(pre+'verify(false);\nprint << "incorrect success" << newline;\n')
        if check(f'Q{q}/guard/compile',clean(run(w,'guard-compile',[*flags,'-Fao','-Fx=guard','guard.as','transformers.o','reader.o']))):
            interp=w/'guard-interpreter';interp.mkdir(exist_ok=True)
            for n in ('transformers.ao','reader.ao','guard.ao'):shutil.copyfile(w/n,interp/n)
            for mode,cwd,argv in [('native',w,[w/'guard']),('interpreter',interp,[*flags,'-Ginterp','guard.ao'])]:
                r=run(cwd,'guard-'+mode,argv)
                check(f'Q{q}/guard/{mode}',r.stdout.startswith('Category parent value failure\n') and 'incorrect success' not in r.stdout)
        negative={
          'missing-parent':'D:WithMarker(Readable) with {make:()->%;}==add{Rep==SingleInteger;import from Rep;make():%==per 0;marker:SingleInteger==7;}',
          'wrong-parent-result':'D:WithMarker(Readable) with {make:()->%;}==add{Rep==SingleInteger;import from Rep;make():%==per 0;marker:SingleInteger==7;read(x:%):String=="wrong";}',
          'unknown-parent-operation':'f(C:Category,T:WithMarker(C),x:T):SingleInteger==read(x)$T;',
        }
        for name,body in negative.items():
            (w/(name+'.as')).write_text(pre+body+'\n');r=run(w,name,[*flags,'-Fao',name+'.as']);check(f'Q{q}/reject-{name}',r.returncode!=0 and '(Error)' in r.stdout and not any(x in r.stdout+r.stderr for x in ('Compiler bug','Program fault','(Fatal Error)')))
        (w/'local.as').write_text(PROVIDER+'''D:WithMarker(Readable) with {make:()->%;}==add {Rep==SingleInteger;import from Rep;make():%==per 42;read(x:%):SingleInteger==rep x;marker:SingleInteger==7;}
x:D:=make()$D;n:SingleInteger:=read(x)$D;
''')
        check(f'Q{q}/same-file',clean(run(w,'local',[*flags,'-Fao','local.as'])))
        shutil.copyfile(source/'lib/aldorstd/src/base/pretend.as',w/'probe-pretend.as')
        text=(source/'lib/aldorstd/test/referrals/category-parent/pretend-candidate.as').read_text()+'''
Exact:TotallyOrderedType with {exact:SingleInteger->%;}==add{
Rep==SingleInteger;import from Rep;exact(n:SingleInteger):%==per n;
(x:%)=(y:%):Bool==rep x=rep y;(x:%)<=(y:%):Bool==rep x<=rep y;
}
check(Exact has TotallyOrderedType);
check(not(Exact has Pretend(TotallyOrderedType)));
check(CyclicValue has Pretend(TotallyOrderedType));
print << "Pretend contract PASS=7 FAIL=0 SKIP=0" << newline;
'''
        text=text.replace('\"pretend.ao\"','\"probe-pretend.ao\"').replace('Pretend(', '(Pretend$Candidate)(')
        (w/'pretend-client.as').write_text(text)
        # AldorStd can reference an initializer supplied by AxlLib.
        tail_libs = ['-laxllib'] if os.sys.platform.startswith(('linux', 'cygwin')) else []
        if check(f'Q{q}/pretend/provider',clean(run(w,'pretend-provider',[*flags,'-Fao','-Fo','probe-pretend.as']))) and check(f'Q{q}/pretend/compile',clean(run(w,'pretend-compile',[*flags,'-Fao','-Fx=pretend-client',*tail_libs,'pretend-client.as','probe-pretend.o']))):
            interp=w/'pretend-interpreter';interp.mkdir(exist_ok=True)
            for n in ('probe-pretend.ao','pretend-client.ao'):shutil.copyfile(w/n,interp/n)
            for mode,cwd,argv in [('native',w,[w/'pretend-client']),('interpreter',interp,[*flags,'-Ginterp','pretend-client.ao'])]:
                r=run(cwd,'pretend-'+mode,argv);check(f'Q{q}/pretend/{mode}',clean(r) and r.stdout=='Pretend contract PASS=7 FAIL=0 SKIP=0\n',7)
    check('stable-inputs',all(hashlib.sha256(p.read_bytes()).hexdigest()==hashes[str(p)] for p in inputs)
          and hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()==compiler_hash)
    totals={k:sum(r[k] for r in rows) for k in ('passed','failed','skipped')}
    payload=dict(results={r['case']:{k:r[k] for k in ('passed','failed','skipped')} for r in rows},totals=totals,commands=commands,
                 compilerSha256=compiler_hash,sourceHashes=hashes,providerSource=PROVIDER)
    encoded=json.dumps(payload,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Category parent:',totals,';',out);return int(totals['failed']!=0)


if __name__=='__main__':raise SystemExit(main())
