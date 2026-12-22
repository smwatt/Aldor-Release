# foam-b41-5-cases.py: B41.5 typed structural indices and their observable
# storage semantics.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.5 typed structural indices and their observable storage semantics."""
def bits(w,n):
    return '(Bits%d %s)'%(w,' '.join(str(b)for b in n.to_bytes(max(1,(w+7)//8),'little')))

def backend_fixture(m):
    statements=[];checks=[]
    for w in (1,2,4,8,16,32,64,128):
        size=min(4,(1<<w)-1);index=bits(w,size-1)
        statements += ['(Set (Loc 0) (ANew Word '+bits(w,size)+'))',
                       '(Set (Loc 1) (NonAssoc (Loc 0)))',
                       '(Set (AElt Word '+index+' (Loc 0)) (Cast Word (SInt 17)))',
                       '(Set (AElt Word '+index+' (NonAssoc (Loc 1))) (Cast Word (SInt 42)))']
        # Test each object before reusing the locals. Checks belong in sequence.
        statements += ['(If (BCall SIntEQ (Cast SInt (AElt Word '+index+' (Loc 0))) (SInt 42)) '+str(1024+w)+')',
                       '(BCall Halt (SInt 96))','(Label '+str(1024+w)+')']
    # A separate non-inlined function consumes a dynamic Bits32 discriminant.
    select='''(Prog 0 3 SInt 4 256 0 0 0 (DDecl Params (Decl Bits32 "pc" -1 4))
       (DDecl Locals) (DFluid) (DEnv 4) (Seq (Select (Par 0) 0 1 2)
       (Label 0) (Return (SInt 100)) (Label 1) (Return (SInt 200))
       (Label 2) (Return (SInt 300))))'''
    for i in range(3):checks.append('(BCall SIntEQ (OCall SInt (Const 1) (Env 0) '+bits(32,i)+') (SInt '+str(100*(i+1))+'))')
    combine='''(Prog 0 0 SInt 4 256 0 0 0
       (DDecl Params (Decl SInt "word" -1 4) (Decl SInt "hash" -1 4))
       (DDecl Locals) (DFluid) (DEnv 4)
       (Seq (Return (BCall AldorHash32Combine (Par 0) (Par 1)))))'''
    for word in (0,1,-1,2147483647,-2147483648):
        for hash in (0,1,-1,2147483647,-2147483648):
            value=((word^hash)*16777619)&0xffffffff
            if value&0x80000000:value-=1<<32
            checks.append(f'(BCall SIntEQ (OCall SInt (Const 2) (Env 0) (SInt {word}) (SInt {hash})) (SInt {value}))')
    slot='(PRef 0 (CProg (Clos (Env 0) (Const 1))))'
    for i,value in enumerate((1099511627776,0)):
        predicate=f'(BCall SIntIsZero {slot})'
        if value:predicate=f'(BCall BoolNot {predicate})'
        statements += [f'(Set {slot} (SInt {value}))',f'(If {predicate} {1153+i})','(BCall Halt (SInt 95))',f'(Label {1153+i})']
    char_functions=[]
    for number,operation in enumerate(('EQ','NE','LT','LE'),3):
        char_functions.append(f'(Prog 0 0 Bool 4 256 0 0 0 (DDecl Params (Decl Char "a" -1 4) (Decl Char "b" -1 4)) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (BCall Char{operation} (Par 0) (Par 1)))))')
        for a in (0,65,66,255):
            for b in (0,65,66,255):
                true={'EQ':a==b,'NE':a!=b,'LT':a<b,'LE':a<=b}[operation]
                value=f'(OCall Bool (Const {number}) (Env 0) (Char {a}) (Char {b}))'
                checks.append(value if true else '(BCall BoolNot '+value+')')
    parity_functions=[]
    for op in ('Even','Odd'):
        const=3+len(char_functions)+len(parity_functions)
        parity_functions.append(f'(Prog 0 0 Bool 4 256 0 0 0 (DDecl Params (Decl SInt "x" -1 4)) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (BCall SIntIs{op} (Par 0)))))')
        for n in (-(1<<60),-(1<<32),-3,-2,-1,0,1,2,3,1<<32,(1<<60)-1):
            true=(n%2==0)==(op=='Even');value=f'(OCall Bool (Const {const}) (Env 0) (SInt {n}))'
            checks.append(value if true else '(BCall BoolNot '+value+')')
    text=m.unit(statements,checks,locals='(Decl Arr "a" -1 4) (Decl Arr "alias" -1 4)',functions=[select,combine]+char_functions+parity_functions)
    # Hand-written assertion labels are disjoint from the unit helper's labels.
    text=text.replace('(Prog 0 '+str(len(checks))+' NOp','(Prog 0 1155 NOp',1)
    return text,10+len(checks)

def array_fixture(extent,index='(SInt 0)'):
    return '''(Unit (DFmt
      (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "observed" -1 4 0 Foam))
      (DDecl Consts (Decl Prog "smoke" -1 4))
      (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
      (DDef (Def (Const 0) (Prog 0 1 NOp 0 8192 0 0 0 (DDecl Params)
      (DDecl Locals (Decl Arr "a" -1 4) (Decl Arr "alias" -1 4)) (DFluid) (DEnv 4)
      (Seq (Set (Loc 0) (ANew Word '''+extent+'''))
      (Set (Loc 1) (NonAssoc (Loc 0)))
      (Set (AElt Word '''+index+''' (Loc 1)) (Cast Word (SInt 42)))
      (If (BCall SIntEQ (Cast SInt (AElt Word '''+index+''' (Loc 0))) (SInt 42)) 0)
      (BCall Halt (SInt 98)) (Label 0) (Set (Glo 1) (SInt 42)) (Return (Values)))))
      (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SInt 0))))'''
