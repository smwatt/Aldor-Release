# foam-build42-2-dead-cases.py: Build42.2: discarded total values preserve
# ordered effects and aliases.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build42.2: discarded total values preserve ordered effects and aliases."""
def backend_fixture(h):
    bits=lambda n:h.bits(64,n)
    tick=lambda n,d:f'(OCall Bits64 (Const 1) (Env 0) {bits(n)} (SInt {d}))'
    add=lambda a,b:f'(BCall Nat64_Add {a} {b})'
    stmts=['(Set (Loc 0) (ANew Bits64 (SInt 2)))',f'(Set (AElt Bits64 (SInt 0) (Loc 0)) {bits(17)})',
           '(Set (Glo 2) (SInt 0))',add(tick(1,1),tick(2,2)), '(Set (Loc 2) (Glo 2))',
           '(Set (Glo 2) (SInt 0))','(Set (Glo 3) (SInt 5))',
           f'(Set (Loc 1) {add("(Cast Bits64 (Glo 3))",tick(7,3))})',
           '(Set (Loc 3) (Glo 2))','(Set (Glo 2) (SInt 0))',
           f'(Set (Values (Loc 4) (Loc 5)) (MFmt 5 (BCall Nat64_AddChk {tick(5,4)} {tick(7,5)})))',
           '(Set (Loc 6) (Glo 2))','(Set (Glo 2) (SInt 0))',
           f'(AElt Bits64 {tick(0,6)} (Loc 0))','(Set (Loc 7) (Glo 2))',
           '(Set (Glo 2) (SInt 0))',
           f'(Set (Loc 8) {add(tick(3,7),add(tick(4,8),tick(5,9)))})',
           '(Set (Loc 9) (Glo 2))',
           f'(Set (Loc 10) (OCall Bits64 (Const 2) (Env 0) {bits(19)} {bits(23)}))']
    checks=['(BCall SIntEQ (Loc 2) (SInt 12))', h.equal(64,'(Loc 1)',12),
            '(BCall SIntEQ (Loc 3) (SInt 3))',h.equal(64,'(Loc 4)',12),
            h.equal(1,'(Loc 5)',1),'(BCall SIntEQ (Loc 6) (SInt 45))',
            '(BCall SIntEQ (Loc 7) (SInt 6))',h.equal(64,'(Loc 8)',12),
            '(BCall SIntEQ (Loc 9) (SInt 789))',h.equal(64,'(Loc 10)',42),
            h.equal(64,'(AElt Bits64 (SInt 0) (Loc 0))',17)]
    tickprog='''(Prog 0 0 Bits64 0 8192 0 0 0
      (DDecl Params (Decl Bits64 "value" -1 4) (Decl SInt "digit" -1 4))
      (DDecl Locals) (DFluid) (DEnv 4)
      (Seq (Set (Glo 2) (BCall SIntPlus (BCall SIntTimes (Glo 2) (SInt 10)) (Par 1)))
           (Set (Glo 3) (SInt 99)) (Return (Par 0))))'''
    arithmetic='''(Prog 0 0 Bits64 0 8192 0 0 0
      (DDecl Params (Decl Bits64 "left" -1 4) (Decl Bits64 "right" -1 4))
      (DDecl Locals) (DFluid) (DEnv 4)
      (Seq (Return (BCall Nat64_Add (Cast Bits64 (Cast SInt (Par 0))) (Par 1)))))'''
    locals_=' '.join(f'(Decl {t} "v{i}" -1 4)' for i,t in enumerate(
        ['Arr','Bits64','SInt','SInt','Bits64','Bits1','SInt','SInt','Bits64','SInt','Bits64']))
    formats=['(DDecl Multis (Decl Bits64 "value" -1 4) (Decl Bits1 "valid" -1 4))']
    return h.unit(stmts,checks,locals=locals_,functions=[tickprog,arithmetic],formats=formats,
                  globals='(GDecl SInt "effects" -1 4 0 Foam) (GDecl SInt "mutable" -1 4 0 Foam)',
                  definitions='(Def (Glo 2) (SInt 0)) (Def (Glo 3) (SInt 0))'),len(checks)
