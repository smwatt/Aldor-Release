# foundation.py: AS2.2 intrinsic scalar qualification; local selected
# compiler, private products.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""AS2.2 intrinsic scalar qualification; local selected compiler, private products.

The opt-in test profile shares the installed mathematical source macros. It does
not replace the public scalars: scalar constant publication and DataType layering
are separately tested limitations. No compiler or installation is modified.
"""
from pathlib import Path
import argparse, hashlib, json, os, random, shutil, struct, subprocess, time

def vectors(selection=None):
    lines=['#include "axllib"','#library FoundationNames "foundation-names.ao"',
           '#library MathTypes "math-types.ao"','#library Profile "intrinsic-scalars.ao"',
           '#library GenericCode "generic.ao"','import from FoundationNames,MathTypes,Profile,GenericCode;',
           '#library NativeCounts "fixed-integer.ao"','macro Count == SNat$NativeCounts;','import from SingleInteger,Bool;' , 'import {Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew;} from Builtin;', 'checks:SingleInteger:=0;',
           'check(ok:Bool):()=={free checks; if not ok then error "AS2.2 scalar reference mismatch";checks:=checks+1;}']
    count=0
    def check(expr):
        nonlocal count
        count+=1;lines.append(f'check({expr});')
    def bits(x,w):return '"'+format(x% (1<<w),'b')+'"'
    rng=random.Random(2101)
    for name,w,signed in [(f+suffix,w,f=='Int') for f in ['Int','Nat'] for suffix,w in [('',64),('16',16),('32',32),('64',64),('128',128)]]:
        if selection and name not in selection:continue
        lo=-(1<<(w-1))if signed else 0;hi=(1<<(w-int(signed)))-1
        pairs=[(0,1),(hi,1),(lo,1),(hi,hi),(lo,hi),(lo,-1 if signed else hi),(-1 if signed else hi,lo if signed else hi),(17,-3 if signed else 3),(-17 if signed else 17,3),(-1 if signed else hi,hi)]
        pairs +=[(rng.randint(lo,hi),rng.randint(lo,hi))for _ in range(4)]
        def rd(x):return f'probeRead({bits(x,w)})${name}'
        def eq(expr,v):check(f'probeBits?({expr},{bits(v,w)})${name}')
        check(f'({name} has '+('IntegerType'if signed else'NaturalType')+')')
        check(f'arithmeticMember({name})')
        eq(f'probeMin()${name}',lo);eq(f'probeMax()${name}',hi)
        for i,(a,b)in enumerate(pairs):
            x=f'x{name}{i}';y=f'y{name}{i}'
            lines.extend([f'{x}:{name}:={rd(a)};',f'{y}:{name}:={rd(b)};'])
            for op,v in [('+',a+b),('-',a-b),('*',a*b)]:eq(f'({x}{op}{y})${name}',v)
            for op,v in [('=',a==b),('~=',a!=b),('<',a<b),('<=',a<=b),('>',a>b),('>=',a>=b)]:check(f'(({x}{op}{y})${name})={str(v).lower()}')
            if b and not(signed and a==lo and b==-1):
                q=(abs(a)//abs(b))*(-1 if(a<0)!=(b<0)else 1);r=a-q*b
                eq(f'({x} quo {y})${name}',q);eq(f'({x} rem {y})${name}',r);eq(f'({x} mod {y})${name}',a%abs(b))
                qn=f'q{name}{i}';rn=f'r{name}{i}';lines.append(f'({qn},{rn}):=quotients({name},{x},{y});');eq(qn,q);eq(rn,r)
            if signed and a==lo and b==-1:
                eq(f'({x} rem {y})${name}',0);eq(f'({x} mod {y})${name}',0)
            check(f'(zero?({x})${name})={str(a==0).lower()}');check(f'(one?({x})${name})={str(a==1).lower()}')
            if signed:
                for op,v in [('checkedNegate',-a),('checkedAbs',abs(a))]:
                    vv='v'+op+name+str(i);valid='ok'+op+name+str(i);lines.append(f'({vv},{valid}):={op}({x})${name};');check(valid+'='+str(lo<=v<=hi).lower())
                    if lo<=v<=hi:eq(vv,v)
            for op,v in [('checkedAdd',a+b),('checkedSub',a-b),('checkedMul',a*b)]:
                vn=f'v{op}{name}{i}';ok=f'ok{op}{name}{i}';lines.append(f'({vn},{ok}):={op}({x},{y})${name};')
                valid=lo<=v<=hi;check(ok+'='+str(valid).lower())
                if valid:eq(vn,v)
            if signed and a!=lo:
                eq(f'(-{x})${name}',-a);eq(f'abs({x})${name}',abs(a))
            if i==8:
                lines.append(f'wideCapture{name}:=captured({name},{x});')
                eq(f'wideCapture{name}({y})',a+b)
                lines.append(f'wideIdentity{name}:=identityMap({name});')
                eq(f'wideIdentity{name}({x})',a)
                lines.append(f'(wideMixedA{name},wideMixedB{name},wideMixedC{name}):=mixed({name},{x},true);')
                eq(f'wideMixedA{name}',a+a);check(f'wideMixedB{name}');eq(f'wideMixedC{name}',a*a)
                lines.append(f'(wideChecked{name},wideValid{name}):=checked({name},{x},{rd(1)});')
                check(f'wideValid{name}');eq(f'wideChecked{name}',a)
            if i==0:
                eq(f'twice({name},{y})',2*b);eq(f'polynomial({name},{x},{y})',a*a+b)
                lines.append(f'f{name}:={"captured"}({name},{y});');eq(f'f{name}({y})',2*b)
                lines.append(f'(m{name},b{name},n{name}):=mixed({name},{y},true);');eq(f'm{name}',2*b);check(f'b{name}');eq(f'n{name}',b*b)
    for name,w in [('Bits',64),*[(f'Bits{w}',w)for w in [1,2,4,8,16,32,64,128]]]:
        if selection and name not in selection:continue
        check(f'bitStringMember({name})')
        mask=(1<<w)-1
        for i,(a,b)in enumerate([(0,mask),(mask,1),(1<<(w-1),1),(rng.getrandbits(w),rng.getrandbits(w))]):
            x=f'x{name}{i}';y=f'y{name}{i}';lines.extend([f'{x}:{name}:=probeRead({bits(a,w)})${name};',f'{y}:{name}:=probeRead({bits(b,w)})${name};'])
            for op,v in [('/\\',a&b),('\\/',a|b)]:check(f'probeBits?(({x}{op}{y})${name},{bits(v,w)})${name}')
            check(f'probeBits?(xor({x},{y})${name},{bits(a^b,w)})${name}')
            check(f'probeBits?(combineBits({name},{x},{y}),{bits(a^b,w)})${name}')
            check(f'probeBits?(~({x})${name},{bits(~a,w)})${name}')
            check(f'(length({x})${name} pretend SingleInteger)={w}')
            for pos in range(w):
                nn=f'(Bits128__Trunc64(pattern({bits(pos,64)})) pretend Count)';check(f'(bit?({x},{nn})${name})={str(bool(a>>pos&1)).lower()}')
            for n in [0,1,w-1,w,w+1,(1<<64)-1]:
                nn=f'(Bits128__Trunc64(pattern({bits(n,64)})) pretend Count)' ;rot=n%w
                for op,v in [('shiftLeft',(a<<n)&mask if n<w else 0),('shiftRight',a>>n if n<w else 0),('rotateLeft',((a<<rot)|(a>>(w-rot)))&mask),('rotateRight',((a>>rot)|(a<<(w-rot)))&mask)]:
                    check(f'probeBits?({op}({x},{nn})${name},{bits(v,w)})${name}')
    from fractions import Fraction
    formats=[('Flo',64,11,52),('Flo16',16,5,10),('Flo32',32,8,23),('Flo64',64,11,52),('Flo128',128,15,112)]
    def finite(raw,e,f):
        exp=(raw>>f)&((1<<e)-1);sig=raw&((1<<f)-1);bias=(1<<(e-1))-1
        if exp:sig+=1<<f
        power=(exp-bias if exp else 1-bias)-f
        return (-1 if raw>>(e+f) else 1)*Fraction(sig)*(Fraction(2)**power)
    def rounded(value,e,f):
        sign=int(value<0);v=abs(value);bias=(1<<(e-1))-1
        if not v:return sign<<(e+f)
        power=v.numerator.bit_length()-v.denominator.bit_length()
        if v<Fraction(2)**power:power-=1
        scale=max(power,1-bias)-f;scaled=v/(Fraction(2)**scale);q,r=divmod(scaled.numerator,scaled.denominator)
        q+=int(2*r>scaled.denominator or (2*r==scaled.denominator and q%2))
        if q>=(1<<(f+1)):q//=2;power+=1
        if power>bias:return (sign<<(e+f))|(((1<<e)-1)<<f)
        exp=power+bias if q>=(1<<f) else 0
        return (sign<<(e+f))|(exp<<f)|(q&((1<<f)-1))
    for name,w,e,f in formats:
        if selection and name not in selection:continue
        check(f'({name} has FloatingPointType)');check(f'arithmeticMember({name})')
        bias=(1<<(e-1))-1;inf=((1<<e)-1)<<f;sgn=1<<(w-1)
        vals=[0,sgn,bias<<f,sgn|((bias+1)<<f),inf,sgn|inf,inf|(1<<(f-1)),1,sgn|1,1<<f,((1<<e)-2)<<f,inf-1]
        for i,raw in enumerate(vals):
            x=f'x{name}{i}';lines.append(f'{x}:{name}:=probeRead({bits(raw,w)})${name};');exp=(raw>>f)&((1<<e)-1);fraction=raw&((1<<f)-1);nan=exp==(1<<e)-1 and fraction!=0
            for op,v in [('finite?',exp!=(1<<e)-1),('infinite?',exp==(1<<e)-1 and fraction==0),('nan?',nan),('signBit?',bool(raw&sgn)),('zero?',raw&(sgn-1)==0),('negative?',bool(raw&sgn) and not nan and bool(raw&(sgn-1)))]:check(f'({op}({x})${name})={str(v).lower()}')
            check(f'(({x}={x})${name})={str(not nan).lower()}')
        for aa,bb in [(Fraction(1),Fraction(2)),(Fraction(-2),Fraction(1,2)),(Fraction(2)**(1-bias),Fraction(2)),(Fraction(2)**f,Fraction(1)),(finite(inf-1,e,f),Fraction(2)),(Fraction(3,2),Fraction(1,2)),(Fraction(1),Fraction(3)),(Fraction(1),Fraction(2)**(-f-1)),(Fraction(1)+Fraction(2)**(-f),Fraction(2)**(-f-1)),(Fraction(2)**(1-bias-f),Fraction(2))]:
            ra=rounded(aa,e,f);rb=rounded(bb,e,f)
            for op,value in [('+',aa+bb),('-',aa-bb),('*',aa*bb),('/',aa/bb)]:
                rr=rounded(value,e,f);check(f'probeBits?((probeRead({bits(ra,w)})${name}{op}probeRead({bits(rb,w)})${name})${name},{bits(rr,w)})${name}')
        for ra,rb in [(0,sgn),(inf-1,inf),(sgn|inf,0),(inf|(1<<(f-1)),bias<<f)]:
            nanA=((ra>>f)&((1<<e)-1))==(1<<e)-1 and bool(ra&((1<<f)-1))
            nanB=((rb>>f)&((1<<e)-1))==(1<<e)-1 and bool(rb&((1<<f)-1))
            def number(raw):
                exp=(raw>>f)&((1<<e)-1)
                return (-float('inf')if raw&sgn else float('inf'))if exp==(1<<e)-1 else finite(raw,e,f)
            a=number(ra);bb=number(rb)
            predicates=[('=',not(nanA or nanB)and a==bb),('~=',nanA or nanB or a!=bb),('<',not(nanA or nanB)and a<bb),('<=',not(nanA or nanB)and a<=bb),('>',not(nanA or nanB)and a>bb),('>=',not(nanA or nanB)and a>=bb)]
            for op,wanted in predicates:check(f'((probeRead({bits(ra,w)})${name}{op}probeRead({bits(rb,w)})${name})${name})={str(wanted).lower()}')
        one=bits(bias<<f,w);zero=bits(0,w)
        check(f'infinite?((probeRead({one})${name}/probeRead({zero})${name})${name})${name}')
        check(f'nan?((probeRead({zero})${name}/probeRead({zero})${name})${name})${name}')
        check(f'probeBits?(polynomial({name},probeRead({bits(rounded(Fraction(3,2),e,f),w)})${name},probeRead({bits(rounded(Fraction(1,2),e,f),w)})${name}),{bits(rounded(Fraction(11,4),e,f),w)})${name}')
    # Exhaust all input pairs for narrow comparisons and bit Boolean operations.
    # Dynamic check tallies are returned, not inferred from fixture inventory.
    lines.append('import from Array(String);')
    for w in [1,2,4,8]:
        if selection and not any(fam+str(w) in selection for fam in ['Int','Nat','Bits']):continue
        n=1<<w;table='patterns'+str(w)
        lines.append(f'{table}:Array(String):=['+','.join(bits(i,w)for i in range(n))+'];')
        for fam in ['Int','Nat']:
            name=fam+str(w)
            if selection and name not in selection:continue
            signed=fam=='Int';lo=-(1<<(w-1)) if signed else 0;hi=(1<<(w-int(signed)))-1
            lines.append(f'check(not ({name} has IntegralType));')
            count+=1
            check(f'probeBits?(probeMin()${name},{bits(lo,w)})${name}');check(f'probeBits?(probeMax()${name},{bits(hi,w)})${name}');check(f'not ({name} has ScalarConstants)')
            lines.append(f'for i in 0..{n-1} repeat {{')
            lines.append(f' exX{name}:{name}:=probeRead({table}.(i+1))${name}; exA{name}:SingleInteger:=i;')
            if signed:lines.append(f' if i>={n//2} then exA{name}:=i-{n};')
            lines.append(f' check((zero?(exX{name})${name})=(exA{name}=0));check((one?(exX{name})${name})=(exA{name}=1));')
            if signed:lines.append(f'check((negative?(exX{name})${name})=(exA{name}<0));check((positive?(exX{name})${name})=(exA{name}>0));')
            lines.append(f'for j in 0..{n-1} repeat {{ exY{name}:{name}:=probeRead({table}.(j+1))${name}; exB{name}:SingleInteger:=j;')
            if signed:lines.append(f'if j>={n//2} then exB{name}:=j-{n};')
            for op in ['=','~=','<','<=','>','>=']:lines.append(f'check(((exX{name}{op}exY{name})${name})=(exA{name}{op}exB{name}));')
            lines.append('}}')
            count+=n*(4 if signed else 2)+6*n*n
        name='Bits'+str(w)
        if selection and name not in selection:continue
        lines.append(f'for i in 0..{n-1} repeat {{ exX{name}:{name}:=probeRead({table}.(i+1))${name}; for j in 0..{n-1} repeat {{ exY{name}:{name}:=probeRead({table}.(j+1))${name}; ai:SingleInteger:=i; bj:SingleInteger:=j; both:SingleInteger:=0; either:SingleInteger:=0; different:SingleInteger:=0; place:SingleInteger:=1;')
        lines.append(f'for k in 1..{w} repeat {{ aBit:=ai rem 2;bBit:=bj rem 2; if aBit=1 and bBit=1 then both:=both+place; if aBit=1 or bBit=1 then either:=either+place;if aBit~=bBit then different:=different+place;ai:=ai quo 2;bj:=bj quo 2;place:=place*2; }}')
        lines.append(f'check(probeBits?((exX{name}/\\exY{name})${name},{table}.(both+1))${name});check(probeBits?((exX{name}\\/exY{name})${name},{table}.(either+1))${name});check(probeBits?(xor(exX{name},exY{name})${name},{table}.(different+1))${name});')
        lines.append('}}');count+=3*n*n
    lines.append('print<<"PASS foundation "<<checks<<newline;')
    return '\n'.join(lines)+'\n',count

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cc',default=os.environ.get('HOST_CC',os.environ.get('CC','cc')));p.add_argument('--capabilities',action='store_true');p.add_argument('--domains',nargs='+');p.add_argument('--quick',action='store_true',help='Compact routine representatives; full inventory is the milestone gate');p.add_argument('--variants',nargs='+',default=['Q0','Q3','Q3-noinline']);a=p.parse_args()
    # This recovered profile explicitly qualifies the native64/binary64 host ABI.
    # Fixed-width primitive tests do not establish another native-word target.
    assert struct.calcsize('P')==8 and struct.calcsize('l')==8, 'foundation fixture requires its qualified native64 ABI'
    root=a.root.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);base=Path(__file__).resolve().parent/'foundation'
    env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH'],CC=a.cc,PYTHONDONTWRITEBYTECODE='1');rows=[];commands=[]
    def run(w,label,args):
        start=time.monotonic();r=subprocess.run(list(map(str,args)),cwd=w,env=dict(env,TMPDIR=str(w/'tmp'),ALDORTMP=str(w/'tmp')),text=True,capture_output=True,timeout=180)
        (w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr);commands.append(dict(label=label,argv=list(map(str,args)),exit=r.returncode,seconds=time.monotonic()-start));(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        if r.returncode:raise RuntimeError(label+': '+r.stdout+r.stderr)
        return r
    domains=a.domains or (['Int','Int1','Int64','Int128','Nat128','Bits1','Bits128','Flo32','Flo64']if a.quick else None) or [f+suffix for f in ['Int','Nat','Bits'] for suffix in ['','1','2','4','8','16','32','64','128']]+['Flo','Flo16','Flo32','Flo64','Flo128']
    capabilityCases=json.loads((base/'probes/cases.json').read_text())if a.capabilities else []
    for variant in a.variants:
        w=out/variant;w.mkdir(exist_ok=True);(w/'tmp').mkdir(exist_ok=True)
        for f in base.glob('*.as'):shutil.copyfile(f,w/f.name)
        q='0'if variant=='Q0'else'3';common=[root/'bin/aldor','-laxllib','-laldorstd','-Q'+q,'-Ccc='+a.cc]
        if os.sys.platform.startswith(('linux', 'cygwin')):
            common.append('-laxllib')  # AldorStd also imports AxlLib initializers.
        for name in ['intrinsic-scalars','generic']:run(w,name,[*common,'-Fao','-Fo','-Fc','-Ffm',name+'.as'])
        extra=['-Qno-inline']if variant.endswith('noinline')else[]
        total=0
        for domain in domains:
            source,count=vectors([domain]);stem='check-'+domain.lower()
            (w/(stem+'.as')).write_text(source)
            run(w,stem+'-compile',[*common,*extra,'-Fao','-Fc','-Ffm','-Fx='+stem,stem+'.as','intrinsic-scalars.o','generic.o'])
            r=run(w,stem+'-execute',[w/stem])
            if r.stdout != f'PASS foundation {count}\n' or r.stderr:
                raise RuntimeError((variant, domain, r.stdout, r.stderr))
            total+=count
            print('PASS',variant,domain,count,flush=True)
        run(w,'names-compile',[*common,*extra,'-Fao','-Fc','-Ffm','-Fx=names','names.as'])
        names=run(w,'names-execute',[w/'names']);assert names.stdout=='PASS foundation names 18\n'and not names.stderr
        total+=18
        for member in ['member-domain','member-extension']:
            run(w,member,[*common,'-Fao','-Fo','-Fc','-Ffm',member+'.as'])
        run(w,'unextended-compile',[*common,*extra,'-Fao','-Fc','-Ffm','-Fx=member-unextended','member-unextended.as','member-domain.o'])
        unextended=run(w,'unextended-execute',[w/'member-unextended']);assert unextended.stdout=='PASS foundation unextended 2\n'and not unextended.stderr
        total+=2
        run(w,'member-client-compile',[*common,*extra,'-Fao','-Fc','-Ffm','-Fx=member-client','member-client.as','member-domain.o','member-extension.o'])
        member=run(w,'member-client-execute',[w/'member-client']);assert member.stdout=='PASS foundation extension 4\n'and not member.stderr
        total+=4
        limitations=[]
        if a.capabilities:
            for case in capabilityCases:
                cw=w/case['name'];cw.mkdir(exist_ok=True);(cw/'tmp').mkdir(exist_ok=True)
                shutil.copyfile(base/'probes'/(case['name']+'.as'),cw/'probe.as')
                if case['mode']=='reject':
                    args=[*common,*extra,'-Fao','-Fc','-Ffm','probe.as']
                    rejected=subprocess.run(list(map(str,args)),cwd=cw,env=dict(env,TMPDIR=str(cw/'tmp'),ALDORTMP=str(cw/'tmp')),text=True,capture_output=True,timeout=60)
                    (cw/'compile.out').write_text(rejected.stdout);(cw/'compile.err').write_text(rejected.stderr)
                    commands.append(dict(label=case['name'],argv=list(map(str,args)),exit=rejected.returncode))
                    assert rejected.returncode and ' '.join(case['expected'].split())in' '.join((rejected.stdout+rejected.stderr).split()),(variant,case,rejected.stdout,rejected.stderr)
                    limitations.append(dict(name=case['name'],kind=case.get('kind','compiler-limit')))
                else:
                    run(cw,'compile',[*common,*extra,'-Fao','-Fc','-Ffm','-Fx=probe','probe.as'])
                    control=run(cw,'execute',[cw/'probe']);assert control.stdout==case['expected']and not control.stderr,(case,control.stdout,control.stderr)
                total+=1
        run(w,'error-control',[a.cc,'-c',base/'error-control.c','-o','error-control.o'])
        run(w,'errors-compile',[*common,*extra,'-Fao','-Fc','-Ffm','-Fx=errors','errors.as','intrinsic-scalars.o','generic.o','error-control.o'])
        for errorMode in [0,1]:
            args=[w/'errors'];xx=subprocess.run(list(map(str,args)),cwd=w,env=dict(env,SCALAR_ERROR_MODE=str(errorMode)),text=True,capture_output=True,timeout=30)
            (w/f'error-{errorMode}.out').write_text(xx.stdout);(w/f'error-{errorMode}.err').write_text(xx.stderr)
            assert xx.stdout.splitlines()==['bitstring: index out of range','Unhandled Exception: RuntimeError(??)','(Aldor error) Halt']and not xx.stderr,(variant,errorMode,xx.returncode,xx.stdout,xx.stderr)
            total+=1
        rows.append(dict(variant=variant,checks=total,status='PASS',domains=domains,capabilityCases=capabilityCases,expectedRejections=limitations));print('PASS foundation',variant,total,'checks;',len(limitations),'expected rejections',flush=True)
    (out/'results.json').write_text(json.dumps(dict(passCount=sum(r['checks']for r in rows),failCount=0,skipCount=0,rows=rows,root=str(root),compilerSHA256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),commands=commands),indent=2)+'\n')
if __name__=='__main__':main()
