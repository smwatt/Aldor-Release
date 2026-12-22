#!/usr/bin/env python3
# foam-scalar-emission-unit.py: Direct scalar emission, complete registry
# and optimizer-policy acceptance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Direct scalar emission, complete registry and optimizer-policy acceptance."""
import argparse,json,os,re,shlex,subprocess,tempfile
from pathlib import Path
from optimizer_observers import enabled_passes


def fixture():
    return '''(Unit (DFmt
 (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SFlo "answer" -1 4 0 Foam))
 (DDecl Consts (Decl Prog "smoke" -1 4))
 (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
 (DDef (Def (Const 0) (Prog 0 0 NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
 (Seq (Set (Glo 1) (BCall SFloPlus (SFlo 1.25) (BCall SFloPlus (SFlo 2.0) (SFlo -0.0)))) (Return (Values)))))
 (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SFlo 0.0))))\n'''

def broader_fixture():
    operations=[
      '(BCall SIntPlus (SInt 19) (SInt 23))',
      '(BCall SIntPlus (SInt -19) (SInt 23))',
      '(BCall SIntMinus (SInt 23) (SInt 19))',
      '(BCall SIntMinus (SInt 19) (SInt 23))',
      '(BCall SIntTimes (SInt 7) (SInt 6))',
      '(BCall SIntTimes (SInt -7) (SInt 6))',
      '(BCall SIntQuo (SInt 7) (SInt 3))',
      '(BCall SIntQuo (SInt -7) (SInt 3))',
      '(BCall SIntRem (SInt 7) (SInt 3))',
      '(BCall SIntRem (SInt -7) (SInt 3))',
      '(BCall SIntMod (SInt 7) (SInt 3))',
      '(BCall SIntMod (SInt -7) (SInt -3))',
      '(BCall SIntNot (SInt 0))',
      '(BCall SIntAnd (SInt -1) (SInt 42))',
      '(BCall SIntOr (SInt -1) (SInt 0))',
      '(BCall SIntXOr (SInt -1) (SInt 42))',
      '(BCall SIntEQ (SInt -1) (SInt 0))',
      '(BCall SIntNE (SInt -1) (SInt 0))',
      '(BCall SIntLT (SInt 0) (SInt 32767))',
      '(BCall SIntLE (SInt 0) (SInt 32767))',
      '(BCall BoolNot (Bool 1))',
      '(BCall BoolAnd (Bool 1) (Bool 0))',
      '(BCall BoolOr (Bool 1) (Bool 0))',
      '(BCall BoolEQ (Bool 1) (Bool 0))',
      '(BCall BoolNE (Bool 1) (Bool 0))',
    ]
    # Keep every result observable. A discarded pure arithmetic expression is
    # legitimately removed by B42.2; it cannot witness operation retention.
    types=['Bool' if op.startswith('(BCall Bool') or op.startswith(tuple('(BCall SInt'+r+' ' for r in ('EQ','NE','LT','LE'))) else 'SInt' for op in operations]
    globals=' '.join(f'(GDecl {t} "keep{i}" -1 4 0 Foam)' for i,t in enumerate(types))
    definitions=' '.join(f'(Def (Glo {i+2}) ({t} 0))' for i,t in enumerate(types))
    stores=' '.join(f'(Set (Glo {i+2}) {op})' for i,op in enumerate(operations))
    return fixture().replace('(GDecl SFlo "answer" -1 4 0 Foam)', '(GDecl SFlo "answer" -1 4 0 Foam) '+globals,1).replace('(Def (Glo 1) (SFlo 0.0))','(Def (Glo 1) (SFlo 0.0)) '+definitions,1).replace('(Return (Values))',stores+' (Return (Values))',1)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    ap.add_argument('--source-foam',action='append',type=Path,help='actual source-generated unoptimized FOAM for direct pass evidence')
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='scalar-emission-unit-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root));results={};commands=[]
    def check(name,ok,count=1):results[name]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0)
    def run(label,args,work=out):
        argv=list(map(str,args))
        try:
            p=subprocess.run(argv,cwd=work,env=env,input='',capture_output=True,text=True,timeout=120);rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as e:rc,so,se=125,'',repr(e)
        (work/(label+'.out')).write_text(so);(work/(label+'.err')).write_text(se)
        commands.append(dict(argv=argv,cwd=str(work),returncode=rc));return rc,so,se
    driver=out/'emission'
    rc,_,_=run('build',shlex.split(os.environ.get('HOST_CXX','c++'))+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/foam-scalar-emission.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver])
    check('driver-build',rc==0)
    if rc==0:
        rc,so,se=run('self-test',[driver,'self-test'])
        checks=[line.split() for line in so.splitlines() if line.startswith('CHECK ')]
        for n,line in enumerate(checks):check(f'metadata-option/{n}/{line[2]}',line[1]=='PASS')
        check('self-test-complete',rc==0 and any(line.startswith('SUMMARY ') for line in so.splitlines()))
        inputs=[('nested-generated-decision',fixture(),True),('bounded-integer-boolean',broader_fixture(),True)]+[(p.stem+'-'+str(i),p.resolve().read_text(),False) for i,p in enumerate(a.source_foam or [])]
        for name,text,exact_counts in inputs:
            for q in range(4):
                work=out/(name+f'-Q{q}');work.mkdir();(work/'input.fm').write_text(text)
                rc,so,se=run('pipeline',[driver,'pipeline','input.fm','output.fm',q],work)
                check(work.name+'/audit',rc==0 and 'AUDIT 1' in so and 'CANONICAL 1' in so)
                observed={line.split()[1] for line in so.splitlines() if line.startswith('PASS ')}
                check(work.name+'/exact-enabled-pass-set',observed==enabled_passes(q),len(enabled_passes(q)))
                entries=[line.split() for line in so.splitlines() if line.startswith('PASS ')]
                check(work.name+'/mixed-unit-at-every-entry',bool(entries) and all(int(r[2])>0 for r in entries))
                selectors=[line.split() for line in so.splitlines() if line.startswith('SELECTOR ')]
                # Inlining can duplicate code bodies or remove an unused function in
                # genuine source output. Exact node counts apply only to the
                # synthetic no-call witness, not dynamic execution counts.
                retained=all(r[2]==r[3] for r in selectors) if exact_counts else any(int(r[3])>0 for r in selectors)
                check(work.name+'/emitted-scalar-retention',bool(selectors) and retained)
    report=dict(results=results,commands=commands,artifact_dir=str(out));encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(v[f] for v in results.values()) for k,f in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]}
    print('Scalar emission unit: '+' '.join(f'{k}={v}' for k,v in totals.items()));print('Artifacts: '+str(out));return int(bool(totals['FAIL']))
if __name__=='__main__':raise SystemExit(main())
