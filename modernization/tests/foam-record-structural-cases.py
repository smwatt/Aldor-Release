# foam-record-structural-cases.py: Build 42 ordinary-record storage and
# opaque transport fixture.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build 42 ordinary-record storage and opaque transport fixture."""


def backend_fixture(helper):
    statements, checks, formats, locals_, globals_ = [], [], [], [], []
    for i, count in enumerate((0, 1, 2, 3, 5)):
        fmt = 5+i
        formats.append('(DDecl Records '+ ' '.join(
            f'(Decl SInt "field{j}" -1 4)' for j in range(count))+')')
        locals_ += [f'(Decl Rec "record{i}" -1 {fmt})',
                    f'(Decl Word "word{i}" -1 4)',
                    f'(Decl Box "box{i}" -1 4)',
                    f'(Decl Rec "alias{i}" -1 {fmt})']
        globals_.append(f'(GDecl Word "kept{i}" -1 4 0 Foam)')
        record, word, box, alias = [f'(Loc {4*i+j})' for j in range(4)]
        statements += [f'(Set {record} (RNew {fmt}))',
                       f'(Set (Glo {i+2}) (Cast Word {record}))']
        for j in range(count):
            statements.append(f'(Set (RElt {fmt} {record} {j}) (SInt {42+j}))')
        statements += [f'(Set {word} (Cast Word {record}))',
                       f'(Set {alias} (Cast Rec {word}))',
                       f'(Set {box} (BCall BoxRec {alias}))',
                       f'(Set {alias} (BCall UnboxRec {box}))']
        checks += [f'(BCall IsBoxRec {box})',
                   f'(BCall BoolNot (BCall IsBoxPair {box}))',
                   f'(BCall PtrEQ (Cast Ptr {alias}) (Cast Ptr {record}))',
                   # Box is not directly bitcastable to Ptr. Transport through
                   # its opaque Word representation before comparing identities.
                   f'(BCall PtrEQ (Cast Ptr (Cast Word {box})) '
                   f'(Cast Ptr (Cast Word (BCall BoxRec {record}))))',
                   f'(BCall PtrNE (Cast Ptr {record}) (Cast Ptr (RNew {fmt})))']
        for j in range(count):
            checks.append(f'(BCall SIntEQ (RElt {fmt} {alias} {j}) (SInt {42+j}))')
    checks.append('(BCall BoolNot (BCall IsBoxRec (BCall BoxPair '
                  '(BCall Pair_New (BCall BoxBits32 (Bits32 0 0 0 0)) '
                  '(BCall BoxBits32 (Bits32 1 0 0 0))))))')
    for i in (20, 21):
        locals_.append(f'(Decl Rec "numericTag{i}" -1 8)')
        statements.append(f'(Set (Loc {i}) (RNew 8))')
        for field, value in enumerate((7, 5, 0)):
            statements.append(f'(Set (RElt 8 (Loc {i}) {field}) (SInt {value}))')
    checks.append('(BCall PtrNE (Cast Ptr (Loc 20)) (Cast Ptr (Loc 21)))')
    statements.append('(BCall StoForceGC)')
    return helper.unit(statements, checks, locals=' '.join(locals_),
                       formats=formats, globals=' '.join(globals_),
                       definitions=' '.join(f'(Def (Glo {i+2}) (Cast Word (SInt 0)))'
                                            for i in range(5))), len(checks)
