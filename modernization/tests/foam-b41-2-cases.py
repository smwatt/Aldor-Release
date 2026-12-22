# foam-b41-2-cases.py: B41.2 independent finite oracles and historical-case
# fixtures.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.2 independent finite oracles and historical-case fixtures."""
import csv
import json
import struct
from pathlib import Path


def bits(w,n):
    return f'(Bits{w} '+' '.join(map(str,(n&((1<<w)-1)).to_bytes(max(1,w//8),'little')))+')'


def literal(tag,n):
    if tag.startswith('Bits'):return bits(int(tag[4:]),n)
    return f'({tag} {float(n) if tag in ("SFlo","DFlo") else n})'


def unit(expr,tags):
    multi=len(tags)>1
    def initial(t):return '(Nil)' if t in ('Ptr','Arr','Rec','Clos','Env','Prog','Arb') else literal(t,0)
    fields=' '.join(f'(Decl {t} "r{i}" -1 4)'for i,t in enumerate(tags))
    glo=' '.join(f'(GDecl {t} "answer{i}" -1 4 0 Foam)'for i,t in enumerate(tags))
    defs=' '.join(f'(Def (Glo {i+1}) {initial(t)})'for i,t in enumerate(tags))
    lhs='(Values '+' '.join(f'(Glo {i+1})'for i in range(len(tags)))+')'if multi else '(Glo 1)'
    rhs=f'(MFmt 5 {expr})'if multi else expr
    fmt=f'(DDecl Multis {fields})'if multi else ''
    return f'''(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) {glo})
      (DDecl Consts (Decl Prog "smoke" -1 4)) (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {fmt})
      (DDef (Def (Const 0) (Prog 0 0 NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
      (Seq (Set {lhs} {rhs}) (Return (Values)))))
      (Def (Glo 0) (Clos (Env 0) (Const 0))) {defs}))'''


def historical(src):
    # Frozen Phase A signatures, cross-checked with the current live metadata by
    # the companion coverage driver. This is test input data, not a registry.
    census=src.parent/'dev/notes/04-values-ownership-and-optimization/build41-phase-a-census/legacy-operations.tsv'
    rows={row['name']:row for row in csv.DictReader(census.open(),delimiter='\t')}
    import re
    text=(src/'aldor/src/of_cfold.cpp').read_text();text=re.sub(r'/\*.*?\*/','',text,flags=re.S)
    body=text[text.index('switch (tag)'):text.index('if (foam != bcall)')]
    matches=list(re.finditer(r'case FOAM_BVal_(\w+):',body))
    for i,m in enumerate(matches):
        name=m[1]
        if name.startswith('Type'):continue
        segment=body[m.end():matches[i+1].start() if i+1<len(matches) else len(body)]
        active='foam ='in segment or name=='RawRepSize'
        sig=json.loads(rows[name]['signature']);args=[]
        for j,slot in enumerate(sig['arguments']):
            t=slot['carrier']
            val={'Char':65+j,'Bool':1,'SInt':5 if j==0 else 2,'HInt':3,'Byte':3,'BInt':13 if j==0 else 5,
                 'SFlo':2.0 if j==0 else 4.0 if j==1 else 1.0,'DFlo':2.0 if j==0 else 4.0 if j==1 else 1.0}.get(t,0)
            args.append('(Arr Char 49 50 51 0)'if t=='Arr'else '(Ptr (Glo 1))'if t=='Ptr'else literal(t,val))
        if name in ('SIntPlusMod','SIntMinusMod','SIntTimesMod'):args=['(SInt 2)','(SInt 1)','(SInt 7)']
        if name=='RawRepSize':args=['(BCall TypeChar)']
        tags=[r['carrier']for r in sig['results']]
        context=name in ('CharIsDigit','CharIsLetter','CharLower','CharUpper','ArrToSFlo','ArrToDFlo','ArrToSInt','ArrToBInt')
        expected=None
        # Numerical expectations are independent Python operations; never copied
        # from the reference folder's observed answer.
        if name=='BoolFalse':expected=[['Bool',0]]
        elif name=='BoolTrue':expected=[['Bool',1]]
        elif name.startswith('Bool'):expected=[['Bool',{'Not':0,'And':1,'Or':1,'EQ':1,'NE':0}[name[4:]]]]
        elif name in ('CharSpace','CharNewline','CharTab'):expected=[['Char',{'CharSpace':32,'CharNewline':10,'CharTab':9}[name]]]
        elif name in ('CharEQ','CharNE','CharLT','CharLE'):expected=[['Bool',int({'CharEQ':False,'CharNE':True,'CharLT':True,'CharLE':True}[name])]]
        elif name=='CharOrd':expected=[['SInt',65]]
        elif name=='CharNum':expected=[['Char',5]]
        elif name.endswith(('0','1')) and name[:-1]in ('SInt','BInt','HInt','Byte','SFlo','DFlo'):
            expected=[[name[:-1],int(name[-1])]]
        elif name.startswith(('SFlo','DFlo')) and active:
            prefix=name[:4];op=name[4:]
            answers={'IsZero':0,'IsNeg':0,'IsPos':1,'EQ':0,'NE':1,'LT':1,'LE':1,
                     'Negate':-2.0,'Plus':6.0,'Minus':-2.0,'Times':8.0,'TimesPlus':9.0,'Divide':0.5}
            if op in answers:expected=[['Bool'if op.startswith('Is')or op in('EQ','NE','LT','LE')else prefix,answers[op]]]
        elif name.startswith(('SInt','BInt')) and active:
            prefix=name[:4];op=name[4:];a,b=(5,2)if prefix=='SInt'else(13,5)
            answers={'IsZero':0,'IsNeg':0,'IsPos':1,'IsEven':int(a%2==0),'IsOdd':int(a%2!=0),'EQ':0,'NE':1,'LT':0,'LE':0,
                     'Negate':-a,'Prev':a-1,'Next':a+1,'Plus':a+b,'Minus':a-b,'Times':a*b,'TimesPlus':a*b+(2 if prefix=='SInt'else 5),
                     'Quo':a//b,'Rem':a%b,'Mod':a%b,'ShiftUp':a*(1<<2),'ShiftDn':a//(1<<2),'And':a&b,'Or':a|b,'XOr':a^b,
                     'PlusMod':3,'MinusMod':1,'TimesMod':2,'Length':a.bit_length()}
            if op in answers:expected=[['Bool'if op.startswith('Is')or op in('EQ','NE','LT','LE')else 'SInt'if op=='Length'else prefix,answers[op]]]
        elif name=='AldorHash32Combine':
            v=((5^2)*16777619)&0xffffffff;expected=[['SInt',v-(1<<32)if v>>31 else v]]
        elif name=='PtrNil':expected=[['Nil',0]]
        elif name in ('PtrIsNil','PtrEQ','PtrNE'):expected=None
        want=active and not context and name!='RawRepSize' and name not in ('PtrIsNil','PtrEQ','PtrNE')
        if name in ('SFloMin','DFloMin'):
            want=True;expected=[[name[:4],float.fromhex('0x1p-126'if name.startswith('SFlo')else'0x1p-1022')]]
        if name=='SIntNot':want=True;expected=[['SInt',-6]]
        # Build42.3 deliberately enabled proved exact compatibility literals
        # in both folders. Keep dynamic/malformed/inexact cases conservative.
        if name in ('ArrToSFlo','ArrToDFlo','ArrToSInt','ArrToBInt'):
            context=False;want=True
            expected=[[tags[0],123.0 if tags[0] in ('SFlo','DFlo') else 123]]
        yield dict(name='historical-'+name,operation=name,expr='(BCall '+name+(' '+' '.join(args)if args else '')+')',tags=tags,
                   want_fold=want,expected=expected,historical_active=active,context_refusal=context,
                   source='of_cfold.cpp '+name)


def modern():
    def case(name,expr,tags,expected=None,want=True,old=True):
        return dict(name=name,expr=expr,tags=tags,expected=expected,want_fold=want,run_old=old)
    for w in (1,2,4):
        mask=(1<<w)-1
        for a in range(1<<w):
            for b in range(1<<w):
                for op,n in [('And',a&b),('Or',a|b),('Xor',a^b),('EQ',int(a==b)),('NE',int(a!=b))]:
                    t='Bits1'if op in('EQ','NE')else f'Bits{w}'
                    yield case(f'bits{w}-{op}-{a}-{b}',f'(BCall Bits{w}_{op} {bits(w,a)} {bits(w,b)})',[t],[[t,n]])
    for w in (16,32,64,128):
        mask=(1<<w)-1;sgn=1<<(w-1);tag=f'Bits{w}'
        for op,expect,tags in [('Add',0,[tag]),('AddSat',mask,[tag]),('AddChk',[(tag,0),('Bits1',0)],[tag,'Bits1'])]:
            yield case(f'nat{w}-{op}',f'(BCall Nat{w}_{op} {bits(w,mask)} {bits(w,1)})',tags,[list(x)for x in expect]if isinstance(expect,list)else[[tag,expect]])
        yield case(f'int{w}-signed-lt',f'(BCall Int{w}_LT {bits(w,sgn)} {bits(w,0)})',['Bits1'],[['Bits1',1]])
        yield case(f'nat{w}-unsigned-lt',f'(BCall Nat{w}_LT {bits(w,sgn)} {bits(w,0)})',['Bits1'],[['Bits1',0]])
        yield case(f'int{w}-div-values',f'(BCall Int{w}_Div {bits(w,13)} {bits(w,5)})',[tag,tag],[[tag,2],[tag,3]])
        yield case(f'int{w}-zero-divisor',f'(BCall Int{w}_Quo {bits(w,13)} {bits(w,0)})',[tag],want=False)
        yield case(f'int{w}-min-overflow',f'(BCall Int{w}_Quo {bits(w,sgn)} {bits(w,mask)})',[tag],want=False)
    for a,b in [(65,65),(66,65),(0,255),(255,0),(0,0),(255,255)]:
        for op,result in [('EQ',a==b),('NE',a!=b),('LT',a<b),('LE',a<=b)]:
            yield case(f'char-{op}-{a}-{b}',f'(BCall Char{op} (Char {a}) (Char {b}))',['Bool'],[['Bool',int(result)]])
    yield case('negative-odd','(BCall SIntIsOdd (SInt -3))',['Bool'],[['Bool',1]])
    yield case('unsafe-legacy-overflow','(BCall SIntPlus (SInt 9223372036854775807) (SInt 1))',['SInt'],want=False,old=False)
    yield case('unsafe-legacy-divzero','(BCall SIntQuo (SInt 13) (SInt 0))',['SInt'],want=False,old=False)
    yield case('unsafe-legacy-shift','(BCall SIntShiftUp (SInt -1) (SInt 2))',['SInt'],want=False,old=False)
    yield case('noncanonical-bool','(BCall BoolEQ (Bool 2) (Bool 2))',['Bool'],want=False)
    yield case('cast-identity','(Cast SInt (SInt 7))',['SInt'],[['SInt',7]])
    yield case('cast-safe-narrow-roundtrip','(Cast SInt (Cast HInt (SInt 7)))',['SInt'],[['SInt',7]])
    yield case('cast-unsafe-narrow-roundtrip','(Cast SInt (Cast HInt (SInt 65537)))',['SInt'],want=False)
    yield case('cast-SInt-to-wide-Bits','(Cast Bits128 (SInt -1))',['Bits128'],[['Bits128',(1<<64)-1]])
    yield case('cast-HInt-to-Bits','(Cast Bits32 (HInt -1))',['Bits32'],[['Bits32',65535]])
    yield case('cast-Bits128-to-HInt-refusal',f'(Cast HInt {bits(128,(1<<128)-1)})',['HInt'],want=False)
    yield case('cast-byte-range','(Cast Byte (SInt 255))',['Byte'],[['Byte',255]])
    yield case('cast-byte-out-of-range','(Cast Byte (SInt 256))',['Byte'],want=False)
    yield case('cast-bits-truth',f'(Cast Bool {bits(128,1<<127)})',['Bool'],[['Bool',1]])
    yield case('cast-bool-bits','(Cast Bits4 (Bool 1))',['Bits4'],[['Bits4',1]])
    yield case('cast-canonical-SInt-bool','(Cast Bool (SInt 1))',['Bool'],[['Bool',1]])
    yield case('cast-noncanonical-SInt-bool','(Cast Bool (SInt 2))',['Bool'],want=False)
    yield case('nested-modern',f'(BCall Int32_Mul (BCall Int32_Add {bits(32,2)} {bits(32,3)}) {bits(32,7)})',['Bits32'],[['Bits32',35]])
    for n in (0,1):
        yield case(f'bool-convert-{n}',f'(Cast Bool {bits(1,n)})',['Bool'],[['Bool',n]])
        yield case(f'nested-bool-{n}',f'(BCall BoolNot (Cast Bool (BCall Int32_EQ {bits(32,5)} {bits(32,5 if n else 6)})))',['Bool'],[['Bool',1-n]])
    for width in (1,2,4,8,16,32,64):
        value=(1<<width)-1
        yield case(f'extend-{width}',f'(BCall Convert128_SignExtend{width} {bits(width,value)})',['Bits128'],[['Bits128',(1<<128)-1]])
    yield case('chain-addstep',f'(BCall Chain64_AddStep {bits(64,1)} {bits(64,(1<<64)-1)} {bits(64,2)})',['Bits64','Bits64'],[['Bits64',2],['Bits64',1]])
    quotient,remainder=divmod((1<<64)+7,3)
    yield case('chain-div-three',f'(BCall Chain64_DivLoHI {bits(64,7)} {bits(64,1)} {bits(64,3)})',['Bits64','Bits64','Bits64'],[['Bits64',quotient],['Bits64',0],['Bits64',remainder]])
    yield case('chain-muladd-four',f'(BCall Chain64_MulAdd {bits(64,1)} {bits(64,7)} {bits(64,3)} {bits(64,2)})',['Bits64','Bits64'],[['Bits64',14],['Bits64',0]])
    yield case('truncate',f'(BCall Bits128_Trunc4 {bits(128,(1<<127)+23)})',['Bits4'],[['Bits4',7]])
    for name,result in [('Min',float.fromhex('0x1p-1022')),('Plus',6.0),('Times',8.0),('Divide',0.5),('Negate',-2.0)]:
        args=''if name=='Min'else'(DFlo 2.0)'if name=='Negate'else'(DFlo 2.0) (DFlo 4.0)'
        yield case('float-legacy-'+name,f'(BCall DFlo{name} {args})',['DFlo'],[['DFlo',result]])
    for w,t,one,two,three in [(16,'Bits16',0x3c00,0x4000,0x4200),(32,'SFlo',1.0,2.0,3.0),(64,'DFlo',1.0,2.0,3.0),(128,'Bits128',0x3fff<<112,0x4000<<112,0x40008000000000000000000000000000)]:
        yield case(f'flo{w}-add',f'(BCall Flo{w}_Add {literal(t,one)} {literal(t,two)})',[t],[[t,three]])
    yield case('float-min-signed-zero','(BCall Flo64_Min (DFlo 0.0) (BCall Flo64_Neg (DFlo 0.0)))',['DFlo'],[['DFlo',-0.0]])
    yield case('float-classify-subnormal','(BCall Flo64_Classify (DFlo 4.9406564584124654e-324))',['SInt'],[['SInt',1]])
    yield case('float-sqrt-exact','(BCall Flo64_Sqrt (DFlo 2.25))',['DFlo'],[['DFlo',1.5]])
    yield case('float-sqrt-inexact','(BCall Flo64_Sqrt (DFlo 2.0))',['DFlo'],want=False)
    yield case('float16-next',f'(BCall Flo16_Next {bits(16,0x3c00)})',['Bits16'],[['Bits16',0x3c01]])
    yield case('float-inexact','(BCall Flo64_Div (DFlo 1.0) (DFlo 10.0))',['DFlo'],want=False)
    yield case('float-invalid','(BCall Flo64_Div (DFlo 0.0) (DFlo 0.0))',['DFlo'],want=False)
    yield case('null-equality','(BCall PtrEQ (Nil) (Nil))',['Bool'],[['Bool',1]],old=False)
    yield case('null-isnil','(BCall PtrIsNil (BCall PtrNil))',['Bool'],[['Bool',1]],old=False)
    yield case('float-unknown','(BCall DFloDivide (Glo 1) (Glo 1))',['DFlo'],want=False,old=False)
    payload=0x7ff8000012345678
    yield case('native-nan-encoding-refusal',f'(BCall Bits64_BitcastFlo64 {bits(64,payload)})',['DFlo'],want=False)
    yield case('native-inf-encoding-refusal',f'(BCall Bits64_BitcastFlo64 {bits(64,0x7ff0000000000000)})',['DFlo'],want=False)
    yield case('fused-exact','(BCall Flo64_MulAdd (DFlo 1.0000000074505806) (DFlo 0.9999999925494194) (DFlo -1.0))',['DFlo'],[['DFlo',-2.0**-54]])
    yield case('unfused-inexact','(BCall Flo64_Add (BCall Flo64_Mul (DFlo 1.0000000074505806) (DFlo 0.9999999925494194)) (DFlo -1.0))',['DFlo'],want=False)
    yield case('negative-zero',f'(BCall Flo64_Neg (DFlo 0.0))',['DFlo'],[['DFlo',-0.0]])
    yield case('subnormal-add',f'(BCall Flo64_Add (DFlo 4.9406564584124654e-324) (DFlo 4.9406564584124654e-324))',['DFlo'],[['DFlo',float.fromhex('0x0.0000000000002p-1022')]])
    yield case('narrow-direct',f'(BCall Flo64ToFlo16 (DFlo 1.0004882812500002))',['Bits16'],[['Bits16',0x3c01]])
    yield case('int-to-float',f'(BCall Int64ToFlo32 {bits(64,16777217)})',['SFlo'],[['SFlo',16777216.0]])
    yield case('checked-conversion','(BCall Flo64ToInt32Chk (DFlo 2147483648.0))',['Bits32','Bits1'],[['Bits32',0],['Bits1',0]])
    yield case('conversion-invalid','(BCall Flo64ToInt32 (DFlo 2147483648.0))',['Bits32'],want=False)


def batch(cases):
    """Same independent assertions in one unit; no process per operand pair."""
    declarations=[];definitions=[];statements=[]
    for i,c in enumerate(cases,1):
        assert len(c['tags'])==1
        tag=c['tags'][0];declarations.append(f'(GDecl {tag} "case{i}" -1 4 0 Foam)')
        definitions.append(f'(Def (Glo {i}) {literal(tag,0)})')
        statements.append(f'(Set (Glo {i}) {c["expr"]})')
    return f'''(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) {' '.join(declarations)})
      (DDecl Consts (Decl Prog "smoke" -1 4)) (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
      (DDef (Def (Const 0) (Prog 0 0 NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
      (Seq {' '.join(statements)} (Return (Values))))) (Def (Glo 0) (Clos (Env 0) (Const 0))) {' '.join(definitions)}))'''



def float_oracle_cases(oracle):
    from fractions import Fraction
    import random
    rng=random.Random(412)
    for i in range(48):
        a=Fraction(rng.randrange(-10000,10000) or 1,1<<rng.randrange(0,12))
        b=Fraction(rng.randrange(1,10000),1<<rng.randrange(0,12))
        op=['Add','Sub','Mul','Div'][i%4]
        exact={'Add':lambda:a+b,'Sub':lambda:a-b,'Mul':lambda:a*b,'Div':lambda:a/b}[op]()
        raw=oracle.encode(exact);eligible=exact!=0 and oracle.value(raw)==exact
        yield dict(name=f'fraction128-{op}-{i}',expr=f'(BCall Flo128_{op} {bits(128,oracle.encode(a))} {bits(128,oracle.encode(b))})',
                   tags=['Bits128'],expected=[['Bits128',raw]] if eligible else None,want_fold=eligible,run_old=True,
                   oracle='independent exact Fraction; fixed seed412')


def numeric_fixture(base):
    # Echo procedures prevent constant propagation from bypassing actual carrier
    # transport; values produced by the folder must execute across call boundaries.
    tags=['Bits16','SFlo','DFlo','Bits128','BInt','DFlo','Bits32','Bits1','Bits64','Bits64','Bits64','DFlo','DFlo']
    declarations=' '.join(f'(Decl {t} "v{i}" -1 4)'for i,t in enumerate(tags))
    echo_tags=['Bits16','SFlo','DFlo','Bits128','BInt']
    funcs=[base.echo(t)for t in echo_tags]
    values=[f'(BCall Int16_Add {bits(16,32767)} {bits(16,1)})','(BCall Flo32_Add (SFlo 1.5) (SFlo 2.25))',
            '(BCall Flo64_Div (DFlo 3.0) (DFlo 2.0))',f'(BCall Flo128_Add {bits(128,0x3fff<<112)} {bits(128,0x4000<<112)})',
            '(BCall BIntTimes (BInt 10000000000000000000) (BInt 123456789))']
    statements=[f'(Set (Loc {i}) (OCall {t} (Const {i+1}) (Env 0) {expr}))'for i,(t,expr)in enumerate(zip(echo_tags,values))]
    statements+=['(Set (Loc 5) (OCall DFlo (Const 3) (Env 0) (BCall Flo64_Neg (DFlo 0.0))))']
    checked='''(Prog 0 0 NOp 5 256 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
      (Seq (Return (BCall Flo64ToInt32Chk (DFlo 13.0)))))'''
    chain=f'''(Prog 0 0 NOp 6 256 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
      (Seq (Return (BCall Chain64_DivLoHI {bits(64,7)} {bits(64,1)} {bits(64,3)}))))'''
    funcs += [checked,chain]
    statements += ['(Set (Values (Loc 6) (Loc 7)) (MFmt 5 (OCall NOp (Const 6) (Env 0))))',
                   '(Set (Values (Loc 8) (Loc 9) (Loc 10)) (MFmt 6 (OCall NOp (Const 7) (Env 0))))',
                   '(Set (Loc 11) (OCall DFlo (Const 3) (Env 0) (BCall Flo64_MulAdd (DFlo 1.0000000074505806) (DFlo 0.9999999925494194) (DFlo -1.0))))',
                   '(Set (Loc 12) (OCall DFlo (Const 3) (Env 0) (BCall Flo64_Add (BCall Flo64_Mul (DFlo 1.0000000074505806) (DFlo 0.9999999925494194)) (DFlo -1.0))))']
    q,r=divmod((1<<64)+7,3)
    def eq(w,e,n):return f'(Cast Bool (BCall Bits{w}_EQ {e} {bits(w,n)}))'
    checks=[eq(16,'(Loc 0)',32768),eq(32,'(BCall Flo32_BitcastBits32 (Loc 1))',0x40700000),
            eq(64,'(BCall Flo64_BitcastBits64 (Loc 2))',0x3ff8000000000000),eq(128,'(Loc 3)',0x40008000000000000000000000000000),
            '(BCall BIntEQ (Loc 4) (BInt 1234567890000000000000000000))',eq(64,'(BCall Flo64_BitcastBits64 (Loc 5))',1<<63),
            eq(32,'(Loc 6)',13),eq(1,'(Loc 7)',1),eq(64,'(Loc 8)',q),eq(64,'(Loc 9)',0),eq(64,'(Loc 10)',r),
            eq(64,'(BCall Flo64_BitcastBits64 (Loc 11))',struct.unpack('<Q',struct.pack('<d',-2.0**-54))[0]),
            eq(64,'(BCall Flo64_BitcastBits64 (Loc 12))',0)]
    formats=['(DDecl Multis (Decl Bits32 "value" -1 4) (Decl Bits1 "valid" -1 4))',
             '(DDecl Multis (Decl Bits64 "lo" -1 4) (Decl Bits64 "hi" -1 4) (Decl Bits64 "rem" -1 4))']
    return base.unit(statements,checks,declarations,funcs,formats),len(checks)
