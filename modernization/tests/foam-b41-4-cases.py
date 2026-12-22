# foam-b41-4-cases.py: B41.4 semantic witnesses and independent structural
# expectations.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.4 semantic witnesses and independent structural expectations."""
import struct
import re

def bits(w,n):return f'(Bits{w} '+' '.join(map(str,(n&((1<<w)-1)).to_bytes(max(1,w//8),'little')))+')'
def literal(t,n):return bits(int(t[4:]),n)if t.startswith('Bits')else f'({t} {float(n)if t in ("SFlo","DFlo")else n})'
def unit(expr,tags,inputs=(),functions=(),extras=(),body=None,labels=0):
    output=[(t,f'answer{i}',literal(t,0))for i,t in enumerate(tags)]
    fields=output+list(inputs)+list(extras)
    glos=' '.join(f'(GDecl {t} "{name}" -1 4 0 Foam)'for t,name,value in fields)
    defs=' '.join(f'(Def (Glo {i}) {value})'for i,(t,name,value)in enumerate(fields,1))
    lhs='(Glo 1)'if len(tags)==1 else'(Values '+' '.join(f'(Glo {i})'for i in range(1,len(tags)+1))+')'
    multi=len(tags)>1;expr=f'(MFmt 5 {expr})'if multi else expr
    fmt='(DDecl Multis '+' '.join(f'(Decl {t} "r{i}" -1 4)'for i,t in enumerate(tags))+')'if multi else''
    code=body or f'(Set {lhs} {expr})'
    return f'''(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) {glos})
     (DDecl Consts (Decl Prog "smoke" -1 4) {' '.join(f'(Decl Prog "f{i}" -1 4)'for i in range(1,len(functions)+1))})
     (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {fmt})
     (DDef (Def (Const 0) (Prog 0 {labels} NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
      (Seq {code} (Return (Values))))) {' '.join(f'(Def (Const {i}) {f})'for i,f in enumerate(functions,1))}
      (Def (Glo 0) (Clos (Env 0) (Const 0))) {defs}))'''

def cases():
 def one(name,expr,expected,tag='SInt',value=7,inputs=None,tags=None,family='integer',reason='',**flags):
  tags=tags or[tag];inputs=inputs if inputs is not None else[(tag,'x',literal(tag,value))]
  return dict(name=name,expr=expr,expected=expected,tags=tags,inputs=inputs,family=family,reason=reason,text=unit(expr,tags,inputs),**flags)
 x='(Glo 2)'
 for prefix,tag in [('SInt','SInt'),('BInt','BInt')]:
  l=lambda n:literal(tag,n)
  for op,side,k,expect in [('Plus',0,0,x),('Plus',1,0,x),('Minus',1,0,x),('Times',0,1,x),('Times',1,1,x),('Times',0,0,l(0)),('Times',1,0,l(0)),('Minus',0,0,f'(BCall {prefix}Negate {x})'),('Plus',0,1,f'(BCall {prefix}Next {x})'),('Plus',1,1,f'(BCall {prefix}Next {x})'),('Minus',1,1,f'(BCall {prefix}Prev {x})')]:
   args=[x,x];args[side]=l(k);expr=f'(BCall {prefix}{op} '+' '.join(args)+')'
   yield one(f'{prefix}-{op}-{side}-{k}',expr,expect,tag)
  for op,result in [('Minus',0),('EQ',1),('NE',0),('LT',0),('LE',1)]:
   out=tag if op=='Minus'else'Bool';xidx=2;expr=f'(BCall {prefix}{op} (Glo {xidx}) (Glo {xidx}))'
   yield one(f'{prefix}-self-{op}',expr,literal(out,result),out,inputs=[(tag,'x',l(7))])
  for op in ('Gcd',):
   for side in (0,1):
    args=[x,x];args[side]=l(1);yield one(f'{prefix}-gcd-{side}',f'(BCall {prefix}{op} '+' '.join(args)+')',l(1),tag)
  for op,pred,negate in [('EQ','IsZero',False),('NE','IsZero',True),('LT','IsNeg',False),('LE','IsPos',True)]:
   expr=f'(BCall {prefix}{op} {x} {l(0)})';expected=f'(BCall {prefix}{pred} {x})';expected=f'(BCall BoolNot {expected})'if negate else expected
   yield one(f'{prefix}-compare-zero-{op}',expr,expected,'Bool',inputs=[(tag,'x',l(7))])
  for op,dual in [('EQ','NE'),('NE','EQ'),('LE','LT')]:
   args=[x,'(Glo 3)'];dargs=list(reversed(args))if op=='LE'else args
   yield one(f'{prefix}-not-{op}',f'(BCall BoolNot (BCall {prefix}{op} '+' '.join(args)+'))',f'(BCall {prefix}{dual} '+' '.join(dargs)+')','Bool',inputs=[(tag,'x',l(7)),(tag,'y',l(9))])
  for outer,inner in [('Negate','Negate'),('Next','Prev'),('Prev','Next')]:
   expr=f'(BCall {prefix}{outer} (BCall {prefix}{inner} {x}))'
   yield one(f'{prefix}-cancel-{outer}-{inner}',expr,x if tag=='BInt'else expr,tag,reason='unknown legacy signed boundary refuses'if tag=='SInt'else'')
  for side,op in [(0,'Plus'),(1,'Plus'),(1,'Minus')]:
   args=[x,'(Glo 3)'];args[side]=f'(BCall {prefix}Negate {args[side]})';expectArgs=['(Glo 3)',x]if side==0 else[x,'(Glo 3)'];expected=f'(BCall {prefix}{"Minus"if op=="Plus"else"Plus"} '+' '.join(expectArgs)+')';expr=f'(BCall {prefix}{op} '+' '.join(args)+')'
   yield one(f'{prefix}-negative-call-{op}-{side}',expr,expected if tag=='BInt'else expr,tag,inputs=[(tag,'x',l(7)),(tag,'y',l(9))],reason='legacy signed Neg may trap'if tag=='SInt'else'')
  for side,op in [(0,'Plus'),(1,'Plus'),(1,'Minus')]:
   args=[x,x];args[side]=l(-7);expected=f'(BCall {prefix}{"Minus"if op=="Plus"else"Plus"} {x} {l(7)})'
   yield one(f'{prefix}-negative-literal-{op}-{side}',f'(BCall {prefix}{op} '+' '.join(args)+')',expected,tag)
  expr=f'(BCall {prefix}Times {x} {l(8)})'
  yield one(f'{prefix}-power2',expr,f'(BCall BIntShiftUp {x} (SInt 3))'if tag=='BInt'else expr,tag,reason='unknown signed shift range')
 # Canonical and noncanonical logical data are deliberately distinguished.
 for raw in (0,1,2,-1):
  expr=f'(BCall BoolNot (BCall BoolNot {x}))'
  yield one(f'bool-not-foreign-{raw}',expr,expr,'Bool',value=raw,family='logical',reason='declaration is not canonical-value proof')
 for outer in ('BoolNot','BoolAnd','BoolOr'):
  inner=f'(BCall BoolEQ {x} (Bool 1))'
  expr=f'(BCall BoolNot (BCall BoolNot {inner}))'if outer=='BoolNot'else f'(BCall {outer} {inner} (Bool {1 if outer=="BoolAnd"else 0}))'
  yield one(f'bool-canonical-{outer}',expr,inner,'Bool',family='logical')
 for op in ('And','Or'):
  for side in (0,1):
   for n in (0,1):
    args=[x,x];args[side]=f'(Bool {n})';expr=f'(BCall Bool{op} '+' '.join(args)+')';absorbing=op=='And'and n==0
    yield one(f'bool-{op}-{side}-{n}',expr,f'(Bool {n})'if absorbing else expr,'Bool',value=2,family='logical')
 for w in (1,2,4,8,16,32,64,128):
  t=f'Bits{w}';l=lambda n:bits(w,n)
  for op,k,expected in [('And',-1,x),('Or',0,x),('Xor',0,x),('And',0,l(0)),('Or',-1,l(-1))]:
   for side in (0,1):
    args=[x,x];args[side]=l(k);yield one(f'{t}-{op}-{side}-{k}',f'(BCall {t}_{op} '+' '.join(args)+')',expected,t,family='logical')
  yield one(f'{t}-double-not',f'(BCall {t}_Not (BCall {t}_Not {x}))',x,t,family='logical')
  for family in ('Int','Nat'):
   if w<16:continue
   for mode in ('','Sat','Chk'):
    tags=[t,'Bits1']if mode=='Chk'else[t];v='(Glo 3)'if mode=='Chk'else x;inp=[(t,'x',l(7))]
    for op,k,expect in [('Add',0,v),('Sub',0,v),('Mul',1,v),('Mul',0,l(0))]:
     expr=f'(BCall {family}{w}_{op}{mode} {v} {l(k)})';expected=f'(Values {expect} (Bits1 1))'if mode=='Chk'else expect
     yield one(f'{family}{w}-{op}{mode}-{k}',expr,expected,t,inputs=inp,tags=tags)
   for op,result in [('Sub',0),('EQ',1),('NE',0),('LT',0),('LE',1),('GT',0),('GE',1)]:
    out=t if op=='Sub'else'Bits1';expr=f'(BCall {family}{w}_{op} {x} {x})'
    yield one(f'{family}{w}-self-{op}',expr,literal(out,result),out,inputs=[(t,'x',l(7))])
   expr=f'(BCall {family}{w}_Mul {x} {l(8)})';yield one(f'{family}{w}-power2',expr,f'(BCall Bits{w}_ShL {x} {bits(64,3)})',t)
 for w,tag,one_bits,zero_bits in [(16,'Bits16',0x3c00,0),(32,'SFlo',1.0,0.0),(64,'DFlo',1.0,0.0),(128,'Bits128',0x3fff<<112,0)]:
  l=lambda v:literal(tag,v)
  name=f'Flo{w}';inputs=[(tag,'x',l(one_bits))]
  for op in ('Div','Mul'):
   expr=f'(BCall {name}_{op} {x} {x})';yield one(f'{name}-{op}-unknown',expr,expr,tag,inputs=inputs,family='floating',reason='no finite/nonzero proof')
  # Integral producer with an explicitly total exact conversion: dynamic finite.
  if w in (32,64):
   legacy='SFlo'if w==32 else'DFlo';producer=f'(BCall SIntTo{legacy} {x})';inputs=[('SInt','x','(SInt 7)')]
   for op in ('Times','Divide'):
    expr=f'(BCall {legacy}{op} {producer} {l(one_bits)})';yield one(f'{legacy}-{op}-finite',expr,producer,tag,inputs=inputs,family='floating')
  # Unknown self-division, signed zero, infinities and NaNs must remain calls.
 for tag in ('SFlo','DFlo'):
  yield one(tag+'-strict-selfdiv',f'(BCall {tag}Divide {x} {x})',f'(BCall {tag}Divide {x} {x})',tag,family='floating')
  for op in ('Plus','Minus','Times','Divide'):
   expr=f'(BCall {tag}{op} {x} ({tag} 0.0))';yield one(f'{tag}-{op}-zero-unknown',expr,expr,tag,family='floating')
  for n in (2.0,-2.0,0.0,-0.0):
   expr=f'(BCall {tag}Times ({tag} {n}) ({tag} 0.0))';expected=f'({tag} {struct.unpack("d",struct.pack("d",n*0.0))[0]})'
   yield one(f'{tag}-zero-literal-{n}',expr,expected,tag,inputs=[],family='floating')
 for w in (1,2,4,8,16,32,64,128):
  t=f'Bits{w}'
  yield one(f'cast-identity-{t}',f'(Cast {t} {x})',x,t,family='conversion')
  for middle in (16,32,64,128):
   if middle==w:continue
   expr=f'(Cast {t} (Cast Bits{middle} {x}))';yield one(f'cast-roundtrip-{w}-{middle}',expr,x if middle>=w else expr,t,family='conversion')
 for t,initial in [('Word','(Cast Word (SInt 7))'),('Bool','(Bool 1)')]:
  yield one('cast-identity-'+t,f'(Cast {t} {x})',x,t,inputs=[(t,'x',initial)],family='conversion')
 for t,expr,expected in [('SInt','(BCall BIntToSInt (BInt 7))','(SInt 7)'),('SInt','(BCall BIntToSInt (BInt 0))','(SInt 0)'),('BInt','(BCall SIntToBInt (SInt -7))','(BInt -7)')]:
  yield one('bridge-'+expr.replace(' ','').replace('(','').replace(')',''),expr,expected,t,inputs=[],family='conversion')
 for t in ('SInt','Bits1','Bits2','Bits4','Bits128'):
  expr=f'(NonAssoc (NonAssoc {x}))';yield one('nonassoc-nested-'+t,expr,f'(NonAssoc {x})',t,family='structure')
  expr=f'(NonAssoc {literal(t,1)})';yield one('nonassoc-literal-'+t,expr,literal(t,1),t,family='structure')
 for tag in ('SInt','BInt'):
  for outer,inner in [('Negate','Negate'),('Next','Prev'),('Prev','Next')]:
   bounded=f'(BCall SIntAnd {x} (SInt 255))'if tag=='SInt'else x
   yield one(f'{tag}-cancel-bounded-{outer}-{inner}',f'(BCall {tag}{outer} (BCall {tag}{inner} {bounded}))',bounded,tag)
 bounded=f'(BCall SIntAnd {x} (SInt 255))'
 yield one('SInt-power2-bounded',f'(BCall SIntTimes {bounded} (SInt 8))',f'(BCall SIntShiftUp {bounded} (SInt 3))')
 for n in (0,1):
  yield one(f'bool-not-literal-{n}',f'(BCall BoolNot (Bool {n}))',f'(Bool {1-n})','Bool',inputs=[],family='logical')
 for name in ('False','True'):
  yield one('bool-nullary-'+name,f'(BCall Bool{name})',f'(Bool {int(name=="True")})','Bool',inputs=[],family='logical')
 for w in (1,2,4,8,16,32,64,128):
  t=f'Bits{w}';l=lambda n:bits(w,n)
  complement=f'(BCall {t}_Not {x})'
  for op,left,k,expected in [('AndNot',False,0,x),('AndNot',False,-1,l(0)),('AndNot',True,0,l(0)),('AndNot',True,-1,complement),
                            ('OrNot',False,-1,x),('OrNot',False,0,l(-1)),('OrNot',True,-1,l(-1)),('OrNot',True,0,complement),
                            ('Nand',False,0,l(-1)),('Nand',False,-1,complement),('Nor',False,0,complement),('Nor',False,-1,l(0)),
                            ('Xnor',False,0,complement),('Xnor',False,-1,x),('Xor',False,-1,complement)]:
   args=[l(k),x]if left else[x,l(k)];yield one(f'{t}-{op}-{left}-{k}',f'(BCall {t}_{op} '+' '.join(args)+')',expected,t,family='logical')
  for family in ('Int','Nat'):
   if w<16:continue
   for mode in ('','Sat','Chk'):
    tags=[t,'Bits1']if mode=='Chk'else[t];v='(Glo 3)'if mode=='Chk'else x
    expr=f'(BCall {family}{w}_Sub{mode} {l(0)} {v})'
    if family=='Int':expected=f'(BCall Int{w}_Neg{mode} {v})'
    elif mode=='Sat':expected=l(0)
    else:expected=expr
    yield one(f'{family}{w}-zero-sub-{mode or "ordinary"}',expr,expected,t,tags=tags,inputs=[(t,'x',l(7))])
   for op in ('Div','Quo','Rem','Mod'):
    tags=[t,t]if op=='Div'else[t];v='(Glo 3)'if op=='Div'else x;expr=f'(BCall {family}{w}_{op} {v} {l(1)})';expected=f'(Values {v} {l(0)})'if op=='Div'else v if op=='Quo'else l(0)
    yield one(f'{family}{w}-{op}-one',expr,expected,t,tags=tags,inputs=[(t,'x',l(7))])
 # Trapping expressions are not discarded merely because their result is known.
 for expr in ['(BCall SIntTimes (SInt 0) (BCall SIntQuo (SInt 1) (SInt 0)))',
              '(BCall BoolAnd (Bool 0) (BCall SIntEQ (BCall SIntQuo (SInt 1) (SInt 0)) (SInt 0)))']:
  tag='Bool'if'BoolAnd'in expr else'SInt';expected=expr.replace('(BCall SIntEQ (BCall SIntQuo (SInt 1) (SInt 0)) (SInt 0))','(BCall SIntIsZero (BCall SIntQuo (SInt 1) (SInt 0)))');yield one('trap-discard-'+tag,expr,expected,tag,inputs=[],reason='pure is not nontrapping')
 for tag in ('SFlo','DFlo'):
  producer=f'(BCall SIntTo{tag} {x})';inputs=[('SInt','x','(SInt 7)')]
  expr=f'(BCall {tag}Negate (BCall {tag}Negate {producer}))';yield one(f'{tag}-double-neg-finite',expr,producer,tag,inputs=inputs,family='floating')
  # Still not finite/nonzero merely because declared floating.
  expr=f'(BCall {tag}Negate (BCall {tag}Negate {x}))';yield one(f'{tag}-double-neg-unknown',expr,expr,tag,family='floating')
  for cmp,truth in [('EQ',1),('NE',0),('LT',0),('LE',1)]:
   expr=f'(BCall {tag}{cmp} ({tag} 2.0) ({tag} 2.0))';yield one(f'{tag}-compare-finite-{cmp}',expr,f'(Bool {truth})','Bool',inputs=[],family='floating')
 for w in (16,32,64,128):
  t=f'Bits{w}';l=lambda n:bits(w,n)
  for mode in ('Sat','Chk'):
   # A checked pair cannot be used as a scalar nested operand. Saturation has
   # no inverse identity at signed MIN, and must retain both negations.
   if mode=='Chk':continue
   expr=f'(BCall Int{w}_NegSat (BCall Int{w}_NegSat {x}))';yield one(f'Int{w}-negate-sat-refuse',expr,expr,t,reason='saturating negation is not an involution')

 for op,n in [('False',0),('True',1)]:
  yield one('bool-literal-'+op,f'(BCall Bool{op})',f'(Bool {n})','Bool',inputs=[],family='logical')
 for tag in ('SInt','BInt'):
  for op in ('Quo',):
   expr=f'(BCall {tag}{op} ({tag} 0) ({tag} 7))'
   yield one(tag+'-zero-quotient',expr,f'({tag} 0)'if tag=='SInt'else expr,tag,inputs=[],reason='legacy BIntQuo semantic evaluator is intentionally unavailable'if tag=='BInt'else'')
 # Both operands have observable calls. EQ/NE complement keeps order;
 # LE complement requires swapping and is declined rather than changing order.
 effect='(Prog 0 0 SInt 4 256 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Set (Glo 1) (Bool 1)) (Return (SInt 7))))'
 for op,dual in [('EQ','NE'),('LE',None)]:
  a='(OCall SInt (Const 1) (Env 0))';b='(OCall SInt (Const 2) (Env 0))';expr=f'(BCall BoolNot (BCall SInt{op} {a} {b}))';expected=f'(BCall SInt{dual} {a} {b})'if dual else expr
  c=one('order-effect-'+op,expr,expected,'Bool',inputs=[],family='logical',reason='preserve both calls and original evaluation order')
  c['text']=unit(expr,['Bool'],functions=[effect,effect]);yield c
 for w in (16,32,64,128):
  t=f'Bits{w}';mask=(1<<w)-1
  for mode in ('','Sat','Chk'):
   tags=[t,'Bits1']if mode=='Chk'else[t];v='(Glo 3)'if mode=='Chk'else x
   for op,side in [('Add',0),('Add',1),('Sub',1)]:
    args=[v,v];args[side]=bits(w,mask-6);expr=f'(BCall Int{w}_{op}{mode} '+' '.join(args)+')';expected=f'(BCall Int{w}_{"Sub"if op=="Add"else"Add"}{mode} {v} '+bits(w,7)+')'
    yield one(f'Int{w}-negative-fixed-{op}-{side}-{mode or "ordinary"}',expr,expected,t,tags=tags,inputs=[(t,'x',bits(w,7))])
   expr=f'(BCall Int{w}_Add{mode} {v} '+bits(w,1<<(w-1))+')'
   yield one(f'Int{w}-negative-minimum-{mode or "ordinary"}',expr,expr,t,tags=tags,inputs=[(t,'x',bits(w,7))],reason='negating signed MIN cannot produce an exact positive literal')
 yield from cross_domain_cases()


def backend_fixture(base):
    """Actual call/storage/effect boundaries; Python computes expected values."""
    functions=[];checks=[];body=[];local_types=[];formats=[]
    def prog(tag,expr,params='',statements='',fmt=4):
        return f'(Prog 0 0 {tag} {fmt} 256 0 0 0 (DDecl Params {params}) (DDecl Locals) (DFluid) (DEnv 4) (Seq {statements} (Return {expr})))'
    def add(tag,expr,args,expected,params=None):
        functions.append(prog(tag,expr,params or f'(Decl {tag} "x" -1 4)'))
        call=f'(OCall {tag} (Const {len(functions)}) (Env 0) '+' '.join(args)+')'
        if tag.startswith('Bits'):test=base.equal(int(tag[4:]),call,expected)
        elif tag=='Bool':test=f'(BCall BoolEQ {call} (Bool {int(expected)}))'
        elif tag=='BInt':test=f'(BCall BIntEQ {call} (BInt {expected}))'
        else:test=f'(BCall SIntEQ {call} (SInt {expected}))'
        checks.append(test)
    for tag in ('SInt','BInt'):
        for op,n,result in [('Plus',0,7),('Plus',1,8),('Minus',0,7),('Minus',1,6),('Times',1,7),('Times',0,0)]:
            add(tag,f'(BCall {tag}{op} (Par 0) ({tag} {n}))',[f'({tag} 7)'],result)
        add(tag,f'(BCall {tag}Negate (BCall {tag}Negate (Par 0)))',[f'({tag} -7)'],-7)
    for raw in (0,1,2,-1):
        # Compare numeric representation, not merely branch truth.
        functions.append(prog('Bool','(BCall BoolNot (BCall BoolNot (Par 0)))','(Decl Bool "foreign" -1 4)'))
        checks.append(f'(BCall SIntEQ (Cast SInt (OCall Bool (Const {len(functions)}) (Env 0) (Bool {raw}))) (SInt {int(raw!=0)}))')
    for w in (1,2,4,8,16,32,64,128):
        tag=f'Bits{w}';mask=(1<<w)-1
        for op,n,expected in [('And',mask,mask),('Or',0,mask),('Xor',0,mask),('AndNot',mask,0),('Nand',0,mask),('Nor',0,0),('Xnor',mask,mask)]:
            add(tag,f'(BCall {tag}_{op} (Par 0) {bits(w,n)})',[bits(w,mask)],expected)
        if w<16:continue
        for family in ('Int','Nat'):
            for mode in ('','Sat'):
                add(tag,f'(BCall {family}{w}_Add{mode} (Par 0) {bits(w,0)})',[bits(w,mask)],mask)
                add(tag,f'(BCall {family}{w}_Mul{mode} (Par 0) {bits(w,1)})',[bits(w,mask)],mask)
            # Complete checked tuple through call, return, storage and comparison.
            fmt=5+len(formats);formats.append(f'(DDecl Multis (Decl {tag} "value" -1 4) (Decl Bits1 "valid" -1 4))')
            functions.append(prog('NOp',f'(BCall {family}{w}_AddChk (Par 0) {bits(w,0)})',f'(Decl {tag} "x" -1 4)',fmt=fmt));index=len(functions);lo=len(local_types);local_types += [tag,'Bits1']
            body.append(f'(Set (Values (Loc {lo}) (Loc {lo+1})) (MFmt {fmt} (OCall NOp (Const {index}) (Env 0) {bits(w,mask)})))')
            checks += [base.equal(w,f'(Loc {lo})',mask),base.equal(1,f'(Loc {lo+1})',1)]
    for w in (16,32,64,128):
        tag=f'Bits{w}';minimum=-(1<<(w-1));maximum=(1<<(w-1))-1;mask=(1<<w)-1
        for x in (minimum,maximum):
            fmt=5+len(formats);formats.append(f'(DDecl Multis (Decl {tag} "value" -1 4) (Decl Bits1 "valid" -1 4))')
            functions.append(prog('NOp',f'(BCall Int{w}_AddChk (Par 0) '+bits(w,-7)+')',f'(Decl {tag} "x" -1 4)',fmt=fmt));index=len(functions);lo=len(local_types);local_types += [tag,'Bits1']
            body.append(f'(Set (Values (Loc {lo}) (Loc {lo+1})) (MFmt {fmt} (OCall NOp (Const {index}) (Env 0) '+bits(w,x)+')))' )
            # Checked failure has the established zero-value/false-valid contract.
            valid=minimum<=x-7<=maximum
            checks += [base.equal(w,f'(Loc {lo})',(x-7)&mask if valid else 0),base.equal(1,f'(Loc {lo+1})',int(valid))]
        for x in (minimum,maximum):
            expected=max(minimum,min(maximum,x-7))&mask
            add(tag,f'(BCall Int{w}_AddSat (Par 0) '+bits(w,-7)+')',[bits(w,x)],expected)
    for tag,width in [('SFlo',32),('DFlo',64)]:
        functions.append(prog(tag,f'(BCall {tag}Times (BCall SIntTo{tag} (Par 0)) ({tag} 1.0))','(Decl SInt "x" -1 4)'));index=len(functions)
        raw=struct.unpack('<I'if width==32 else'<Q',struct.pack('<f'if width==32 else'<d',7.0))[0]
        checks.append(base.equal(width,f'(BCall Flo{width}_BitcastBits{width} (OCall {tag} (Const {index}) (Env 0) (SInt 7)))',raw))
        for n,raw in [(0.0,0),(-0.0,1<<(width-1))]:
            functions.append(prog(tag,f'(BCall {tag}Divide (Par 0) ({tag} 1.0))',f'(Decl {tag} "x" -1 4)'));index=len(functions)
            checks.append(base.equal(width,f'(BCall Flo{width}_BitcastBits{width} (OCall {tag} (Const {index}) (Env 0) ({tag} {n})))',raw))
    # Closure and open-call boundaries with effects: every operand executes once.
    effect_index=len(functions)+1
    functions.append(prog('SInt','(SInt 7)',statements='(Set (Glo 2) (BCall SIntPlus (Glo 2) (SInt 1)))'))
    for expr,expected in [(f'(BCall SIntTimes (SInt 0) (OCall SInt (Const {effect_index}) (Env 0)))',0),
                          (f'(BCall SIntPlus (CCall SInt (Clos (Env 0) (Const {effect_index}))) (SInt 0))',7)]:
        add('SInt',expr,[],expected,params=' ')
    checks.append('(BCall SIntEQ (Glo 2) (SInt 2))')
    # Newly built comparison must retain the original operand order.
    functions.append(prog('SInt','(SInt 0)',statements='(Set (Glo 3) (SInt 1))'));changing=len(functions)
    functions.append(f'(Prog 0 0 Bool 4 256 0 0 0 (DDecl Params) (DDecl Locals (Decl SInt "before" -1 4) (Decl SInt "after" -1 4)) (DFluid) (DEnv 4) (Seq (Set (Loc 0) (Glo 3)) (Set (Loc 1) (OCall SInt (Const {changing}) (Env 0))) (Return (BCall BoolNot (BCall SIntEQ (Loc 0) (Loc 1))))))');ordered=len(functions)
    checks.append(f'(BCall BoolEQ (OCall Bool (Const {ordered}) (Env 0)) (Bool 0))')
    declarations=' '.join(f'(Decl {t} "v{i}" -1 4)'for i,t in enumerate(local_types))
    text=base.unit(body,checks,declarations,functions,formats,globals='(GDecl SInt "effects" -1 4 0 Foam) (GDecl SInt "order" -1 4 0 Foam)',definitions='(Def (Glo 2) (SInt 0)) (Def (Glo 3) (SInt 0))')
    assert len(checks)<255
    labels=iter(range(1,len(checks)+1))
    text=re.sub(r'\(BCall Halt \(SInt 97\)\)',lambda m:f'(BCall Halt (SInt {next(labels)}))',text)
    return text,len(checks)


def control_cases():
    for truth in (0,1):
        for expr in (f'(Bool {truth})',f'(Cast Bool (Bits1 {truth}))'):
            text=unit('(SInt 0)',['SInt'],body=f'(If {expr} 0) (Goto 1) (Label 0) (NOp) (Label 1)',labels=2)
            yield dict(name='if-'+str(truth)+('-cast'if'Cast'in expr else''),text=text,expected=f'(Goto 0)'if truth else'(NOp)',statement=True)
    for expr,target in [('(SInt 0)',2),('(SInt 1)',0),('(SInt 2)',1),('(Cast SInt '+bits(64,2)+')',1),('(SInt -1)',None),('(SInt 4294967297)',None)]:
        node=f'(Select {expr} 2 0 1)';text=unit('(SInt 0)',['SInt'],body=node+' (Label 0) (NOp) (Label 1) (NOp) (Label 2)',labels=3)
        yield dict(name='select-'+str(len(expr))+'-'+expr.replace(' ','').replace('(','').replace(')',''),text=text,expected=f'(Goto {target})'if target is not None else node,statement=True)
    for env,want,inputs in [('(Env 0)','(NOp)',[]),('(Glo 2)','(EEnsure (Glo 2))',[('Env','unknown','(Cast Env (Nil))')])]:
        yield dict(name='ensure-'+('env'if env=='(Env 0)'else'unknown'),text=unit('(SInt 0)',['SInt'],inputs,body=f'(EEnsure {env})'),expected=want,statement=True)


def totality_stress(n):
    value='(BCall BIntQuo (BInt 1) (BInt 0))'
    for i in range(n):value='(BCall BIntTimes (BInt 0) '+value+')'
    return unit(value,['BInt'])


def cross_domain_cases():
    def case(name,expr,tags,inputs):return dict(name='cross-'+name,expr=expr,expected=expr,tags=tags,inputs=inputs,family='semantic-guard',reason='carrier identity is not computational equivalence',text=unit(expr,tags,inputs))
    for w in (16,128):
        t=f'Bits{w}'
        yield case(f'int-float-neg-{w}',f'(BCall Int{w}_Add (Glo 2) (BCall Flo{w}_Neg (Glo 3)))',[t],[(t,'x',bits(w,7)),(t,'y',bits(w,0x3c00 if w==16 else 0x3fff<<112))])
    yield case('integer-widen-is-not-finite-float','(BCall Flo128_Mul (BCall Int16ToInt128 (Glo 2)) '+bits(128,0x3fff<<112)+')',['Bits128'],[('Bits16','x',bits(16,65535))])
    yield case('bool-or-normalization','(BCall BoolNot (BCall BoolNot (BCall BoolOr (Glo 2) (Bool 0))))',['Bool'],[('Bool','foreign','(Bool 2)')])
    yield case('bool-or-raw','(BCall BoolOr (Glo 2) (Bool 1))',['Bool'],[('Bool','foreign','(Bool 2)')])
    yield case('char32-validity','(BCall Char32_EQ (Glo 2) (Glo 2))',['Bits1'],[('Bits32','invalid',bits(32,0xd800))])

    yield case('overflowing-nat-float-conversion','(BCall Flo32_Mul (BCall Nat128ToFlo32 (Glo 2)) (SFlo 1.0))',['SFlo'],[('Bits128','x',bits(128,(1<<128)-1))])
