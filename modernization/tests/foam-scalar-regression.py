#!/usr/bin/env python3
# foam-scalar-regression.py: Metadata-only scalar signatures, names,
# validation, archives and rejection.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Metadata-only scalar signatures, names, validation, archives and rejection."""
import argparse,csv,json,os,shlex,subprocess,tempfile
from pathlib import Path

def unit(expression):
    return f'''(Unit
 (DFmt
  (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init))
  (DDecl Consts (Decl Prog "smoke" -1 4))
  (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
 (DDef (Def (Const 0)
  (Prog 0 1 NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals)
   (DFluid) (DEnv 4) (Seq {expression} (Return (Values)))))
  (Def (Glo 0) (Clos (Env 0) (Const 0)))))\n'''

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args()
    root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='foam-scalar-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root));results={};commands=[]
    def check(name,b,count=1):results[name]=dict(passed=count if b else 0,failed=0 if b else 1,skipped=0)
    def run(label,argv,work=out):
        p=subprocess.run(list(map(str,argv)),cwd=work,env=env,capture_output=True,text=True,timeout=120)
        (work/(label+'.out')).write_text(p.stdout);(work/(label+'.err')).write_text(p.stderr);commands.append(dict(argv=list(map(str,argv)),cwd=str(work),returncode=p.returncode));return p
    driver=out/'scalar'
    p=run('build',shlex.split(os.environ.get('HOST_CXX','c++'))+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/foam-scalar.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver]);check('driver-build',p.returncode==0)
    if p.returncode==0:
        p=run('metadata',[driver]);numbers=p.stdout.strip().split();check('metadata-and-node-transport',p.returncode==0 and len(numbers)==2 and numbers[1]=='1021',int(numbers[0]) if len(numbers)==2 and numbers[0].isdigit() else 1)
    representation=out/'float128-representation'
    cc=shlex.split(os.environ.get('HOST_CC','cc'))
    p=run('float128-representation-build',cc+['-std=c99','-pedantic-errors','-Wall','-Wextra','-Werror','-I'+str(src/'aldor/src'),src/'modernization/tests/foam-float128-representation.c','-o',representation])
    check('float128-representation-strict-c99-build',p.returncode==0)
    if p.returncode==0:
        p=run('float128-representation',[representation]);numbers=p.stdout.strip().split()
        check('float128-representation-classification-comparison-unary-adjacent',p.returncode==0 and len(numbers)==1 and numbers[0]=='94',int(numbers[0]) if len(numbers)==1 and numbers[0].isdigit() else 1)
    if (out/'scalar').is_file():
        for mode in ('bad-read','bad-write'):
            for selector in [0,263,2047,18432,65535,65536]+[int(r['selector'],0)for r in csv.DictReader((src/'modernization/tests/foam-b41-7b-invalid-selectors.tsv').open(),delimiter='\t')]:
                p=run(mode+str(selector),[driver,mode,selector])
                check(mode+'/'+str(selector),p.returncode==1 and 'invalid or unregistered scalar operation/signature' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
    if (out/'scalar').is_file():
        for count in (-1,0,5,1000000000):
            p=run('bad-count'+str(count),[driver,'bad-count',count])
            check('bad-count/'+str(count),p.returncode==1 and 'invalid or unregistered scalar operation/signature' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
    aldor=root/'bin/aldor'
    expressions={
        'expression':'(BCall SIntEQ (Cast SInt (ScalarOp Int32_Add (Bits32 0 0 0 0) (Bits32 0 0 0 0))) (SInt 0))',
        'nested':'(ScalarOp Int32_Add (ScalarOp Int32_Sub (Bits32 1 0 0 0) (Bits32 0 0 0 0)) (Bits32 0 0 0 0))',
        'bits':'(ScalarOp Bits32_Compress (Bits32 1 0 0 0) (Bits32 2 0 0 0))',
        'concat':'(ScalarOp Bits128_Concat (Bits64 0 0 0 0 0 0 0 0) (Bits64 0 0 0 0 0 0 0 0))',
        'int':'(ScalarOp Int32_AddSat (Bits32 0 0 0 0) (Bits32 0 0 0 0))',
        'nat':'(ScalarOp Nat64_Div (Bits64 0 0 0 0 0 0 0 0) (Bits64 1 0 0 0 0 0 0 0))',
        'flo':'(ScalarOp Flo64_MulAdd (DFlo 0.0) (DFlo 0.0) (DFlo 0.0))',
        'flo-convert':'(ScalarOp Flo64ToFlo32 (DFlo -0.0))',
        'flo32-to-flo16':'(ScalarOp Flo32ToFlo16 (Cast SFlo (Bits32 0 0 128 63)))',
        'flo64-to-flo16':'(ScalarOp Flo64ToFlo16 (Cast DFlo (Bits64 0 0 0 0 0 0 240 63)))',
        'flo128-to-flo16':'(ScalarOp Flo128ToFlo16 (Bits128 0 0 0 0 0 0 0 0 0 0 0 0 0 0 255 63))',
        'flo128-to-flo32':'(ScalarOp Flo128ToFlo32 (Bits128 0 0 0 0 0 0 0 0 0 0 0 0 0 0 255 63))',
        'flo16-to-flo64':'(ScalarOp Flo16ToFlo64 (Bits16 0 60))',
        'flo128-to-flo64':'(ScalarOp Flo128ToFlo64 (Bits128 0 0 0 0 0 0 0 0 0 0 0 0 0 0 255 63))',
        'flo16-to-flo128':'(ScalarOp Flo16ToFlo128 (Bits16 0 60))',
        'flo32-to-flo128':'(ScalarOp Flo32ToFlo128 (Cast SFlo (Bits32 0 0 128 63)))',
        'flo64-to-flo128':'(ScalarOp Flo64ToFlo128 (Cast DFlo (Bits64 0 0 0 0 0 0 240 63)))',
        'bits16-flo16-bitcast':'(ScalarOp Bits16_BitcastFlo16 (Bits16 85 125))',
        'flo16-bits16-bitcast':'(ScalarOp Flo16_BitcastBits16 (Bits16 85 125))',
        'bits32-flo32-bitcast':'(ScalarOp Bits32_BitcastFlo32 (Bits32 1 0 128 127))',
        'flo32-bits32-bitcast':'(ScalarOp Flo32_BitcastBits32 (Cast SFlo (Bits32 1 0 128 127)))',
        'bits64-flo64-bitcast':'(ScalarOp Bits64_BitcastFlo64 (Bits64 1 0 0 0 0 0 240 127))',
        'flo64-bits64-bitcast':'(ScalarOp Flo64_BitcastBits64 (Cast DFlo (Bits64 1 0 0 0 0 0 240 127)))',
        'bits128-flo128-bitcast':'(ScalarOp Bits128_BitcastFlo128 (Bits128 1 0 0 0 0 0 0 0 0 0 0 0 0 0 248 127))',
        'flo128-bits128-bitcast':'(ScalarOp Flo128_BitcastBits128 (Bits128 1 0 0 0 0 0 0 0 0 0 0 0 0 0 248 127))',
        'int-to-flo':'(ScalarOp Nat128ToFlo32 (Bits128 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255))',
        'flo-to-int':'(ScalarOp Flo64ToInt32 (DFlo -3.9))',
        'flo-to-nat':'(ScalarOp Flo64ToNat32 (DFlo -0.5))',
        'checked-add':'(ScalarOp Int32_AddChk (Bits32 1 0 0 0) (Bits32 2 0 0 0))',
        'checked-float-to-int':'(ScalarOp Flo64ToInt32Chk (DFlo -3.9))',
        'checked-float-to-int16':'(ScalarOp Flo64ToInt16Chk (DFlo -3.9))',
        'checked-float-to-int64':'(ScalarOp Flo64ToInt64Chk (DFlo -3.9))',
        'checked-float-to-int128':'(ScalarOp Flo64ToInt128Chk (DFlo -3.9))',
        'char':'(ScalarOp Char32_Valid (Bits32 0 0 0 0))',
        'convert':'(ScalarOp Convert32_IntToNatSat (Bits32 0 0 0 0))'}
    for width in (1,2,4,8,16,32,64,128):
        for kind in ('Int','Nat'):
            for bound in ('MinVal','MaxVal'):
                name=f'{kind}{width}_{bound}'
                expressions[name]=f'(ScalarOp {name})'
    for name,expression in expressions.items():
        work=out/name;work.mkdir();(work/'smoke.fm').write_text(unit(expression))
        p=run('audit',[driver,'audit',work/'smoke.fm'],work);check(name+'/audit',p.returncode==0)
        # Serialization is a Q0 transport control: active Q1 optimization may
        # legitimately rewrite the enclosing legacy SIntEQ(x,0) to IsZero.
        p=run('write',[aldor,'-Q0','-Fao','smoke.fm'],work);check(name+'/ao-write',p.returncode==0 and 'Program fault' not in p.stdout+p.stderr)
        p=run('read',[aldor,'-Q0','-Ffm=decoded.fm','smoke.ao'],work);check(name+'/ao-read',p.returncode==0 and expression.split()[1] in (work/'decoded.fm').read_text())
        check(name+'/canonical-bcall',p.returncode==0 and '(ScalarOp ' not in (work/'decoded.fm').read_text() and '(BitsOp ' not in (work/'decoded.fm').read_text())
        for label,flags in [('C99',['-Q3','-Fc']),('CommonLisp',['-Scommon','-Flsp=out.lsp']),('Scheme',['-Sscheme','-Flsp=out.scm']),('interpreter',['-Ginterp'])]:
            p=run(label,[aldor,*flags,'smoke.ao'],work)
            supported=label in ('C99','interpreter','CommonLisp','Scheme')
            check(name+('/accept-' if supported else '/reject-')+label,(p.returncode==0 if supported else p.returncode==1 and 'unsupported scalar operation' in p.stdout+p.stderr) and 'Program fault' not in p.stdout+p.stderr)
    for name,expression in {
        'arity':'(ScalarOp Int32_Add (Bits32 0 0 0 0))',
        'type':'(ScalarOp Int32_Add (SInt 0) (Bits32 0 0 0 0))',
        'unknown-builtin':'(BCall Int32_Unassigned (Bits32 0 0 0 0) (Bits32 0 0 0 0))',
        'rounding':'(ScalarOp Flo64_MulAddRnd (DFlo 0.0) (DFlo 0.0) (DFlo 0.0))',
        'dots':'(ScalarOp Int32.Add (Bits32 0 0 0 0) (Bits32 0 0 0 0))'}.items():
        work=out/('bad-'+name);work.mkdir();(work/'smoke.fm').write_text(unit(expression))
        p=run('reject',[driver,'audit',work/'smoke.fm'],work);check('reject-'+name,p.returncode==1 and 'Fatal Error' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
    report=dict(results=results,commands=commands,artifact_dir=str(out));encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(r[v] for r in results.values()) for k,v in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]};print('FOAM scalar: '+' '.join(f'{k}={v}' for k,v in totals.items()));print('Artifacts: '+str(out));return int(bool(totals['FAIL']))
if __name__=='__main__':raise SystemExit(main())
