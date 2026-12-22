# foam-self-tail-fixtures.py: FOAM constructor fixtures for the self-tail
# pass; no source tail assumptions.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""FOAM constructor fixtures for the self-tail pass; no source tail assumptions."""

def fixture(kind,n=100):
    recfmt=8 if kind=='dfloat-rec-word' else 30
    subtype=kind in ('dfloat-rec-word','gb-rec-word')
    typ='NOp' if kind in ('void','multi') else 'SInt'
    multi=kind=='multi';fmt=5 if multi else 0
    params=[('SInt','n'),('SInt','x'),('SInt','y')] if kind in ('swap','effects') else [('SInt','n'),('SInt','a')]
    if subtype:params[1]=('Word','a')
    decl=lambda t,name:f'(Decl {t} "{name}" -1 4)'
    if kind=='zero-arity':params=[]
    call=lambda args,env='(Env 1)':f'(CCall {typ} (Clos {env} (Const 1)) {args})' if kind=='closed' else f'(OCall {typ} (Const 1) {env} {args})'
    argv='(BCall SIntPrev (Par 0)) (BCall SIntNext (Par 1))'
    seed=f'(SInt {n}) (SInt 0)';expected=n
    if kind=='signed-widen':argv='(BCall SIntPrev (Par 0)) (Cast SInt (HInt -32768))';expected=-32768
    if kind=='unsigned-widen':argv='(BCall SIntPrev (Par 0)) (Cast SInt (Byte 255))';expected=255
    if kind=='word-roundtrip':params[1]=('Word','a');argv='(BCall SIntPrev (Par 0)) (Cast Word (SInt -1))';seed=f'(SInt {n}) (Cast Word (SInt 0))';expected=-1
    if subtype:argv='(BCall SIntPrev (Par 0)) (Loc 2)';seed=f'(SInt {n}) (Cast Word (Nil))';expected=42
    if kind=='swap':argv='(BCall SIntPrev (Par 0)) (Par 2) (Par 1)';seed=f'(SInt {n}) (SInt 1) (SInt 2)';expected=102 if n%2==0 else 201
    if kind=='effects':
        argv='(BCall SIntPrev (Par 0)) (OCall SInt (Const 2) (Env 1) (Par 0)) (OCall SInt (Const 2) (Env 1) (Par 1))'
        seed='(SInt 3) (SInt 1) (SInt 2)';expected=5192
    if kind=='zero-arity':argv='';seed='';expected=42
    recur=call(argv,'(Env 0)' if kind=='different-env' else '(Env 1)')
    if kind=='lexical-closed':recur=f'(CCall SInt (Lex 1 0) {argv})'
    if kind in ('direct','closed','swap','effects','different-env','zero-arity','fluid-bind','fluid-read','fluid-store','callee-fluid','escape','protected'):
        step=f'(Return {recur})'
    elif kind=='branches':
        step=f'(Set (Loc 0) {recur}) (Goto 1) (Label 1) (Set (Loc 1) (Loc 0)) (If (Bool 1) 2) (Return (Loc 1)) (Label 2) (Return (Loc 1))'
    elif kind=='void':step=f'{recur} (Return (Values))'
    elif kind=='multi':step=f'(Set (Values (Loc 0) (Loc 1)) (MFmt 5 {recur})) (Goto 1) (Label 1) (Return (Values (Loc 0) (Loc 1)))'
    elif kind=='converted':step=f'(Set (Loc 0) {recur}) (Return (Cast SInt (Loc 0)))'
    elif kind=='non-tail':step=f'(Set (Loc 0) {recur}) (Return (BCall SIntNext (Loc 0)))';expected=2*n
    else:step=f'(Set (Loc 0) {recur}) (Return (Loc 0))'
    result='(BCall SIntPlus (BCall SIntTimes (Par 1) (SInt 100)) (Par 2))' if kind in ('swap','effects') else '(Par 1)'
    if kind=='word-roundtrip':result='(Cast SInt (Par 1))'
    if kind=='multi':result='(Values (Par 1) (SInt 17))'
    if kind=='void':result='(Values)'
    if kind=='zero-arity':result='(SInt 42)';step='(Set (Glo 1) (BCall SIntPrev (Glo 1))) '+step
    if subtype:result=f'(RElt {recfmt} (Cast Rec (Par 1)) 0)'
    base=f'(Return {result})'
    if kind=='void':base='(Set (Glo 1) (Par 1)) '+base
    body=f'(If (BCall SIntEQ {"(Glo 1)" if kind=="zero-arity" else "(Par 0)"} (SInt 0)) 0) {step} (Label 0) {base}'
    if subtype:body=f'(Set (Loc 2) (RNew {recfmt})) (Set (RElt {recfmt} (Loc 2) 0) (SInt 42)) '+body
    dfluid='(DFluid 0)' if kind=='fluid-bind' else '(DFluid)'
    if kind in ('fluid-bind','fluid-read','fluid-store'):
        # A binding in root supplies the dynamic read. Recursive introductions
        # must be excluded; a read alone is permitted.
        if kind in ('fluid-bind','fluid-store'):body='(Set (Fluid 0) (Par 0)) '+body
        else:body=body.replace('(BCall SIntNext (Par 1))','(BCall SIntPlus (Par 1) (Fluid 0))');expected=n*7
    if kind=='cast':step=f'(Set (Loc 0) {recur}) (Return (Cast SInt (Loc 0)))';body=f'(If (BCall SIntEQ (Par 0) (SInt 0)) 0) {step} (Label 0) {base}'
    extra=''
    if kind=='effects':
        extra='''(Def (Const 2) (Prog 0 0 SInt 0 0 0 0 0 (DDecl Params (Decl SInt "tag" -1 4)) (DDecl Locals) (DFluid) (DEnv 4 4)
          (Seq (Set (Glo 1) (BCall SIntNext (Glo 1))) (Return (BCall SIntPlus (BCall SIntTimes (Glo 1) (SInt 10)) (Par 0))))))'''
    if kind=='escape':
        body=f'(Set (Lex 0 0) (Par 0)) (If (BCall SIntNE (Par 0) (SInt {n})) 3) (Set (Glo 2) (Clos (Env 0) (Const 2))) (Label 3) '+body
    if kind=='callee-fluid':
        body='(OCall NOp (Const 2) (Env 1)) '+body
        extra='(Def (Const 2) (Prog 0 0 NOp 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid 0) (DEnv 4 4) (Seq (Set (Fluid 0) (SInt 99)) (Return (Values)))))'
    if kind=='protected':
        body='(Set (Values (Loc 2) (Loc 3)) (MFmt 6 (Catch (Clos (Env 1) (Const 2)) (SInt 0)))) '+body
    if kind=='protected':
        extra='(Def (Const 2) (Prog 0 0 NOp 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4 4) (Seq (Return (Values)))))'
    if kind=='escape':extra='(Def (Const 2) (Prog 0 0 SInt 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4 7 4) (Seq (Return (Lex 1 0)))))'
    cell_decl=f'(Decl Rec "cell" -1 {recfmt})' if subtype else ''
    program=f'(Prog 0 4 {typ} {fmt} 0 0 0 0 (DDecl Params {" ".join(decl(*x) for x in params)}) (DDecl Locals {decl("Byte" if kind=="converted" else "SInt","r")} {decl("SInt","s")} {decl("Bool","ok")+decl("Word","exn") if kind=="protected" else ""} {cell_decl}) {dfluid} (DEnv {7 if kind=="escape" else 4} {9 if kind=="lexical-closed" else 4}) (Seq {body}))'
    initial=f'(CCall SInt (Lex 0 0) {seed})' if kind=='lexical-closed' else call(seed,'(Env 0)')
    assign=f'(Set (Values (Loc 0) (Loc 1)) (MFmt 5 {initial}))' if multi else initial if typ=='NOp' else f'(Set (Loc 0) {initial})'
    checks=f'(If (BCall SIntEQ {"(Glo 1)" if kind=="void" else "(Loc 0)"} (SInt {expected})) 0) (BCall Halt (SInt 104)) (Label 0)'
    if multi:checks+=' (If (BCall SIntEQ (Loc 1) (SInt 17)) 1) (BCall Halt (SInt 104)) (Label 1)'
    if kind=='effects':checks+=' (If (BCall SIntEQ (Glo 1) (SInt 6)) 2) (BCall Halt (SInt 104)) (Label 2)'
    if kind=='callee-fluid':checks+=' (If (BCall SIntEQ (Fluid 0) (SInt 7)) 2) (BCall Halt (SInt 104)) (Label 2)'
    if kind=='escape':checks+=f' (Set (Loc 1) (CCall SInt (Glo 2))) (If (BCall SIntEQ (Loc 1) (SInt {n})) 2) (BCall Halt (SInt 104)) (Label 2)'
    rootfluid='(DFluid 0)' if kind in ('fluid-bind','fluid-read','fluid-store','callee-fluid') else '(DFluid)'
    prefix='(Set (Fluid 0) (SInt 7))' if kind in ('fluid-bind','fluid-read','fluid-store','callee-fluid') else ''
    if kind=='lexical-closed':prefix='(Set (Lex 0 0) (Clos (Env 0) (Const 1)))'
    globextra='(GDecl Clos "escape" -1 4 0 Foam)'
    constextra=decl('Prog','helper') if extra else ''
    formats='(DDecl Multis (Decl SInt "a" -1 4) (Decl SInt "b" -1 4)) (DDecl Multis (Decl Bool "ok" -1 4) (Decl Word "exception" -1 4))'
    if subtype:formats+=' (DDecl LocalEnv (Decl SInt "saved" -1 4))'+' (DDecl LocalEnv)'*(recfmt-8)+' (DDecl Records (Decl SInt "payload" -1 4))'
    extra_format='' if subtype else '(DDecl LocalEnv (Decl SInt "saved" -1 4))'
    if kind=='lexical-closed':extra_format+=' (DDecl LocalEnv) (DDecl LocalEnv (Decl Clos "self" -1 4))'
    return f'''(Unit (DFmt
      (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "answer" -1 4 0 Foam) {globextra})
      (DDecl Consts {decl('Prog','smoke')} {decl('Prog','recur')} {constextra})
      (DDecl LocalEnv) (DDecl Fluids {decl('SInt','testFluid') if kind in ('fluid-bind','fluid-read','fluid-store','callee-fluid') else ''}) (DDecl LocalEnv) {formats} {extra_format} )
      (DDef (Def (Const 0) (Prog 0 3 NOp 0 0 0 0 0 (DDecl Params) (DDecl Locals {decl('SInt','result')} {decl('SInt','second')}) {rootfluid} (DEnv {9 if kind=="lexical-closed" else 4})
        (Seq {prefix} {assign} {checks} (Set (Glo 1) (SInt 42)) (Return (Values)))))
      (Def (Const 1) {program}) {extra}
      (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SInt {n if kind=='zero-arity' else 0})) (Def (Glo 2) (Cast Clos (Nil)))))'''
