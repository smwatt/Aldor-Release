# foam-pointer-identity-cases.py: Build42.1 user decision: deprecated
# PtrMagicEQ is exactly PtrEQ.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build42.1 user decision: deprecated PtrMagicEQ is exactly PtrEQ."""


def backend_fixture(helper):
    formats = ['(DDecl Records (Decl Word "first" -1 4) (Decl Word "rest" -1 4))',
               '(DDecl Records (Decl Word "a" -1 4) (Decl Word "b" -1 4) (Decl Word "c" -1 4))']
    locals_ = ' '.join(f'(Decl Rec "r{i}" -1 {5 if i < 2 else 6})' for i in range(4))
    locals_ += ' (Decl Clos "f" -1 4) (Decl Clos "g" -1 4) (Decl Box "box" -1 4) (Decl Box "alias" -1 4) (Decl Bool "effect" -1 4)'
    statements = [f'(Set (Loc {i}) (RNew {5 if i < 2 else 6}))' for i in range(4)]
    for i in (0, 1):
        statements += [f'(Set (RElt 5 (Loc {i}) 0) (Cast Word (SInt 17)))',
                       f'(Set (RElt 5 (Loc {i}) 1) (Cast Word (Loc {i})))']
    for i in (2, 3):
        statements += [f'(Set (RElt 6 (Loc {i}) {j}) (Cast Word (SInt {j})))' for j in range(3)]
    statements += ['(Set (Loc 4) (Clos (Env 0) (Const 1)))',
                   '(Set (Loc 5) (Clos (Env 0) (Const 1)))',
                   '(Set (Loc 6) (BCall BoxRec (Loc 2)))',
                   '(Set (Loc 7) (BCall BoxRec (Loc 2)))',
                   '(Set (Loc 8) (BCall PtrMagicEQ (OCall Ptr (Const 1) (Env 0) (Cast Ptr (Loc 0))) (OCall Ptr (Const 1) (Env 0) (Cast Ptr (Loc 0)))))']
    checks = ['(BCall PtrMagicEQ (BCall PtrNil) (BCall PtrNil))', '(Loc 8)',
              '(BCall SIntEQ (Glo 2) (SInt 2))',
              '(BCall BoolNot (BCall PtrMagicEQ (Cast Ptr (Loc 0)) (Cast Ptr (Loc 1))))',
              '(BCall BoolNot (BCall PtrMagicEQ (Cast Ptr (Loc 2)) (Cast Ptr (Loc 3))))',
              '(BCall PtrMagicEQ (Cast Ptr (Cast Word (Loc 6))) (Cast Ptr (Cast Word (Loc 7))))']
    values = [f'(Cast Ptr (Loc {i}))' for i in range(6)] + ['(BCall PtrNil)']
    for x in values:
        for y in values:
            checks.append(f'(BCall BoolEQ (BCall PtrMagicEQ {x} {y}) (BCall PtrEQ {x} {y}))')
    probe = '''(Prog 0 0 Ptr 0 8192 0 0 0 (DDecl Params (Decl Ptr "x" -1 4))
      (DDecl Locals) (DFluid) (DEnv 4)
      (Seq (Set (Glo 2) (BCall SIntPlus (Glo 2) (SInt 1))) (Return (Par 0))))'''
    return helper.unit(statements, checks, locals=locals_, functions=[probe], formats=formats,
                       globals='(GDecl SInt "effects" -1 4 0 Foam)',
                       definitions='(Def (Glo 2) (SInt 0))'), len(checks)
