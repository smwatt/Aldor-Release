#!/usr/bin/env python3
# foamc-selector-regression.py: Registered scalar selectors: independent
# oracles, AO29, C99/interpreter Q0/Q3.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Registered scalar selectors: independent oracles, AO29, C99/interpreter Q0/Q3."""
import argparse,csv,ctypes,io,json,math,os,random,re,shlex,subprocess,tempfile
from pathlib import Path
from native_test_toolchain import CYGWIN, LINUX
import scalar_annotations as annotations

def bits(w,x):
    x&=(1<<w)-1
    return '(Bits%d %s)'%(w,' '.join(str((x>>(8*i))&255) for i in range(max(1,w//8))))
def signed(x,w):return x-(1<<w) if x>>(w-1) else x

def oracle(f,w,name,mode,a):
    mask=(1<<w)-1;x=a[0];y=a[1] if len(a)>1 else 0
    if f==1:
        if name in ('AddCarry','SubBorrow'):
            total=a[1]+a[2]+a[0] if name=='AddCarry' else a[1]-a[2]-a[0]
            return [total&mask,int(total>(mask) if name=='AddCarry' else total<0)]
        if name in ('ShL','ShR','RotL','RotR'):
            s=a[1]
            if name in ('ShL','ShR'):
                if s>=w:return 0
                return ((x<<s) if name=='ShL' else (x>>s))&mask
            s%=w
            return (((x<<s)|(x>>(w-s))) if name=='RotL' else
                    ((x>>s)|(x<<(w-s))))&mask if s else x&mask
        values={'Not':~x,'And':x&y,'Or':x|y,'Xor':x^y,'AndNot':x&~y,'OrNot':x|~y,'Nand':~(x&y),'Nor':~(x|y),'Xnor':~(x^y),'EQ':int(x==y),'NE':int(x!=y)}
        if name in values:return values[name]&mask
        if name=='Reverse1':return int(format(x,'0%db'%w)[::-1],2)
        if name=='Reverse8':return int.from_bytes(x.to_bytes(w//8,'little'),'big')
        if name=='Concat':return (x<<(w//2))|y
        if name not in ('Compress','Expand'):
            raise ValueError('unknown bit-vector oracle: '+name)
        out=0;j=0
        for i in range(w):
            if (y>>i)&1:
                if name=='Compress':out|=((x>>i)&1)<<j
                else:out|=((x>>j)&1)<<i
                j+=1
        return out
    if f in (2,3):
        x=signed(x,w) if f==2 else x;y=signed(y,w) if f==2 else y
        if name in ('Mul2n','Quo2n'):
            s=a[1]
            if s>=w:return 0
            if name=='Mul2n':return (x*(1<<s))&mask
            return (abs(x)//(1<<s)*(-1 if x<0 else 1))&mask if f==2 else x>>s
        if name in ('EQ','NE','LT','LE','GT','GE'):return int({'EQ':x==y,'NE':x!=y,'LT':x<y,'LE':x<=y,'GT':x>y,'GE':x>=y}[name])
        if name=='Cmp':return ((x>y)-(x<y))&((1<<64)-1)
        if name in ('IsZero','IsNeg','IsPos'):return int({'IsZero':x==0,'IsNeg':x<0,'IsPos':x>0}[name])
        if name in ('Div','Quo','Rem','Mod'):
            q=(abs(x)//abs(y))*(-1 if (x<0)!=(y<0) else 1);r=x-q*y
            if name=='Div':return [q&mask,r&mask]
            return {'Quo':q,'Rem':r,'Mod':x%abs(y)}[name]&mask
        z={'Add':lambda:x+y,'Sub':lambda:x-y,'Mul':lambda:x*y,'Neg':lambda:-x,'Abs':lambda:abs(x),'Min':lambda:min(x,y),'Max':lambda:max(x,y)}[name]()
        if mode:z=max(-(1<<(w-1)) if f==2 else 0,min((1<<(w-1))-1 if f==2 else mask,z))
        return z&mask
    if f==4:
        if name in ('EQ','NE','LT','LE','GT','GE'):return int({'EQ':x==y,'NE':x!=y,'LT':x<y,'LE':x<=y,'GT':x>y,'GE':x>=y}[name])
        if name=='Cmp':return (x>y)-(x<y)
        if name in ('IsZero','IsNeg','IsPos'):return int({'IsZero':x==0,'IsNeg':x<0,'IsPos':x>0}[name])
        return {'Add':lambda:x+y,'Sub':lambda:x-y,'Mul':lambda:x*y,'Div':lambda:x/y,'Neg':lambda:-x,'Abs':lambda:abs(x),'Sqrt':lambda:math.sqrt(x),'MulAdd':lambda:x*y+a[2]}[name]()
    if f==5:
        return int({'Valid':x<=0x10ffff and not 0xd800<=x<=0xdfff,'EQ':x==y,'NE':x!=y,'LT':x<y,'LE':x<=y}[name])
    if f==8:
        if name.startswith(('SignExtend','ZeroExtend')):
            source=int(re.search(r'\d+$',name)[0]);x&=(1<<source)-1
            return (signed(x,source) if name.startswith('SignExtend') else x)&mask
        if name.startswith('Trunc'):
            destination=int(re.search(r'\d+$',name)[0]);return x&((1<<destination)-1)
        if name in ('IntToNat','NatToInt'):
            return max(0,signed(x,w)) if name=='IntToNat' else min(x,(1<<(w-1))-1)
        if 'To' in name and name[:3] in ('Int','Nat'):
            match=re.fullmatch(r'(Int|Nat)(\d+)To(Int|Nat)(\d+)',name)
            if match:
                source_kind,source,dest_kind,dest=match.groups();source=int(source);dest=int(dest)
                value=signed(x,source) if source_kind=='Int' else x&((1<<source)-1)
                return value&((1<<dest)-1)
            match=re.fullmatch(r'(Int|Nat)(16|32)ToFlo(32|64)',name)
            if not match:raise ValueError(name)
            source_kind,source,dest=match.groups();source=int(source);dest=int(dest)
            value=signed(x,source) if source_kind=='Int' else x&((1<<source)-1)
            # These registered subsets are total and exactly representable.
            sign=1 if value<0 else 0;mag=abs(value);precision,eb=(24,8) if dest==32 else (53,11)
            if not mag:return sign<<(dest-1)
            exponent=mag.bit_length()-1
            mantissa=(mag<<(precision-1-exponent))&((1<<(precision-1))-1)
            return (sign<<(dest-1))|((exponent+((1<<(eb-1))-1))<<(precision-1))|mantissa
        raise ValueError(name)
    raise ValueError(name)

def opname(row):
    full=row['name']
    if int(row['family'])==8 and 'To' in full and '_' not in full:return full
    return full.rsplit('_',1)[-1]

def source_width(row):
    op=int(row['selector'])&63
    if 2<=op<=17:return 1<<(op-2 if op<10 else op-10)
    if 18<=op<=25:return 1<<(op-18)
    if 26<=op<=49:return 1<<((op-26)%8)
    if 50<=op<=53:return 16
    if op in (54,55):return 32
    return int(row['width'])

def unit(statements,locals,formats):
    return f'''(Unit (DFmt
 (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init))
 (DDecl Consts (Decl Prog "smoke" -1 4))
 (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {formats})
 (DDef (Def (Const 0) (Prog 0 {len(statements)+1} NOp 0 8192 0 0 0
 (DDecl Params) (DDecl Locals {locals}) (DFluid) (DEnv 4)
 (Seq {' '.join(statements)} (Return (Values)))))
 (Def (Glo 0) (Clos (Env 0) (Const 0)))))'''

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);ap.add_argument('--case',choices=('all','calls'),default='all');a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='foamc-selectors-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root));results={};commands=[]
    def check(name,ok,count=1):results[name]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0)
    def run(label,args,work=out):
        p=subprocess.run(list(map(str,args)),cwd=work,env=env,capture_output=True,text=True,timeout=240)
        (work/(label+'.out')).write_text(p.stdout);(work/(label+'.err')).write_text(p.stderr);commands.append(dict(argv=list(map(str,args)),cwd=str(work),returncode=p.returncode));return p
    for language, standard, role, default in [('c', 'c99', 'HOST_CC', 'cc'),
                                               ('c++', 'c++20', 'HOST_CXX', 'c++')]:
        for opt in ('-O0', '-O2'):
            key = 'float-predicates-' + standard + opt
            compiler = shlex.split(env.get(role, default))
            build = run(key + '-build', compiler + ['-x', language, '-std=' + standard, opt,
                        '-I' + str(root/'include'), src/'modernization/tests/foamc-float-predicates.c',
                        '-lm', '-o', out/key])
            check(key + '/build', build.returncode == 0)
            if build.returncode == 0:
                test = run(key, [out/key])
                check(key + '/canonical', test.returncode == 0 and not test.stdout and not test.stderr)
    driver=out/'metadata';p=run('build-metadata',shlex.split(os.environ.get('HOST_CXX','c++'))+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/foam-scalar.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver]);check('metadata-build',p.returncode==0)
    if p.returncode:return 1
    p=run('coverage',[driver,'coverage']);rows=list(csv.DictReader(io.StringIO(p.stdout),delimiter='\t'))
    # Frozen contract: 957 original + 16 typed carry + 26 Hint + 22 Chain.
    check('complete-scalar-registry',len(rows)==annotations.REGISTRY_SIZE);(out/'coverage.tsv').write_text(p.stdout)
    check('base-Hint-Chain-signature-counts',all(sum(int(r['annotation_count'])==n for r in rows)==count for n,count in annotations.SIGNATURE_COUNTS.items()))
    catalog={int(row['selector']):row for row in rows}
    def execute(work,key,label,invalid=False):
        p=run('ao-write',[root/'bin/aldor','-Fao','smoke.fm'],work);check(f'{key}/ao-write',p.returncode==0)
        for q in (0,3):
            p=run(f'interp-Q{q}',[root/'bin/aldor',f'-Q{q}','-Ginterp','smoke.ao'],work);check(f'{key}/interp-Q{q}',(p.returncode==1 and 'unsupported scalar' in p.stdout+p.stderr) if invalid else p.returncode==0,label)
            p=run(f'C99-Q{q}',[root/'bin/aldor',f'-Q{q}','-Fc','smoke.ao'],work);ok=p.returncode==0
            if ok:
                text=(work/'smoke.c').read_text();closure=re.search(r'extern FiClos (G_\w+_smoke);',text);init=re.search(r'\b(INIT__0_\w+)\(void\)',text);ok=bool(closure and init)
            if ok:
                (work/'driver.c').write_text(f'#include "smoke.c"\nint main(void){{{init[1]}();((void (*)(FiEnv)){closure[1]}->prog->fun)({closure[1]}->env);return 0;}}\n')
                p=run(f'compile-Q{q}',shlex.split(os.environ.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work);ok=p.returncode==0
            if ok:
                p=run(f'link-Q{q}',shlex.split(os.environ.get('HOST_CXX','c++'))+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'],work);ok=p.returncode==0
            if ok:
                p=run(f'run-Q{q}',[work/'driver'],work);ok=(p.returncode==1 and 'unsupported scalar input' in p.stderr) if invalid else p.returncode==0
            check(f'{key}/C99-Q{q}',ok,label)
            # Installed-runtime acceptance: ordinary unicl, substantial 128-bit
            # operations and real closure/tuple bootstrap, both runtime archives.
            if key in ('2/128','foamc-selector-calls'):
                for runtime in ('libfoam','libfoam-debug'):
                    linked=False
                    if ok:
                        libs = [root/'lib/libaxllib.a', root/'lib'/(runtime+'.a'), root/'lib/libfoamlib.a']
                        if LINUX or CYGWIN:
                            # unicl reverses positional files. Keep archive
                            # searches after the object supplying unresolved symbols.
                            libs = ['-L'+str(root/'lib'), '-laxllib', '-l'+runtime[3:], '-lfoamlib']
                        p=run(f'unicl-{runtime}-Q{q}',[root/'bin/unicl','driver.o',*libs,'-lm','-o','unicl-driver'],work)
                        linked=p.returncode==0
                        if linked:linked=run(f'unicl-{runtime}-run-Q{q}',[work/'unicl-driver'],work).returncode==0
                    check(f'{key}/unicl-{runtime}-Q{q}',linked,label)
    groups={};unsupported=[];rng=random.Random(3603)
    for row in rows:
        base=annotations.mathematical(row,catalog)
        f=int(base['family']);w=int(base['width']);m=int(base['mode']);name=opname(base);name=name[:-3] if m==1 else name
        expected=f in (1,4,5,7,8) or (f in (2,3) and (name in ('Cmp','EQ','NE','LT','LE','GT','GE','IsZero','IsNeg','IsPos','MinVal','MaxVal') or w>=16))
        if f in (2,3) and name=='Cmp' and ctypes.sizeof(ctypes.c_ulong)!=8:expected=False
        check(row['name']+'/support',int(row['C99'])==int(row['interpreter'])==int(expected))
        if not expected:unsupported.append(row);continue
        # Float selectors use typed runtime carriers and exact classification,
        # conversion and Flo128 checks in the hosted scalar regression.
        if f==4:continue
        # Chain64's multi-result signatures and arithmetic identities have a
        # dedicated exact-oracle Q0-Q3 runner; do not feed them to this scalar
        # one-result fixture generator.
        if f==7:continue
        # Nullary constants have dedicated MinVal/MaxVal and scalar-constant
        # regressions; this operation oracle requires at least one operand.
        if int(base['arguments'])==0 or name.endswith('Chk') or name in ('Next','Prev','SignBit','IsFinite','IsInf','IsNaN','IsNormal','IsSubnormal') or (f==8 and ('ToFlo' in name or name.startswith('Flo'))) or (f==4 and 'To' in name):continue
        group=groups.setdefault((f,w),[]);aw=source_width(row) if f==8 else w//2 if f==1 and name=='Concat' else w;mask=(1<<aw)-1
        vectors=[(0,1),(1,1),(mask,3),(1<<(aw-1),mask),(mask>>1,2),(rng.getrandbits(aw),rng.getrandbits(aw) or 1)]
        if f==1 and name in ('ShL','ShR','RotL','RotR'):
            vectors=[(0,0),(1,1),(mask,max(0,aw-1)),(1<<(aw-1),aw),
                     (mask,aw+1),(rng.getrandbits(aw), (1<<64)-1)]
        if f in (2,3) and name in ('Mul2n','Quo2n'):
            vectors=[(0,0),(1,1),(mask,max(0,w-1)),(1,w),(mask,w+1),(1,(1<<64)-1)]
        if f==4:vectors=[(4.0,2.0),(0.0,1.0),(-4.0,2.0),(1.5,-2.0)] if name!='Sqrt' else [(4.0,2.0),(0.0,1.0),(16.0,2.0)]
        if f==5:vectors=[(0,1),(0xd7ff,0xe000),(0xd800,0xdfff),(0x10ffff,0x10fffe),(0x110000,0)] if name=='Valid' else [(0,1),(0xd7ff,0xe000),(0x10ffff,0x10fffe)]
        if f==1 and name in ('AddCarry','SubBorrow'):
            vectors=[(0,0),(0,mask),(mask,mask),(mask,1),(1,mask),(mask>>1,1<<(w-1))]
        for x,y in vectors:
            if f!=4:
                x&=(1<<aw)-1
                if not (f==1 and name in ('ShL','ShR','RotL','RotR') or
                        f in (2,3) and name in ('Mul2n','Quo2n')):
                    y&=(1<<aw)-1
            if f in (2,3) and name in ('Div','Quo','Rem','Mod') and (y==0 or (f==2 and x==1<<(w-1) and y==mask)):continue
            mathematical_args=([int(x&1),x,y] if f==1 and name in ('AddCarry','SubBorrow') else [x,y][:int(base['arguments'])])
            expected_value=oracle(f,w,name,m,mathematical_args)
            args=annotations.operands(row,base,mathematical_args)
            literals=annotations.literals(row,args,bits)
            expression=f'(BCall {row["name"]} '+ ' '.join(literals)+')'
            group.append((row,expression,expected_value))
    if a.case=='calls':groups={};unsupported=[]
    for (f,w),cases in groups.items():
        work=out/f'f{f}-w{w}';work.mkdir();statements=[];label=0
        locals=f'(Decl Bits{w} "q" -1 4) (Decl Bits{1 if f==1 else w} "r" -1 4)' if f in (1,2,3) else ''
        formats=f'(DDecl Multis (Decl Bits{w} "q" -1 4) (Decl Bits{1 if f==1 else w} "r" -1 4))' if f in (1,2,3) else ''
        for row,expression,value in cases:
            n=opname(annotations.mathematical(row,catalog));values=value if isinstance(value,list) else [value]
            if len(values)>1:statements.append(f'(Set (Values (Loc 0) (Loc 1)) (MFmt 5 {expression}))')
            for i,v in enumerate(values):
                e=f'(Loc {i})' if len(values)>1 else expression
                if f==4 and n not in ('EQ','NE','LT','LE','GT','GE'):cond=f'(BCall {"SFlo" if w==32 else "DFlo"}EQ {e} ({"SFlo" if w==32 else "DFlo"} {v}))'
                elif f==8 and n.endswith(('ToFlo32','ToFlo64')):cond=f'(Cast Bool (BitsOp Bits1 4 (Cast Bits{w} {e}) {bits(w,v)}))'
                elif n=='Cmp':cond=f'(BCall SIntEQ (Cast SInt {e}) (SInt {signed(v,64)}))'
                else:
                    rw=1 if (f==1 and n in ('AddCarry','SubBorrow') and i==1) or n in ('EQ','NE','LT','LE','GT','GE','IsZero','IsNeg','IsPos','Valid') else w
                    cond=f'(Cast Bool (BitsOp Bits1 4 {e} {bits(rw,v)}))'
                statements.extend([f'(If {cond} {label})','(BCall Halt (SInt 104))',f'(Label {label})']);label+=1
        (work/'smoke.fm').write_text(unit(statements,locals,formats))
        execute(work,f"{f}/{w}",label)
    for fixture,count in [('foamc-selector-calls',4),('foamc-selector-float-calls',5)]:
        work=out/fixture;work.mkdir();(work/'smoke.fm').write_text((src/'modernization/tests'/(fixture+'.fm')).read_text());execute(work,fixture,count)
# Division-domain failures are exercised by foam-division-error-regression.py,
# which catches the established runtime errors in isolated backend harnesses.
# Duplicating them here used the obsolete "unsupported scalar input" diagnostic
# and bypassed the C99 exception wrapper, producing false failures.
    for row in unsupported:
        work=out/('unsupported-'+row['name']);work.mkdir();f=int(row['family']);w=int(row['width']);expr=f'(BCall {row["name"]} '+ ' '.join((f'(DFlo 1.0)' if w==64 else '(SFlo 1.0)') if f==4 else bits(w,1) for _ in range(int(row['arguments'])))+')';(work/'smoke.fm').write_text(unit([expr],'',''))
        for backend,flag in [('C99','-Fc'),('interpreter','-Ginterp')]:
            p=run(backend,[root/'bin/aldor',flag,'smoke.fm'],work);check(row['name']+'/'+backend+'-rejection',p.returncode==1 and 'unsupported scalar operation' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
    bad_signatures=[
        ('operand','(BCall Int32_Add (SInt 1) (Bits32 1 0 0 0))','',''),
        ('carry-operand','(ScalarOp Bits64_AddCarry (Bits64 1 0 0 0 0 0 0 0) (Bits64 0 0 0 0 0 0 0 0) (Bits64 0 0 0 0 0 0 0 0))','',''),
        ('carry-result','(Set (Values (Loc 0) (Loc 1)) (MFmt 5 (ScalarOp Bits64_AddCarry (Bits1 0) (Bits64 0 0 0 0 0 0 0 0) (Bits64 0 0 0 0 0 0 0 0))))','(Decl Bits64 "lo" -1 4) (Decl Bits64 "carry" -1 4)','(DDecl Multis (Decl Bits64 "lo" -1 4) (Decl Bits64 "carry" -1 4))'),
        ('result-count','(Set (Values (Loc 0)) (MFmt 5 (BCall Nat32_Div (Bits32 8 0 0 0) (Bits32 3 0 0 0))))','(Decl Bits32 "q" -1 4)','(DDecl Multis (Decl Bits32 "q" -1 4))'),
        ('result-type','(Set (Values (Loc 0) (Loc 1)) (MFmt 5 (BCall Nat32_Div (Bits32 8 0 0 0) (Bits32 3 0 0 0))))','(Decl Bits64 "q" -1 4) (Decl Bits64 "r" -1 4)','(DDecl Multis (Decl Bits64 "q" -1 4) (Decl Bits64 "r" -1 4))')]
    for name,expression,decls,formats in bad_signatures:
        work=out/('bad-'+name);work.mkdir();(work/'smoke.fm').write_text(unit([expression],decls,formats))
        for mode,opts in [('default',[]),('modern',['-Qscalar-emit','-Qcfold-new','-Qpeep-new']),
                          ('historical',['-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new'])]:
          for q in (0,3):
           for backend,flag in [('C99','-Fc'),('interpreter','-Ginterp')]:
            p=run(mode+'-'+str(q)+'-'+backend,[root/'bin/aldor',*opts,f'-Q{q}',flag,'smoke.fm'],work)
            diagnostic=p.stdout+p.stderr
            # Invalid input must be rejected before constant folding can erase
            # the call and its inconsistent physical result declaration.
            expected='Int32_Add operand 0: expected Bits32' if name=='operand' else 'Bits64_AddCarry operand 0: expected Bits1' if name=='carry-operand' else 'mismatch'
            check(name+'/'+mode+f'/Q{q}/'+backend+'-rejection',p.returncode==1 and 'scalar operation' in diagnostic and expected in diagnostic and 'Program fault' not in diagnostic)
    report=dict(results=results,commands=commands,artifact_dir=str(out));encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(r[v] for r in results.values()) for k,v in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]};print('FOAM C selectors: '+' '.join(f'{k}={v}' for k,v in totals.items()));print('Artifacts: '+str(out));return int(bool(totals['FAIL']))
if __name__=='__main__':raise SystemExit(main())
