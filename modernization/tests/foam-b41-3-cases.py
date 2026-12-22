# foam-b41-3-cases.py: B41.3 normalized FOAM controls; expected successors
# use independent Python values.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.3 normalized FOAM controls; expected successors use independent Python values."""
import struct

def bits(w,n):
    return f'(Bits{w} '+' '.join(map(str,(n&((1<<w)-1)).to_bytes(max(1,w//8),'little')))+')'

def unit(body,labels=0,locals='',functions=(),globals='',definitions=''):
    return f'''(Unit (DFmt
      (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "observed" -1 4 0 Foam) {globals})
      (DDecl Consts (Decl Prog "smoke" -1 4) {' '.join(f'(Decl Prog "f{i}" -1 4)'for i in range(1,len(functions)+1))})
      (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
      (DDef (Def (Const 0) (Prog 0 {labels} NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals {locals}) (DFluid) (DEnv 4)
        (Seq {body} (Return (Values)))))
        {' '.join(f'(Def (Const {i}) {f})'for i,f in enumerate(functions,1))}
        (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SInt 0)) {definitions}))'''

def branch(condition):
    return unit(f'(If {condition} 0) (Set (Glo 1) (SInt 11)) (Goto 1) (Label 0) (Set (Glo 1) (SInt 22)) (Label 1)',2)

def select(discriminant,targets=(2,0,1)):
    return unit(f'''(Select {discriminant} {' '.join(map(str,targets))})
      (Label 0) (Set (Glo 1) (SInt 100)) (Goto 3)
      (Label 1) (Set (Glo 1) (SInt 200)) (Goto 3)
      (Label 2) (Set (Glo 1) (SInt 300)) (Goto 3) (Label 3)''',4)

def effect(kind='if'):
    tag='Bool'if kind=='if'else'SInt';val='(Bool 1)'if kind=='if'else'(SInt 1)'
    function=f'''(Prog 0 0 {tag} 4 256 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
      (Seq (Set (Glo 2) (BCall SIntPlus (Glo 2) (SInt 1))) (Return {val})))'''
    call=f'(OCall {tag} (Const 1) (Env 0))'
    control=f'(If {call} 0)'if kind=='if'else f'(Select {call} 0 0)'
    return unit(f'{control} (Label 0) (Set (Glo 1) (Glo 2))',1,functions=[function],globals='(GDecl SInt "effects" -1 4 0 Foam)',definitions='(Def (Glo 2) (SInt 0))')

def conditions():
    for truth in (0,1):
        yield f'bool-{truth}',f'(Bool {truth})',bool(truth)
        yield f'legacy-{truth}',f'(BCall SIntEQ (SInt 5) (SInt {5 if truth else 6}))',bool(truth)
        yield f'bit1-{truth}',f'(Cast Bool {bits(1,truth)})',bool(truth)
        yield f'modern-{truth}',f'(Cast Bool (BCall Int32_EQ {bits(32,5)} {bits(32,5 if truth else 6)}))',bool(truth)
        yield f'nested-{truth}',f'(BCall BoolNot (Cast Bool (BCall Nat16_EQ {bits(16,5)} {bits(16,6 if truth else 5)})))',bool(truth)
        yield f'float-{truth}',f'(Cast Bool (BCall Flo64_EQ (DFlo 2.0) (DFlo {2.0 if truth else 3.0})))',bool(truth)
        yield f'barrier-{truth}',f'(NonAssoc (Cast Bool (NonAssoc {bits(1,truth)})))',bool(truth)

def structural_cases():
    for name,cond,truth in conditions():
        yield dict(name=name,kind='If',text=branch(cond),expected=22 if truth else 11,target=0 if truth else None,known=True,expr=cond)
    for w in (1,2,4,8,16,32,64,128):
        for index in sorted({0,1,min(2,(1<<w)-1)}):
            expr=f'(Cast SInt {bits(w,index)})'
            yield dict(name=f'select-bits{w}-{index}',kind='Select',text=select(expr),expected=[300,100,200][index],target=[2,0,1][index],known=True,expr=expr)
    for index in (0,1,2):
        for label,expr in [('legacy',f'(SInt {index})'),('legacy-op',f'(BCall SIntPlus (SInt {index}) (SInt 0))'),
                           ('modern-op',f'(Cast SInt (BCall Nat32_Add {bits(32,index)} {bits(32,0)}))')]:
            yield dict(name=f'select-{label}-{index}',kind='Select',text=select(expr),expected=[300,100,200][index],target=[2,0,1][index],known=True,expr=expr)
    for w in (16,32,64,128):
        for family in ('Int','Nat'):
            for truth in (0,1):
                expr=f'(Cast Bool (BCall {family}{w}_LT {bits(w,1)} {bits(w,2 if truth else 0)}))'
                yield dict(name=f'{family}{w}-lt-{truth}',kind='If',text=branch(expr),expected=22 if truth else 11,target=0 if truth else None,known=True,expr=expr)
    for truth in (0,1):
        expr=f'(BCall BoolAnd (Bool 1) (BCall BoolNot (Bool {1-truth})))'
        yield dict(name=f'logical-{truth}',kind='If',text=branch(expr),expected=22 if truth else 11,target=0 if truth else None,known=True,expr=expr)
        expr=f'(Cast Bool (Cast Bits1 (Cast Word (Bool {truth}))))'
        yield dict(name=f'conversion-chain-{truth}',kind='If',text=branch(expr),expected=22 if truth else 11,target=0 if truth else None,known=True,expr=expr)
    for operation,truth in [('EQ',True),('NE',False),('LT',False),('LE',True)]:
        expr=f'(BCall SInt{operation} (Glo 2) (Glo 2))'
        text=branch(expr).replace('(GDecl SInt "observed" -1 4 0 Foam)','(GDecl SInt "observed" -1 4 0 Foam) (GDecl SInt "unknown" -1 4 0 Foam)').replace('(Def (Glo 1) (SInt 0))','(Def (Glo 1) (SInt 0)) (Def (Glo 2) (SInt 17))')
        yield dict(name='pure-reflexive-'+operation,kind='If',text=text,expected=22 if truth else 11,target=0 if truth else None,known=True,expr=expr)
    refusals=[('noncanonical','(Bool 2)'),('noncanonical-cast','(Cast Bool (SInt 2))'),
              ('trap',f'(Cast Bool (BCall Int32_Quo {bits(32,1)} {bits(32,0)}))'),
              ('unsafe-self-div','(BCall DFloEQ (BCall DFloDivide (Glo 2) (Glo 2)) (DFlo 1.0))')]
    for name,expr in refusals:
        text=branch(expr)
        if name=='unsafe-self-div':text=text.replace('(GDecl SInt "observed" -1 4 0 Foam)','(GDecl SInt "observed" -1 4 0 Foam) (GDecl DFlo "unknown" -1 4 0 Foam)').replace('(Def (Glo 1) (SInt 0))','(Def (Glo 1) (SInt 0)) (Def (Glo 2) (DFlo 0.0))')
        yield dict(name=name,kind='If',text=text,known=False,expr=expr)
    for index in (-1,3,4294967297,9223372036854775807):
        yield dict(name=f'select-invalid-{index}',kind='Select',text=select(f'(SInt {index})'),known=False,expr=f'(SInt {index})',portable_execution=False)
    for kind in ('if','select'):
        yield dict(name='same-exit-effect-'+kind,kind='If'if kind=='if'else'Select',text=effect(kind),expected=1,effect=True,known=False)
    for value in (-1,4294967297,9223372036854775807):
        expr='(Loc 0)';text=select(expr).replace('(DDecl Locals )','(DDecl Locals (Decl SInt "index" -1 4))',1).replace('(Seq ',f'(Seq (Set (Loc 0) (SInt {value})) ',1)
        yield dict(name=f'dataflow-invalid-{value}',kind='Select',text=text,known=False,flow_only=True,portable_execution=False)
    # Late propagation: folder initially cannot evaluate the comparison. The
    # loop's cprop exposes it after the preceding peephole; final cleanup matters.
    expr=f'(Cast Bool (BCall Int32_EQ (Loc 0) {bits(32,7)}))'
    text=branch(expr).replace('(DDecl Locals )','(DDecl Locals (Decl Bits32 "x" -1 4))',1).replace('(Seq ',f'(Seq (Set (Loc 0) {bits(32,7)}) ',1)
    yield dict(name='late-propagation',kind='If',text=text,known=True,pipeline_only=True,expected=22)
    expr=f'(Cast Bool (BCall Int32_EQ (Cast Bits32 (Loc 0)) {bits(32,7)}))'
    text=branch(expr).replace('(DDecl Locals )','(DDecl Locals (Decl SInt "x" -1 4))',1).replace('(Seq ','(Seq (Set (Loc 0) (SInt 7)) ',1)
    yield dict(name='late-legacy-copy-modern-compare',kind='If',text=text,known=True,pipeline_only=True,expected=22)
    for truth in (0,1):
        # A backward target which executes exactly once before exiting.
        text=unit(f'(Goto 1) (Label 0) (Set (Glo 1) (SInt 22)) (Goto 2) (Label 1) (If (Cast Bool (Bits1 {truth})) 0) (Set (Glo 1) (SInt 11)) (Label 2)',3)
        yield dict(name=f'backward-{truth}',kind='If',text=text,known=True,expected=22 if truth else 11,expr=f'(Cast Bool (Bits1 {truth}))')
    for index in (0,1,2):
        text=select(f'(Cast SInt {bits(64,index)})',targets=(2,2,0))
        yield dict(name=f'shared-destinations-{index}',kind='Select',text=text,known=True,expected=[300,300,100][index],target=[2,2,0][index])
    for truth in (0,1):
        text=unit(f'(If (Cast Bool (Bits1 {truth})) 0) (Label 0) (Set (Glo 1) (SInt 22))',1)
        yield dict(name=f'adjacent-{truth}',kind='If',text=text,known=True,expected=22,adjacent=True)
        text=unit(f'(If (Glo 2) 0) (If (Cast Bool (Bits1 {truth})) 1) (Set (Glo 1) (SInt 11)) (Goto 2) (Label 0) (Set (Glo 1) (SInt 33)) (Goto 1) (Label 1) (Set (Glo 1) (SInt 22)) (Label 2)',3,
                  globals='(GDecl Bool "choice" -1 4 0 Foam)',definitions='(Def (Glo 2) (Bool 0))')
        yield dict(name=f'multiple-incoming-{truth}',kind='If',text=text,known=True,remaining=1,merge=True,expected=22)
    for a,b in ((65,66),(66,65)):
        for op,truth in [('EQ',a==b),('NE',a!=b),('LT',a<b),('LE',a<=b)]:
            expr=f'(BCall Char{op} (Char {a}) (Char {b}))'
            yield dict(name=f'char-{op}-{a}-{b}',kind='If',text=branch(expr),known=True,target=0 if truth else None,expected=22 if truth else 11)
    for w,value in ((16,32768),(64,1<<63)):
        expr=f'(Cast SInt {bits(w,value)})'
        yield dict(name=f'select-signedness-{w}',kind='Select',text=select(expr),known=False,portable_execution=False)
    expr=f'(Cast SInt {bits(128,(1<<64)+1)})'
    yield dict(name='select-explicit-truncation',kind='Select',text=select(expr),known=True,target=0,expected=100)
    yield dict(name='select-empty',kind='Select',text=unit('(Select (SInt 0)) (Set (Glo 1) (SInt 42))'),known=False,portable_execution=False)


def backend_fixture(base):
    functions=[];checks=[]
    def add(prog,expected,args=''):
        functions.append(prog);i=len(functions)
        checks.append(f'(BCall SIntEQ (OCall SInt (Const {i}) (Env 0) {args}) (SInt {expected}))')
    def prog(body,n=0,params=''):
        return f'(Prog 0 {n} SInt 4 256 0 0 0 (DDecl Params {params}) (DDecl Locals) (DFluid) (DEnv 4) (Seq {body}))'
    for name,condition,truth in conditions():
        add(prog(f'(If {condition} 0) (Return (SInt 11)) (Label 0) (Return (SInt 22))',1),22 if truth else 11)
    for a,b in ((65,66),(66,65)):
        for operation,truth in [('EQ',a==b),('NE',a!=b),('LT',a<b),('LE',a<=b)]:
            add(prog(f'(If (BCall Char{operation} (Char {a}) (Char {b})) 0) (Return (SInt 11)) (Label 0) (Return (SInt 22))',1),22 if truth else 11)
    for truth in (0,1):
        add(prog(f'(If (BCall DFloEQ (DFlo 2.0) (DFlo {2.0 if truth else 3.0})) 0) (Return (SInt 11)) (Label 0) (Return (SInt 22))',1),22 if truth else 11)
        for width,one,two in ((16,0x3c00,0x4000),(32,1.0,2.0),(128,0x3fff<<112,0x4000<<112)):
            left='(SFlo 1.0)'if width==32 else bits(width,one)
            right=f'(SFlo {one if truth else two})'if width==32 else bits(width,one if truth else two)
            add(prog(f'(If (Cast Bool (BCall Flo{width}_EQ {left} {right})) 0) (Return (SInt 11)) (Label 0) (Return (SInt 22))',1),22 if truth else 11)
    for index in (0,1,2):
        for w in (2,16,64,128):
            add(prog(f'(Select (Cast SInt {bits(w,index)}) 2 0 1) (Label 0) (Return (SInt 100)) (Label 1) (Return (SInt 200)) (Label 2) (Return (SInt 300))',3),[300,100,200][index])
    for truth in (0,1):
        body=f'(If (Par 0) 0) (If (Cast Bool (Bits1 {truth})) 1) (Return (SInt 11)) (Label 0) (Goto 1) (Label 1) (Return (SInt 22))'
        functions.append(prog(body,2,'(Decl Bool "outer" -1 4)'));index=len(functions)
        for outer,answer in ((0,22 if truth else 11),(1,22)):
            checks.append(f'(BCall SIntEQ (OCall SInt (Const {index}) (Env 0) (Bool {outer})) (SInt {answer}))')
        add(prog(f'(Goto 1) (Label 0) (Return (SInt 22)) (Label 1) (If (Cast Bool (Bits1 {truth})) 0) (Return (SInt 11))',2),22 if truth else 11)
        add(prog(f'(If (Cast Bool (Bits1 {truth})) 0) (Set (Glo 3) (BCall SIntPlus (Glo 3) (SInt 1))) (Return (SInt 11)) (Label 0) (Set (Glo 3) (BCall SIntPlus (Glo 3) (SInt 10))) (Return (SInt 22))',1),22 if truth else 11)
    checks.append('(BCall SIntEQ (Glo 3) (SInt 11))')
    for kind in ('if','select'):
        tag='Bool'if kind=='if'else'SInt';value='(Bool 1)'if kind=='if'else'(SInt 1)'
        functions.append(f'(Prog 0 0 {tag} 4 256 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Set (Glo 2) (BCall SIntPlus (Glo 2) (SInt 1))) (Return {value})))')
        call=f'(OCall {tag} (Const {len(functions)}) (Env 0))'
        control=f'(If {call} 0)'if kind=='if'else f'(Select {call} 0 0)'
        add(prog(f'{control} (Label 0) (Return (Glo 2))',1),1 if kind=='if'else 2)
    # Strict x/x remains a runtime computation in a branch. The old peephole
    # defect outside control operands remains a separate B41.4 obligation.
    fp=prog('(If (BCall DFloEQ (BCall DFloDivide (Par 0) (Par 0)) (DFlo 1.0)) 0) (Return (SInt 11)) (Label 0) (Return (SInt 22))',1,'(Decl DFlo "x" -1 4)')
    functions.append(fp);index=len(functions)
    checks.append(f'(BCall SIntEQ (OCall SInt (Const {index}) (Env 0) (DFlo 2.0)) (SInt 22))')
    checks.append('(BCall SIntEQ (Glo 2) (SInt 2))')
    return base.unit([],checks,functions=functions,globals='(GDecl SInt "effects" -1 4 0 Foam) (GDecl SInt "pathEffects" -1 4 0 Foam)',definitions='(Def (Glo 2) (SInt 0)) (Def (Glo 3) (SInt 0))'),len(checks)


def strict_fixture():
    function='''(Prog 0 1 SInt 4 256 0 0 0 (DDecl Params (Decl DFlo "x" -1 4)) (DDecl Locals) (DFluid) (DEnv 4)
      (Seq (If (BCall DFloEQ (BCall DFloDivide (Par 0) (Par 0)) (DFlo 1.0)) 0)
       (Return (SInt 11)) (Label 0) (Return (SInt 22))))'''
    return unit('(Set (Glo 1) (OCall SInt (Const 1) (Env 0) (DFlo 0.0))) (If (BCall SIntEQ (Glo 1) (SInt 11)) 0) (BCall Halt (SInt 97)) (Label 0)',1,functions=[function])
