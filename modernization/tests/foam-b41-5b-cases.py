# foam-b41-5b-cases.py: B41.5b — Scalar Performance and Transition
# Acceptance: target-C primitives.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.5b — Scalar Performance and Transition Acceptance: target-C primitives.

Operations run through non-inlined FOAM procedures. Python integer masks are an
independent oracle; literals alone must not let a folder hide backend lowering.
"""
def backend_fixture(m):
    functions, checks = [], []
    def operation(name, width, arity):
        typ = 'Bits'+str(width)
        params = ' '.join(f'(Decl {typ} "p{i}" -1 4)' for i in range(arity))
        args = ' '.join(f'(Par {i})' for i in range(arity))
        functions.append(f'''(Prog 0 0 {typ} 4 256 0 0 0
          (DDecl Params {params}) (DDecl Locals) (DFluid) (DEnv 4)
          (Seq (Return (BCall {name} {args}))))''')
        return len(functions)
    for w in (16,32,64):
        mask=(1<<w)-1
        values=[0,1,(1<<(w-1))-1,1<<(w-1),mask]
        for family in ('Int','Nat'):
            for name,oracle in [('Add',lambda a,b:a+b),('Sub',lambda a,b:a-b),('Mul',lambda a,b:a*b)]:
                index=operation(f'{family}{w}_{name}',w,2)
                for a in values:
                    for b in values:
                        expr=f'(OCall Bits{w} (Const {index}) (Env 0) {m.bits(w,a)} {m.bits(w,b)})'
                        checks.append(m.equal(w,expr,oracle(a,b)&mask))
    for w in (1,2,4,8,16,32,64):
        mask=(1<<w)-1
        values=list(range(1<<w)) if w<8 else [0,1,mask>>1,mask]
        index=operation(f'Bits{w}_Not',w,1)
        for a in values:
            checks.append(m.equal(w,f'(OCall Bits{w} (Const {index}) (Env 0) {m.bits(w,a)})',~a&mask))
        for name,oracle in [('And',lambda a,b:a&b),('Or',lambda a,b:a|b),('Xor',lambda a,b:a^b)]:
            index=operation(f'Bits{w}_{name}',w,2)
            for a in values:
                for b in values:
                    checks.append(m.equal(w,f'(OCall Bits{w} (Const {index}) (Env 0) {m.bits(w,a)} {m.bits(w,b)})',oracle(a,b)))
    # Noncanonical input Bool is normalized only at the existing explicit cast.
    checks += [f'(BCall BoolEQ (Cast Bool {m.bits(w,v)}) (Bool {int(v!=0)}))'
               for w in (1,2,4,8,16,32,64,128) for v in (0,1,(1<<w)-1)]
    # Effectful primitive operands must execute once, left to right.
    functions.append('''(Prog 0 0 Bits64 4 256 0 0 0 (DDecl Params)
      (DDecl Locals) (DFluid) (DEnv 4) (Seq
      (Set (Glo 2) (BCall SIntPlus (Glo 2) (SInt 1)))
      (Return (Cast Bits64 (Glo 2)))))''')
    tick=len(functions)
    call=f'(OCall Bits64 (Const {tick}) (Env 0))'
    checks += [m.equal(64,f'(BCall Nat64_Sub {call} {call})',(1<<64)-1),
               '(BCall SIntEQ (Glo 2) (SInt 2))']
    count=len(checks)
    # Hosted CFGs remain bounded, retaining every assertion and operation.
    calls=[]
    for start in range(0,len(checks),40):
        group=checks[start:start+40]
        body=' '.join(f'(If {c} {i}) (BCall Halt (SInt 97)) (Label {i})' for i,c in enumerate(group))
        functions.append(f'''(Prog 0 {len(group)} NOp 0 256 0 0 0 (DDecl Params)
          (DDecl Locals) (DFluid) (DEnv 4) (Seq {body} (Return (Values))))''')
        calls.append(f'(OCall NOp (Const {len(functions)}) (Env 0))')
    return m.unit(calls,[],functions=functions,globals='(GDecl SInt "effects" -1 4 0 Foam)',
                  definitions='(Def (Glo 2) (SInt 0))'),count
