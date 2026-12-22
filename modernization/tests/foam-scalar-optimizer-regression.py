#!/usr/bin/env python3
# foam-scalar-optimizer-regression.py: Invoke optimizer passes directly on
# mixed scalar/legacy FOAM and retain evidence.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Invoke optimizer passes directly on mixed scalar/legacy FOAM and retain evidence."""
import argparse,importlib.util,json,os,shlex,subprocess,tempfile
from pathlib import Path
from scalar_annotations import REGISTRY_SIZE
from optimizer_observers import enabled_passes

PASSES=('deadv','inline','cfold','cprop','peep','retype','cse','deada','hfold','rrfmt','emerg','env','jflow','patch','summary','selftail','killp')

def zero(carrier):
    if carrier.startswith('Bits'):
        return '('+carrier+' '+' '.join('0' for _ in range(max(1,int(carrier[4:])//8)))+')'
    return '('+carrier+' '+('0.0' if carrier in ('SFlo','DFlo') else '0')+')'

def unit(body,locals='',formats='',observed=()):
    globals=' '.join(f'(GDecl {t} "keep{i}" -1 4 0 Foam)' for i,t in enumerate(observed))
    definitions=' '.join(f'(Def (Glo {i+2}) {zero(t)})' for i,t in enumerate(observed))
    return f'''(Unit (DFmt
 (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "effect" -1 4 0 Foam) {globals})
 (DDecl Consts (Decl Prog "smoke" -1 4))
 (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {formats})
 (DDef (Def (Const 0) (Prog 0 0 NOp 0 8192 0 0 0
 (DDecl Params) (DDecl Locals {locals}) (DFluid) (DEnv 4)
 (Seq {body} (Return (Values)))))
 (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SInt 0)) {definitions}))\n'''

B32=lambda n:'(Bits32 '+' '.join(str((n>>(8*i))&255) for i in range(4))+')'
B128=lambda n:'(Bits128 '+' '.join(str((n>>(8*i))&255) for i in range(16))+')'

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);ap.add_argument('--pass',dest='passes',action='append',choices=PASSES+('pipeline',));a=ap.parse_args()
    root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='scalar-optimizer-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root));results={};commands=[]
    def check(key,ok,count=1):results[key]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0)
    def run(label,argv,work=out):
        try:
            p=subprocess.run(list(map(str,argv)),cwd=work,env=env,input='',capture_output=True,text=True,timeout=120);rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as e:rc,so,se=125,'',repr(e)
        (work/(label+'.out')).write_text(so);(work/(label+'.err')).write_text(se);commands.append(dict(argv=list(map(str,argv)),cwd=str(work),returncode=rc));return rc,so,se
    driver=out/'optimizer'
    rc,_,_=run('build',shlex.split(os.environ.get('HOST_CXX','c++'))+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/foam-scalar-optimizer.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver]);check('driver-build',rc==0)
    metadata=[];eligible=set()
    if rc==0:
        mrc,so,_=run('metadata',[driver,'metadata'])
        metadata=[line.split() for line in so.splitlines() if line.startswith('META ')]
        eligible={int(r[1]) for line in so.splitlines() if (r:=line.split()) and r[0]=='SUPPORT' and r[2]=='1'}
        check('complete-executable-scalar-profile',len(eligible)==REGISTRY_SIZE)
        check('complete-registry-effect-result-views',mrc==0 and len(metadata)==REGISTRY_SIZE and all(r[2]=='1' for r in metadata),REGISTRY_SIZE)
    fixtures={
      'dead-division':unit(f'(Set (Loc 0) (ScalarOp Int32_Quo {B32(7)} {B32(0)}))','(Decl Bits32 "unused" -1 4)'),
      'dead-unsupported':unit('(Set (Loc 0) (ScalarOp Int8_Add (Bits8 1) (Bits8 2)))','(Decl Bits8 "unused" -1 4)'),
      'nested-effects':unit(f'(Set (Glo 1) (Cast SInt (ScalarOp Int32_Add (Cast Bits32 (Set (Glo 1) (SInt 3))) (ScalarOp Int32_Sub {B32(9)} {B32(2)}))))'),
      'identity-width-mode':unit(f'(Set (Glo 2) (ScalarOp Int32_Add {B32(1)} {B32(2)})) (Set (Glo 3) (ScalarOp Nat32_Add {B32(1)} {B32(2)})) (Set (Glo 4) (ScalarOp Int32_AddSat {B32(1)} {B32(2)})) (Set (Glo 5) (ScalarOp Bits128_Xor {B128(1)} {B128(2)}))',observed=('Bits32','Bits32','Bits32','Bits128')),
      'float-fused-zero':unit('(ScalarOp Flo64_MulAdd (DFlo 1.000000007450580596923828125) (DFlo 0.999999992549419403076171875) (DFlo -1.0)) (ScalarOp Flo64_Add (DFlo -0.0) (DFlo -0.0))'),
    }
    # Preserve observable operations inside legacy expressions accepted as
    # immediate/cse candidates by the old optimizers.
    scalar=f'(ScalarOp Int32_Add {B32(1)} {B32(2)})'
    raw=f'(BCall RawRepSize (Cast SInt {scalar}))'
    rrfmt=f'(RRFmt (Values (Cast SInt {scalar})))'
    fixtures['raw-rep-copy']=unit(f'(Set (Loc 0) {raw}) (Set (Glo 1) (Loc 0)) (Set (Glo 1) (Loc 0))','(Decl SInt "x" -1 4)')
    fixtures['raw-format-copy']=unit(f'(Set (Loc 0) {rrfmt}) (Set (Glo 1) (Cast SInt (Loc 0))) (Set (Glo 1) (Cast SInt (Loc 0)))','(Decl Word "x" -1 4)')
    fixtures['raw-format-cse']=unit(f'(Set (Loc 0) {rrfmt}) (Set (Loc 1) {rrfmt}) (Set (Glo 1) (Cast SInt (Loc 0))) (Set (Glo 1) (Cast SInt (Loc 1)))','(Decl Word "x" -1 4) (Decl Word "y" -1 4)')
    fixtures['transport-casts']=unit(f'(Set (Glo 1) (Cast SInt (Cast Word (ScalarOp Int128_Add {B128(1)} {B128(2)}))))')
    fmt='(DDecl Multis (Decl Bits128 "q" -1 4) (Decl Bits128 "r" -1 4))'
    div=f'(MFmt 5 (ScalarOp Nat128_Div {B128(42)} {B128(5)}))'
    for name,tail in [('tuple-dead',''),('tuple-partly-dead','(Set (Glo 1) (Cast SInt (Loc 0)))')]:
        fixtures[name]=unit(f'(Set (Values (Loc 0) (Loc 1)) {div}) {tail}','(Decl Bits128 "q" -1 4) (Decl Bits128 "r" -1 4)',fmt)
    for uses,ret in [('unused','(Bits32 0 0 0 0)'),('twice','(Cast Bits32 (BCall SIntPlus (Cast SInt (Par 0)) (Cast SInt (Par 0))))')]:
        actual=f'(ScalarOp Int32_Quo {B32(7)} {B32(2)})'
        fixtures['inline-'+uses]=f'''(Unit (DFmt
 (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl Bits32 "answer" -1 4 0 Foam))
 (DDecl Consts (Decl Prog "smoke" -1 4) (Decl Prog "caller" -1 4) (Decl Prog "f" -1 4))
 (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
 (DDef (Def (Const 0) (Prog 0 0 NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
 (Seq (Set (Glo 1) (OCall Bits32 (Const 1) (Env 0))) (Return (Values)))))
 (Def (Const 1) (Prog 0 0 Bits32 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
 (Seq (Return (OCall Bits32 (Const 2) (Env 0) {actual})))))
 (Def (Const 2) (Prog 0 0 Bits32 0 0 0 0 0 (DDecl Params (Decl Bits32 "x" -1 4)) (DDecl Locals) (DFluid) (DEnv 4)
 (Seq (Return {ret}))))
 (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (Bits32 0 0 0 0))))'''
    fixtures['legacy-fold']=unit(f'(Set (Glo 2) {scalar}) (Set (Glo 1) (BCall SIntPlus (SInt 20) (SInt 22)))',observed=('Bits32',))
    unreachable=unit('(If (Bool 1) 0) (ScalarOp Int8_Add (Bits8 1) (Bits8 2)) (Label 0)')
    fixtures['unreachable-unsupported']=unreachable.replace('(Prog 0 0 NOp','(Prog 0 1 NOp',1)
    spec=importlib.util.spec_from_file_location('selftail_fixtures',src/'modernization/tests/foam-self-tail-fixtures.py')
    selftail=importlib.util.module_from_spec(spec);spec.loader.exec_module(selftail)
    for kind in ('temp','fluid-bind'):
        text=selftail.fixture(kind)
        text=text.replace('(GDecl Clos "escape" -1 4 0 Foam)', '(GDecl Clos "escape" -1 4 0 Foam) (GDecl Bits32 "keep" -1 4 0 Foam)')
        text=text.replace('(Def (Glo 2) (Cast Clos (Nil)))', '(Def (Glo 2) (Cast Clos (Nil))) (Def (Glo 3) (Bits32 0 0 0 0))')
        fixtures['selftail-'+kind]=text.replace('(Seq ',f'(Seq (Set (Glo 3) {scalar}) ',1)
    fixtures['captured-branches']=(src/'modernization/tests/foam-scalar-captured-branches.fm').read_text()
    fixtures['legacy-wide-tuple']=(src/'modernization/tests/foam-scalar-wide.fm').read_text()
    if metadata:
        def literal(carrier):
            if carrier=='SFlo':return '(SFlo 0.0)'
            if carrier=='DFlo':return '(DFlo 0.0)'
            if carrier=='SInt':return '(SInt 0)'
            bits=int(carrier.removeprefix('Bits'))
            return '('+carrier+' '+' '.join('0' for _ in range(max(1,bits//8)))+')'
        def group(rows):
          bodies=[];decls=[];formats=[];observed=[]
          for row in rows:
            split=row.index('->');args=row[4:split];rets=row[split+1:]
            expr='(BCall '+row[3]+' '+' '.join(map(literal,args))+')'
            if len(rets)>1:
                slots=[]
                for carrier in rets:
                    slots.append('(Glo '+str(2+len(observed))+')')
                    observed.append(carrier)
                fmt='(DDecl Multis '+' '.join('(Decl '+r+' "r" -1 4)' for r in rets)+')'
                bodies.append('(Set (Values '+' '.join(slots)+') (MFmt '+str(5+len(formats))+' '+expr+'))')
                formats.append(fmt)
            else:
                bodies.append('(Set (Glo '+str(2+len(observed))+') '+expr+')')
                observed.extend(rets)
          return unit(' '.join(bodies),' '.join(decls),' '.join(formats),observed)
        fixtures['all-registry']=group(metadata)
        fixtures['executable-registry']=group([row for row in metadata if int(row[1]) in eligible])
    if rc==0:
      for name,text in fixtures.items():
       # FOAM's reader accepts one expression; reject accidental trailing forms.
       depth=0
       for c in text:
           depth+=(c=='(')-(c==')')
           if depth<0:raise AssertionError('unbalanced fixture '+name)
       if depth:raise AssertionError('unbalanced fixture '+name)
       for passname in a.passes or PASSES+('pipeline',):
        if name=='all-registry' and passname=='pipeline':continue
        if name=='executable-registry' and passname!='pipeline':continue
        for q in ((0,1,2,3) if passname=='pipeline' else (3,)):
         work=out/(name+'-'+passname+(f'-Q{q}' if passname=='pipeline' else ''));work.mkdir();(work/'input.fm').write_text(text)
         rc,so,se=run('execute',[driver,passname,'input.fm','output.fm',str(q)],work)
         if name in ('dead-unsupported','unreachable-unsupported'):
            check(name+'/'+passname+f'-Q{q}/invalid-selector-rejection',rc==1 and 'unknown or unsupported scalar opcode name' in so+se and 'Program fault' not in so+se and 'ENTER '+passname not in se and not any(line.startswith('PASS ') for line in so.splitlines()))
            continue
         passkey=passname+(f'-Q{q}' if passname=='pipeline' else '')
         check(name+'/'+passkey+'/audit-and-entry',rc==0 and 'AUDIT 1' in so and 'CANONICAL 1' in so and 'ENTER '+passname in se and 'LEAVE '+passname in se)
         rows=[line.split() for line in so.splitlines() if line.startswith('SELECTOR ')]
         # Chain recomputation may replace stale Hint/Chain selectors by their
         # mathematical base. Count the whole equivalence class, rather than
         # requiring stale annotation spellings to survive the Q3 pipeline.
         # Other passes still have the stricter selector-by-selector contract.
         if passname=='pipeline' and q>=3:
             counts={}
             for r in rows:
                 pair=counts.setdefault(int(r[4]),[0,0])
                 pair[0]+=int(r[2]);pair[1]+=int(r[3])
             retained=all(before==after or (base in (9984,9985,9986,9987,9991) and after==0)
                          for base,(before,after) in counts.items())
         else:
             retained=all(r[2]==r[3] or (int(r[1]) in (9984,9985,9986,9987,9991) and r[3]=='0') for r in rows)
         check(name+'/'+passkey+'/operation-retention',bool(rows) and retained,len(rows) or 1)
         if rc==0:
             changed=(work/'output.fm').read_text()
             if name=='transport-casts':
                 # Width/transport boundaries cannot collapse to a direct SInt
                 # cast around the Bits128-producing operation.
                 import re
                 check(name+'/'+passkey+'/cast-boundary',bool(re.search(r'\(Cast\s+SInt\s+\(Cast\s+Word\s+\(BCall\s+Int128_Add',changed)))
             if name=='legacy-wide-tuple':
                 check(name+'/'+passkey+'/legacy-wide-tuple-shape','MFmt' in changed and 'Multis' in changed and 'WordDivideDouble' in changed and 'Values' in changed)
             if name.startswith('tuple-'):
                 check(name+'/'+passkey+'/tuple-shape','MFmt' in changed and 'Multis' in changed and 'Nat128_Div' in changed and 'Values' in changed)
             if name.startswith('selftail-') and passname=='selftail':
                 check(name+'/'+passkey+'/selftail-eligibility',('selfTail' in changed)==(name=='selftail-temp'))
             if name.startswith('inline-') and passname=='inline':
                 calls=[line.split() for line in so.splitlines() if line.startswith('CALLS ')]
                 check(name+'/'+passkey+'/actual-substitution',bool(calls) and int(calls[0][1])>int(calls[0][2]))
         if passname=='pipeline' and rc==0:
            observed={line.split()[1] for line in so.splitlines() if line.startswith('PASS ')}
            expected=enabled_passes(q)
            check(name+'/'+passkey+'/enabled-pass-observers',observed==expected,len(expected))
            check(name+'/'+passkey+'/mixed-traversal',all(int(line.split()[2])>0 for line in so.splitlines() if line.startswith('PASS ')))
            if name.startswith('selftail-'):
                check(name+'/'+passkey+'/selftail-eligibility',('selfTail' in changed)==(q>0 and name=='selftail-temp'))
            if name=='legacy-fold':
                check(name+'/'+passkey+'/legacy-fold-witness',('SIntPlus' in changed) if q==0 else ('SIntPlus' not in changed and '(SInt 42)' in changed))
    # The old discarded-result witness is valid DCE input, not a retention
    # witness. Require its pure operation to disappear, independently of the
    # observable-result assertions above.
    for passname in ('deadv','emerg','pipeline'):
        work=out/('discarded-pure-'+passname);work.mkdir()
        (work/'input.fm').write_text(unit(scalar))
        rc,so,se=run('execute',[driver,passname,'input.fm','output.fm','3'],work)
        rows=[line.split() for line in so.splitlines() if line.startswith('SELECTOR ')]
        check('discarded-pure/'+passname+'/eliminated',rc==0 and 'AUDIT 1' in so and
              bool(rows) and all(int(row[2])>0 and row[3]=='0' for row in rows))
    phase=out/'saved-load-phase';phase.mkdir();(phase/'smoke.fm').write_text(fixtures['legacy-fold'])
    rc,so,se=run('phase',[root/'bin/aldor','-Q3','-WTar+load+optfoam','-Ffm=optimized.fm','smoke.fm'],phase)
    check('saved-input/load-phase-once',rc==0 and so.count('Result of load:')==1)
    check('saved-input/optimizer-phase-once',rc==0 and so.count('Result of optfoam:')==1)
    check('saved-input/legacy-folded',rc==0 and '(SInt 42)' in (phase/'optimized.fm').read_text() and 'SIntPlus' not in (phase/'optimized.fm').read_text())
    report=dict(results=results,commands=commands,artifact_dir=str(out));encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(r[v] for r in results.values()) for k,v in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]};print('Scalar optimizer: '+' '.join(f'{k}={v}' for k,v in totals.items()));print('Artifacts: '+str(out));return int(bool(totals['FAIL']))
if __name__=='__main__':raise SystemExit(main())
