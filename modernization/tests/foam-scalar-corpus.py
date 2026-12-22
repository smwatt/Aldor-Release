#!/usr/bin/env python3
# foam-scalar-corpus.py: Common executable scalar corpus from the live
# registry; independent oracles.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Common executable scalar corpus from the live registry; independent oracles."""
import importlib.util,json,math,random,struct
from fractions import Fraction
from pathlib import Path
import scalar_annotations as annotations

_spec=importlib.util.spec_from_file_location('native_scalar_oracles',Path(__file__).with_name('foamc-selector-regression.py'))
_native=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_native)
bits=_native.bits

def ieee_bits(value,width,mode=1,saturate=False):
    """Round an exact rational once to IEEE nearest/even, including subnormals."""
    value=Fraction(value);sign=int(value<0);x=abs(value)
    p,eb={16:(11,5),32:(24,8),64:(53,11),128:(113,15)}[width]
    if not x:return sign<<(width-1)
    emin=2-(1<<(eb-1));emax=(1<<(eb-1))-1
    e=x.numerator.bit_length()-x.denominator.bit_length()
    if x < Fraction(2)**e:e-=1
    scale=max(e,emin)-(p-1);y=x/Fraction(2)**scale
    q,r=divmod(y.numerator,y.denominator)
    inc=(mode==1 and (2*r>y.denominator or (2*r==y.denominator and q&1))) or (mode==2 and not sign and r) or (mode==3 and sign and r)
    q+=bool(inc)
    if q>=1<<p:q>>=1;e+=1
    if e>emax:
        to_inf=mode==1 or (mode==2 and not sign) or (mode==3 and sign)
        if saturate or not to_inf:return (sign<<(width-1))|(((1<<eb)-2)<<(p-1))|((1<<(p-1))-1)
        return sign<<(width-1)|((1<<eb)-1)<<(p-1)
    if q<1<<(p-1):return sign<<(width-1)|q
    return sign<<(width-1)|((max(e,emin)-emin+1)<<(p-1))|(q- (1<<(p-1)))

def float_value(word,w):return struct.unpack('<f' if w==32 else '<d',word.to_bytes(w//8,'little'))[0]
def float_literal(x,w):
    word=int.from_bytes(struct.pack('<f' if w==32 else '<d',x),'little')
    return f'(Cast {"SFlo" if w==32 else "DFlo"} {bits(w,word)})'

def float_oracle(name,a,w):
    if name not in ('Cmp','EQ','NE','LT','LE','GT','GE','Neg','Abs','Sqrt','Add','Sub','Mul','Div','MulAdd'):
        raise ValueError('unknown floating oracle: '+name)
    x=a[0];y=a[1] if len(a)>1 else 0.0
    if name=='Cmp':return (0 if math.isnan(x) or math.isnan(y) else 1 if x>y else -1 if x<y else 0) & ((1<<64)-1)
    if name in ('EQ','NE','LT','LE','GT','GE'):
        return int({'EQ':x==y,'NE':x!=y,'LT':x<y,'LE':x<=y,'GT':x>y,'GE':x>=y}[name])
    if any(math.isnan(v) for v in a):return 'NaN'
    sign=lambda v:math.copysign(1.0,v)<0
    inf=lambda negative:((int(negative)<<(w-1))|(((1<<(8 if w==32 else 11))-1)<<(23 if w==32 else 52)))
    if name in ('Neg','Abs'):
        word=int.from_bytes(struct.pack('<f' if w==32 else '<d',x),'little')
        return word^(1<<(w-1)) if name=='Neg' else word&((1<<(w-1))-1)
    if name=='Sqrt':
        if x<0:return 'NaN'
        if math.isinf(x):return inf(False)
        if x==0:return int(sign(x))<<(w-1)
        # Corpus square roots are exact squares, with an independently checked root.
        fraction=Fraction(x);num=math.isqrt(fraction.numerator);den=math.isqrt(fraction.denominator)
        assert num*num==fraction.numerator and den*den==fraction.denominator
        return ieee_bits(Fraction(num,den),w)
    if name=='Div' and y==0:return 'NaN' if x==0 else inf(sign(x)!=sign(y))
    if math.isinf(x) or math.isinf(y):
        if name in ('Add','Sub'):
            sy=sign(y) ^ (name=='Sub')
            if math.isinf(x) and math.isinf(y) and sign(x)!=sy:return 'NaN'
            return inf(sign(x) if math.isinf(x) else sy)
        if name in ('Mul','MulAdd'):
            if x==0 or y==0:return 'NaN'
            return inf(sign(x)!=sign(y))
        if name=='Div':
            if math.isinf(x) and math.isinf(y):return 'NaN'
            return inf(sign(x)!=sign(y)) if math.isinf(x) else int(sign(x)!=sign(y))<<(w-1)
    z={'Add':lambda:Fraction(x)+Fraction(y),'Sub':lambda:Fraction(x)-Fraction(y),
       'Mul':lambda:Fraction(x)*Fraction(y),'Div':lambda:Fraction(x)/Fraction(y),
       'MulAdd':lambda:Fraction(x)*Fraction(y)+Fraction(a[2])}[name]()
    if z==0:
        negative=(name in ('Mul','Div') and sign(x)!=sign(y)) or (name=='Add' and sign(x) and sign(y)) or (name=='Sub' and sign(x) and not sign(y))
        return int(negative)<<(w-1)
    return ieee_bits(z,w)

def unit(body,locals='',formats=''):
    return _native.unit(body,locals,formats)

def generate(rows,out,catalog=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);groups={};parts={};cases=[];rng=random.Random(3803)
    catalog={int(row['selector']):row for row in (catalog if catalog is not None else rows)}
    for row in rows:
        if row['namespace']!='scalar' or row['backends']['C99']!='implemented':continue
        # Flo16 and Flo128 use exact bit-interchange carriers and dedicated
        # exact bit-pattern fixtures in foam-hosted-scalar-regression.
        if row['family']==4 and row['width'] in (16,128):continue
        # Equal-width raw Float/Bits reinterpretations have a dedicated exact
        # encoding matrix in foam-hosted-scalar-regression.
        if row['family']==4 and (row['selector']&63) in (55,56):continue
        # Zero-argument typed constants are tested as boundary values by the
        # dedicated integer-constant fixture in foam-hosted-scalar-regression.
        if not row['arguments']:continue
        base=annotations.mathematical(row,catalog)
        f,w,m=base['family'],base['width'],base['mode'];name=_native.opname(base)
        # Cross-format conversions use source width to choose the FOAM input
        # carrier and are covered by the exact interchange conversion fixture.
        if f==4 and (row['selector']&63) in (51,52,53,54):continue
        carry=f==1 and name in ('AddCarry','SubBorrow')
        checked=m==2 and name.endswith('Chk')
        if checked:name=name[:-3]
        if checked:
            # Approved result order is (destination value, validity flag).
            result_width=row['results'][0]['width']
            assert [slot['carrier'] for slot in row['results']]==[f'Bits{result_width}','Bits1'], (row['name'],row['results'])
        if name.endswith('Sat') and m==1:name=name[:-3]
        if name.endswith('Rnd') and m==3:name=name[:-3]
        aw=row['arguments'][0]['width'] if f==8 else w//2 if f==1 and name=='Concat' else w;mask=(1<<aw)-1
        if f==8 and name.startswith(('Trunc','Int','Nat')):
            selector=row['selector'];op=selector&63
            if 18<=op<=25:aw=1<<(op-18)
            elif 26<=op<=49:aw=1<<((op-26)%8)
            mask=(1<<aw)-1
        if checked and f in (2,3):
            sign=f==2;lo=-(1<<(w-1)) if sign else 0;hi=(1<<(w-1))-1 if sign else mask
            vec=[(0,0),(1,0),(hi,0),(lo if sign else 0,0),(hi,1),(lo if sign else 0,1),
                 (mask,1),(1,mask),(hi,hi),(lo if sign else 0,mask)]
            if sign:vec += [(lo,mask-1)]
            if name=='Sub':
                vec=[(0,0),(hi,0),(lo if sign else 0,0),(lo if sign else 0,1),(hi,hi),(1,0),(0,1),(mask,mask)]
                if sign:vec += [(hi,mask)]
            if name in ('Neg','Abs'):vec=[(0,0),(1,0),(mask,0),(1<<(w-1),0),((1<<(w-1))-1,0)]
            if name=='Mul':
                vec=[(0,0),(1,1),(hi,1),(hi,2),(mask,2),(255,257),(0x55555555555555555555555555555555,3),(mask,mask)]
                if sign:vec += [(lo,mask),(lo,1),(lo,0),(lo,2),((-100)&mask,200)]

            # Convert raw FOAM bit patterns to mathematical operands before calculating the oracle.

        elif checked and f==4:
            target_width=row['results'][0]['width']
            edge=float(1 << (target_width-1))
            vec=[(3.9,0),(-3.9,0),(-0.5,0),(-1.5,0),(0.0,0),(-0.0,0),
                 (float((1 << (target_width-1))-1),0),(math.nextafter(edge,-math.inf),0),
                 (edge,0),(-edge,0),(math.nextafter(-edge,math.inf),0),
                 (math.nextafter(-edge,-math.inf),0),
                 (float('inf'),0),(-float('inf'),0),(float('nan'),0)]
        elif carry:
            vec=[(c,a,b) for c in (0,1) for a,b in ((0,0),(mask,0),(0,mask),(mask,mask),(mask,1),(1,mask),(1<<(w-1),1<<(w-1)),(rng.getrandbits(w),rng.getrandbits(w)))]
        elif f==7:
            z=(1<<64)-1
            if name=='AddStep':vec=[(0,z,0),(1,z,0),(z,z,z),(2,z-1,0),(0,0,0)]
            elif name=='SubStep':vec=[(0,0,0),(1,0,1),(z,0,0),(z,z,0),(2,0,z)]
            elif name=='MulLoHI':vec=[(0,0),(1,z),(z,z),(1<<63,2),(0x123456789abcdef0,0xfedcba9876543210)]
            elif name in ('MulAdd','MulSub'):vec=[(0,0,0,0),(1,z,z,z),(z,z,z,z),(2,z-1,0xdeadbeef,0x12345678),(0xfeedfacecafebeef,7,0x987654321,0xabcdef0123456789)]
            elif name=='DivStep':vec=[(z,0,1),(z,1,2),(0,2,3),(0x123456789abcdef0,0x1234,0xfedcba9876543210)]
            elif name=='DivLoHI':vec=[(z,z,1),(0,0,z),(z,0,3),(0x123456789abcdef0,0xfedcba9876543210,0x1122334455667788)]
            elif name in ('ShLLoHI','ShRLoHI','SarLoHI'):vec=[(0,0,0),(1,0,1),(z,0,63),(0,1,64),(z,z,127),(0x123456789abcdef0,0xfedcba9876543210,128),(z,z,(1<<64)-1)]
            else:raise ValueError('unknown full-word chain oracle: '+name)
        elif f==1 and name in ('ShL','ShR','RotL','RotR'):
            shifts=(0,1,w-1,w,w+1,63,64,127,128,(1<<64)-1)
            vec=[(x,s) for x in (0,1,mask,1<<(w-1),mask^(1<<(w-1))) for s in shifts]
        elif f in (2,3) and name in ('Mul2n','Quo2n'):
            vec=[(x,s) for x in (0,1,mask,1<<(w-1),mask-1) for s in (0,1,w-1,w,w+1,64)]
        else: vec=[(0,1),(1,1),(mask,3),(1<<(aw-1),mask),(mask>>1,2),(rng.getrandbits(aw),rng.getrandbits(aw) or 1)]
        if f==2 and name not in ('Mul2n','Quo2n'):vec += [(1<<(aw-1),1),(mask>>1,mask),(mask>>1,1<<(aw-1))]
        if f==3 and name not in ('Mul2n','Quo2n'):vec += [(mask,mask),(0,mask),(mask,0)]
        if f==8:
            vec=[(0,1),(1,1),(mask,3),(1<<(aw-1),mask),(mask>>1,2)]
        if f==8 and (row['selector']&63)>=56:
            vec=[(x,s) for x in (0,1,(1<<aw)-1,1<<(aw-1),(1<<(aw-1))-1,(1<<min(aw,53))+1) for s in (range(4) if m==3 else (1,))]
        if f==4 and not checked:
            vec=[(4.,2.),(0.,1.),(-0.,-1.),(-4.,2.),(1.5,-2.),(float('inf'),2.),(-float('inf'),2.),(float('nan'),1.)]
            sub=float_value(1,w);normal=float_value(1<<(23 if w==32 else 52),w);largest=float_value(0x7f7fffff if w==32 else 0x7fefffffffffffff,w)
            vec += [(sub,sub),(normal,0.5),(largest,2.0),(largest,largest),(float('inf'),0.0),(float('inf'),float('inf')),(-0.0,-0.0)]
            if name=='Sqrt':vec=[(0.,0.),(-0.,0.),(4.,0.),(16.,0.),(-1.,0.),(float('inf'),0.),(float('nan'),0.),(normal,0.)]
            if name=='Div':vec += [(1.,0.),(-1.,0.),(0.,0.)]
            if (row['selector']&63)>=23:
                if (row['selector']&63)==23:
                    vec=[(0.0,s) for s in (range(4) if m==3 else (1,))]+[(-0.0,s) for s in (range(4) if m==3 else (1,))]
                    vec += [(1.0,s) for s in (range(4) if m==3 else (1,))]
                    vec += [(1.0+2.0**-24,s) for s in (range(4) if m==3 else (1,))]
                    vec += [(float('inf'),s) for s in (range(4) if m==3 else (1,))]
                    vec += [(-float('inf'),s) for s in (range(4) if m==3 else (1,))]
                else:
                    mode_values=range(4) if m==3 else (0,)
                    vals=[-3.9,-1.5,-0.5,0.0,0.5,1.5,3.9,32767.0,32768.0,-32768.0,-32769.0,
                          2147483648.0,-2147483648.0,2147483647.9,-2147483649.0,
                          float('inf'),-float('inf')]
                    vec=[(v,s) for v in vals for s in mode_values]
        if f==5:vec=[(0,1),(0xd7ff,0xe000),(0x10ffff,0x10fffe)]+([(0xd800,0),(0xdfff,0),(0x110000,0)] if name=='Valid' else [])
        part=(60 if f==2 else 61) if checked else ((row['selector']&63) if f==7 or carry else parts.get((f,w),0))
        if checked and f==4:
            part=61+(row['results'][0]['width'].bit_length()-5)
        if (f,w,part) in groups and groups[f,w,part]['labels']>=48:part+=1
        parts[f,w]=part
        stem=f'scalar-f{f}-w{w}'+(f'-part{part}' if part else '')
        group=groups.setdefault((f,w,part),dict(body=[],cases=[],labels=0,name=stem,checked=checked or carry,
                                                  result_slots=row['results'] if checked or carry else None))
        for vi,values in enumerate(vec):
            x,y=values[0],values[1]
            if f!=4:
                if f==7:
                    values=tuple(v&((1<<64)-1) for v in values);x,y=values[0],values[1]
                else:
                    x&=mask
                    if not (f==1 and name in ('ShL','ShR','RotL','RotR')):y&=mask
                    else:y&=(1<<64)-1
            if f in (2,3) and name in ('Div','Quo','Rem','Mod') and (y==0 or(f==2 and name!='Mod' and x==1<<(w-1) and y==mask)):continue
            argc=len(base['arguments'])
            if f==7 or carry:a=list(values[:argc])
            elif argc<=2:a=[x,y][:argc]
            elif f==4 and argc==3:a=[x,y,1.0]
            else:raise ValueError('unhandled mathematical signature: '+base['name'])
            if checked and f in (2,3):
                signed=f==2
                sx=_native.signed(x,w) if signed else x;sy=_native.signed(y,w) if signed else y
                exact=sx+sy if name=='Add' else sx-sy if name=='Sub' else sx*sy if name=='Mul' else (-sx if name=='Neg' else abs(sx))
                lo=-(1<<(w-1)) if signed else 0;hi=(1<<(w-1))-1 if signed else mask
                valid=lo<=exact<=hi
                expected=[(exact&mask) if valid else 0,int(valid)]
            elif checked and f==4:
                source_x=x
                valid=math.isfinite(source_x)
                rounded=math.trunc(source_x) if valid else 0
                target_width=row['results'][0]['width']
                valid=valid and -(1<<(target_width-1))<=rounded<=(1<<(target_width-1))-1
                expected=[(rounded&((1<<target_width)-1)) if valid else 0,int(valid)]
            elif f==1 and name in ('ShL','ShR','RotL','RotR'):
                if name=='ShL':expected=0 if y>=w else (x<<y)&mask
                elif name=='ShR':expected=0 if y>=w else x>>y
                else:
                    n=y%w
                    expected=((x<<n)|(x>>(w-n if n else w)))&mask if name=='RotL' else ((x>>n)|(x<<(w-n if n else w)))&mask
            elif f in (2,3) and name in ('Mul2n','Quo2n'):
                signed=lambda v: v-(1<<w) if f==2 and v&(1<<(w-1)) else v
                if y>=w: expected=0
                elif name=='Mul2n': expected=(x<<y)&mask
                else:
                    q=(abs(signed(x))>>y)*( -1 if signed(x)<0 else 1) if f==2 else x>>y
                    expected=q&mask
            elif f==7:
                B=1<<64;mask64=B-1;v=a[0]+(a[1]<<64)
                if name=='AddStep':z=a[0]+a[1]+a[2];expected=[z&mask64,z>>64]
                elif name=='SubStep':z=a[1]-a[2]-a[0];expected=[z&mask64,(-z+B-1)//B if z<0 else 0]
                elif name=='MulLoHI':z=a[0]*a[1];expected=[z&mask64,z>>64]
                elif name=='MulAdd':z=a[1]+a[2]*a[3]+a[0];expected=[z&mask64,z>>64]
                elif name=='MulSub':z=a[1]-a[2]*a[3]-a[0];expected=[z&mask64,(-z+B-1)//B if z<0 else 0]
                elif name=='DivStep':z=(a[1]<<64)|a[0];expected=[z//a[2],z%a[2]]
                elif name=='DivLoHI':z=(a[1]<<64)|a[0];q=z//a[2];expected=[q&mask64,q>>64,z%a[2]]
                elif name in ('ShLLoHI','ShRLoHI','SarLoHI'):
                    z=v if name=='ShLLoHI' else (v-(1<<128) if name=='SarLoHI' and v&(1<<127) else v)
                    q=a[2]
                    if name=='ShLLoHI':z=0 if q>=128 else z<<q
                    else:z=(z>>q) if q<128 else (-1 if name=='SarLoHI' and z<0 else 0)
                    z&=(1<<128)-1;expected=[z&mask64,z>>64]
                else:raise ValueError('unknown full-word chain oracle: '+name)
            elif f==4 and (row['selector']&63)>=23:
                op=row['selector']&63;modeval=a[1] if m==3 else (1 if op==23 else 0)
                sat=m==1
                fmt='<f' if w==32 else '<d'
                source_x=float_value(int.from_bytes(struct.pack(fmt,x),'little'),w)
                if op==23:
                    if math.isnan(source_x):continue
                    if math.isinf(source_x):expected=((1 if math.copysign(1,source_x)<0 else 0)<<31)|(0x7f7fffff if sat else 0x7f800000)
                    elif source_x==0.0:expected=(1 if math.copysign(1,source_x)<0 else 0)<<31
                    else:expected=ieee_bits(Fraction.from_float(source_x),32,modeval,sat)
                else:
                    if math.isnan(source_x):continue
                    target_width=(16,16,32,32,64,64,128,128)[op-24];signed=(op-24)%2==0
                    lo=-(1<<(target_width-1)) if signed else 0;hi=(1<<(target_width-1))-1 if signed else (1<<target_width)-1
                    if math.isinf(source_x):
                        if not sat:continue
                        rounded=lo if source_x<0 else hi
                    else:
                        ex=Fraction.from_float(source_x)
                        if modeval==0:rounded=(abs(ex.numerator)//ex.denominator)*(-1 if ex<0 else 1)
                        elif modeval==1:
                            ax=abs(ex);q,r=divmod(ax.numerator,ax.denominator);rounded=(q+int(2*r>ax.denominator or (2*r==ax.denominator and q&1)))*(-1 if ex<0 else 1)
                        elif modeval==2:rounded=-((-ex.numerator)//ex.denominator) if ex<0 else ex.numerator//ex.denominator+bool(ex.numerator%ex.denominator)
                        else:rounded=ex.numerator//ex.denominator
                    if rounded<lo or rounded>hi:
                        if not sat:continue
                        rounded=max(lo,min(hi,rounded))
                    expected=rounded&((1<<target_width)-1)
            elif f==4: expected=float_oracle(name,a,w)
            elif f==8 and name.endswith(('ToFlo32','ToFlo64')):
                is_signed=row['arguments'][0]['interpretation'].startswith('Int')
                exact_source=_native.signed(x,aw) if is_signed else x
                modeval=a[1] if m==3 else 1
                expected=ieee_bits(Fraction(exact_source),w,modeval,m==1)
            else: expected=_native.oracle(f,w,name,m,a)
            operands=annotations.operands(row,base,a)
            args=annotations.literals(row,operands,bits,float_literal)
            # Canonical BCall carries all registered signatures. The historical
            # ScalarOp reader has its original four-operand boundary and cannot
            # encode a mathematical ternary plus ChainId and position. Keep
            # legacy-node/AO acceptance in the dedicated compatibility controls.
            expr=f'(BCall {row["name"]} '+ ' '.join(args)+')'
            vals=expected if isinstance(expected,list) else [expected]
            if len(vals)>1:group['body'].append(f'(Set (Values '+' '.join(f'(Loc {i})' for i in range(len(vals)))+f') (MFmt {3+len(vals)} {expr}))')
            for ri,v in enumerate(vals):
                if v is None:continue
                e=f'(Loc {ri})' if len(vals)>1 else expr;label=group['labels'];group['labels']+=1
                slot=row['results'][ri]
                # FOAM SInt is the target word-sized IntW carrier. Registry
                # width zero means native word, not a zero-bit Bits value.
                rw=struct.calcsize('@l')*8 if slot['carrier']=='SInt' else slot['width']
                raw=f'(Cast Bits{rw} {e})' if slot['carrier'] in ('SFlo','DFlo') else f'(Cast Bits64 {e})' if slot['carrier']=='Word' else e
                group['body'] += [f'(Set (Glo 1) (SInt {label+1}))',f'(Set (Glo 2) (Cast Bits128 {raw}))']
                observed=f'(Cast Bits{rw} (Glo 2))'
                if slot['carrier'] in ('SFlo','DFlo'):
                    value=f'(Cast {slot["carrier"]} {observed})'
                    cond=f'(Cast Bool (BCall Flo{rw}_NE {value} {value}))' if v=='NaN' else f'(Cast Bool (BitsOp Bits1 4 {observed} {bits(rw,v)}))'
                elif slot['carrier']=='Word':cond=f'(BCall SIntEQ (Cast SInt {observed}) (SInt {_native.signed(v,64)}))'
                else:cond=f'(Cast Bool (BitsOp Bits1 4 {observed} {bits(rw,v)}))'
                group['body'] += [f'(If {cond} {label})',f'(BCall Halt (SInt {label+1}))',f'(Label {label})']
                case=dict(id=f'{row["selector"]:04x}/{vi}/{ri}',namespace='scalar',selector=row['selector'],name=row['name'],operands=args,mathematical_selector=base['selector'],mathematical_operands=a,annotation_operands=operands[len(a):],expected=str(v),result=ri,halt=label+1,fixture=stem,approximate=any(v=='approximate' for v in row['backends'].values()))
                group['cases'].append(case);cases.append(case)
        group['result_count']=len(row['results'])
    fixtures=[]
    for (f,w,part),g in groups.items():
        loc=' '.join(f'(Decl Bits{w} "chain{i}" -1 4)' for i in range(g.get('result_count',0))) if f==7 else (f'(Decl Bits{w} "q" -1 4) (Decl Bits{w} "r" -1 4)' if f in (2,3) else '')
        pair=f'(DDecl Multis (Decl Bits{w} "chain0" -1 4) (Decl Bits{w} "chain1" -1 4))'
        triple=pair+f' (DDecl Multis (Decl Bits{w} "chain0" -1 4) (Decl Bits{w} "chain1" -1 4) (Decl Bits{w} "chain2" -1 4))'
        fmt=(triple if g['result_count']==3 else pair) if f==7 else (f'(DDecl Multis (Decl Bits{w} "q" -1 4) (Decl Bits{w} "r" -1 4))' if f in (2,3) else '')
        if g.get('checked'):
            loc=' '.join(f'(Decl {slot["carrier"]} "checked{i}" -1 4)' for i,slot in enumerate(g['result_slots']))
            fmt='(DDecl Multis '+' '.join(f'(Decl {slot["carrier"]} "checked{i}" -1 4)' for i,slot in enumerate(g['result_slots']))+')'
        name=g['name']
        program=unit(g['body'],loc,fmt).replace('(GDecl Clos "smoke" -1 4 0 Init))','(GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "diagnosticCase" -1 4 0 Foam) (GDecl Bits128 "diagnosticObserved" -1 4 0 Foam))')
        program=program[:-2]+f' (Def (Glo 1) (SInt 0)) (Def (Glo 2) {bits(128,0)}))))'
        (out/(name+'.fm')).write_text(program);fixtures.append(dict(name=name,cases=g['cases'],kind='positive',diagnostics=True))
    for w in (32,64):
        if not any(r['name']==f'Flo{w}_MulAdd' for r in rows):continue
        if w==32:args=[1+2.0**-12,1+2.0**-12,2.0**-60];naive=0x3f801000
        else:args=[1+2.0**-27,1-2.0**-27,-1.0];naive=0
        row=next(r for r in rows if r['name']==f'Flo{w}_MulAdd');ft='SFlo' if w==32 else 'DFlo'
        exact=ieee_bits(Fraction(args[0])*Fraction(args[1])+Fraction(args[2]),w)
        literal_args=[float_literal(x,w) for x in args]
        body=[f'(Set (Glo 2) (BCall Flo{w}_MulAdd '+ ' '.join(literal_args)+'))',
              f'(If (Cast Bool (BitsOp Bits1 4 (Cast Bits{w} (Glo 2)) {bits(w,exact)})) 0)',
              f'(If (Cast Bool (BitsOp Bits1 4 (Cast Bits{w} (Glo 2)) {bits(w,naive)})) 1)',
              '(BCall Halt (SInt 74))','(Label 1)','(Set (Glo 1) (SInt 41))','(BCall Halt (SInt 73))','(Label 0)','(Set (Glo 1) (SInt 42))']
        program=unit(body).replace('(GDecl Clos "smoke" -1 4 0 Init))',f'(GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "answer" -1 4 0 Foam) (GDecl {ft} "observed" -1 4 0 Foam))')
        # Initial definitions are required independently of program assignment.
        program=program[:-2]+f' (Def (Glo 1) (SInt 0)) (Def (Glo 2) ({ft} 0.0))))'
        name=f'fma-counter-{w}';(out/(name+'.fm')).write_text(program)
        case=dict(id=f'{row["selector"]:04x}/fused-witness',namespace='scalar',selector=row['selector'],name=row['name'],operands=literal_args,expected=str(exact),known_naive=str(naive),fixture=name,approximate=any(v=='approximate' for v in row['backends'].values()))
        fixtures.append(dict(name=name,cases=[case],kind='fma-counter',width=w));cases.append(case)
        # Fused zero signs and infinities are checked as bit patterns; invalid
        # infinity cancellation is checked by NaN classification only.
        selector_row=next(r for r in rows if r['name']==f'Flo{w}_MulAdd')
        sign=1<<(w-1);inf=((1<<(8 if w==32 else 11))-1)<<(23 if w==32 else 52)
        vectors=[([-0.0,1.0,-0.0],sign),([0.0,1.0,-0.0],0),([-0.0,1.0,0.0],0),([0.0,-1.0,-0.0],sign),([float('inf'),2.0,0.0],inf),([-float('inf'),2.0,0.0],sign|inf),([float('inf'),1.0,-float('inf')],'NaN')]
        body=[];special_cases=[]
        for i,(args,expected_bits) in enumerate(vectors):
            expr=f'(BCall Flo{w}_MulAdd '+ ' '.join(float_literal(x,w) for x in args)+')'
            body.append(f'(Set (Glo 2) {expr})')
            if expected_bits=='NaN':
                observed=f'(Cast {ft} (Cast Bits{w} (Glo 2)))';cond=f'(Cast Bool (BCall Flo{w}_NE {observed} {observed}))'
            else:
                observed=f'(Cast Bits{w} (Glo 2))';cond=f'(Cast Bool (BitsOp Bits1 4 {observed} {bits(w,expected_bits)}))'
            label=i;body += [f'(If {cond} {label})',f'(BCall Halt (SInt {100+i}))',f'(Label {label})']
            special_cases.append(dict(id=f'{selector_row["selector"]:04x}/fused-edge-{i}',namespace='scalar',selector=selector_row['selector'],name=selector_row['name'],operands=[float_literal(x,w) for x in args],expected=str(expected_bits),fixture=f'fma-special-{w}',approximate=False))
        program=unit(body).replace('(GDecl Clos "smoke" -1 4 0 Init))',f'(GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "answer" -1 4 0 Foam) (GDecl {ft} "observed" -1 4 0 Foam))')
        program=program[:-2]+f' (Def (Glo 1) (SInt 0)) (Def (Glo 2) ({ft} 0.0))))'
        name=f'fma-special-{w}';(out/(name+'.fm')).write_text(program)
        fixtures.append(dict(name=name,cases=special_cases,kind='positive',width=w,assertions=len(special_cases)))
        cases.extend(special_cases)
    (out/'cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    return fixtures
