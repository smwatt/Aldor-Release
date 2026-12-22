#!/usr/bin/env python3
# foam-legacy-corpus.py: Reviewed Build 38 legacy vectors. Live compiler
# metadata supplies the inventory.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Reviewed Build 38 legacy vectors. Live compiler metadata supplies the inventory.

Case definitions and rendering adapted from the user-supplied
Aldor-Build38-FOAM-Builtin-Tests/build38_foam_builtin_corpus.py (draft v1).
The original ZIP is retained outside the source distribution as provenance.
Static references are never reported as executed coverage.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
from decimal import Decimal, localcontext
import json,re
from pathlib import Path

@dataclass
class Case:
    label: str
    expression: str
    kind: str
    expected: str
    tier: str
    reason: str = ''

cases: list[Case] = []

def call(name: str, *args: str) -> str:
    return '(BCall ' + ' '.join((name, *args)) + ')'
def lit(typ: str, value: str | int | float) -> str:
    return f'({typ} {value})'
def check(label: str, expression: str, kind: str, expected: str | int | float,
          tier: str='extended', reason: str=''):
    cases.append(Case(label, expression, kind, str(expected), tier, reason))

def b(label, expr, val=True, tier='extended'):
    check(label, expr, 'Bool', 'true' if val else 'false', tier)
def si(label, expr, val, tier='extended'):
    check(label, expr, 'SInt', val, tier)
def bi(label, expr, val, tier='extended'):
    check(label, expr, 'BInt', val, tier)
def fl(label, expr, val, typ='SFlo', tier='extended'):
    check(label, expr, typ, val, tier)
def cc(label, expr, ordinal, tier='extended'):
    check(label, expr, 'Char', ordinal, tier)

# Ordinary Boolean operations, including false results (not just tautologies).
b('BoolFalse',call('BoolFalse'),False,'core')
b('BoolTrue',call('BoolTrue'),True,'core')
b('BoolNot',call('BoolNot',call('BoolTrue')),False,'core')
b('BoolAnd',call('BoolAnd',lit('Bool',1),lit('Bool',0)),False,'core')
b('BoolAnd-true',call('BoolAnd',lit('Bool',1),lit('Bool',1)),True,'core')
b('BoolOr',call('BoolOr',lit('Bool',0),lit('Bool',1)),True,'core')
b('BoolEQ',call('BoolEQ',lit('Bool',0),lit('Bool',1)),False,'core')
b('BoolNE',call('BoolNE',lit('Bool',0),lit('Bool',1)),True,'core')

# Character byte semantics (ASCII-only, independent of locale-dependent casing).
si('CharSpace',call('CharOrd',call('CharSpace')),32,'core')
si('CharNewline',call('CharOrd',call('CharNewline')),10,'core')
si('CharTab',call('CharOrd',call('CharTab')),9)
si('CharMin',call('CharOrd',call('CharMin')),0)
b('CharIsDigit',call('CharIsDigit',lit('Char',55)),True,'core')
b('CharIsDigit-negative',call('CharIsDigit',lit('Char',65)),False,'core')
b('CharIsLetter',call('CharIsLetter',lit('Char',103)),True,'core')
b('CharEQ',call('CharEQ',lit('Char',81),lit('Char',81)),True,'core')
b('CharNE',call('CharNE',lit('Char',81),lit('Char',82)),True,'core')
b('CharLT',call('CharLT',lit('Char',81),lit('Char',82)),True,'core')
b('CharLE',call('CharLE',lit('Char',81),lit('Char',81)),True,'core')
cc('CharLower',call('CharLower',lit('Char',81)),113,'core')
cc('CharUpper',call('CharUpper',lit('Char',113)),81,'core')
cc('CharNum',call('CharNum',lit('SInt',65)),65,'core')

# Legacy Byte/HInt constructors and conversions.
for typ, op, v in [('Byte','Byte0',0),('Byte','Byte1',1),('Byte','ByteMin',0),('Byte','ByteMax',255),
                  ('HInt','HInt0',0),('HInt','HInt1',1),('HInt','HIntMin',-32768),('HInt','HIntMax',32767)]:
    si(op,call(f'{typ}ToSInt',call(op)),v)
si('ByteToSInt',call('ByteToSInt',lit('Byte',217)),217,'core')
si('SIntToByte',call('ByteToSInt',call('SIntToByte',lit('SInt',217))),217,'core')
si('HIntToSInt',call('HIntToSInt',lit('HInt',-2345)),-2345,'core')
si('SIntToHInt',call('HIntToSInt',call('SIntToHInt',lit('SInt',-2345))),-2345,'core')

# SInt algebra: numerical checks against independently determined results.
for name, x, result, tier in [
  ('SInt0', [],0,'core'), ('SInt1',[],1,'core'),
  ('SIntNegate',[lit('SInt', 13)],-13,'core'),
  ('SIntPrev',[lit('SInt',13)],12,'core'), ('SIntNext',[lit('SInt',-7)],-6,'core'),
  ('SIntPlus',[lit('SInt',19),lit('SInt',23)],42,'core'),
  ('SIntMinus',[lit('SInt',19),lit('SInt',23)],-4,'core'),
  ('SIntTimes',[lit('SInt',-7),lit('SInt',6)],-42,'core'),
  ('SIntTimesPlus',[lit('SInt',-7),lit('SInt',6),lit('SInt',15)],-27,'core'),
  ('SIntMod',[lit('SInt',-13),lit('SInt',-5)],2,'core'),
  ('SIntQuo',[lit('SInt',-13),lit('SInt',5)],-2,'core'),
  ('SIntRem',[lit('SInt',-13),lit('SInt',5)],-3,'core'),
  ('SIntGcd',[lit('SInt',84),lit('SInt',30)],6,'core'),
  ('SIntPlusMod',[lit('SInt',12),lit('SInt',16),lit('SInt',17)],11,'extended'),
  ('SIntMinusMod',[lit('SInt',16),lit('SInt',12),lit('SInt',17)],4,'extended'),
  ('SIntTimesMod',[lit('SInt',12),lit('SInt',16),lit('SInt',17)],5,'extended'),
  ('SIntLength',[lit('SInt',99)],7,'extended'),
  ('SIntShiftUp',[lit('SInt',3),lit('SInt',4)],48,'core'),
  ('SIntShiftDn',[lit('SInt',99),lit('SInt',2)],24,'core'),
  ('SIntNot',[lit('SInt',14)],-15,'core'),
  ('SIntAnd',[lit('SInt',42),lit('SInt',15)],10,'core'),
  ('SIntOr',[lit('SInt',42),lit('SInt',15)],47,'core'),
  ('SIntXOr',[lit('SInt',42),lit('SInt',15)],37,'extended')
]:
    si(name,call(name,*x),result,tier)

for name, args, value, tier in [
 ('SIntIsZero',[-9],False,'core'),('SIntIsNeg',[-9],True,'core'),
 ('SIntIsPos',[9],True,'core'),('SIntIsEven',[42],True,'core'),
 ('SIntIsOdd',[43],True,'core'),('SIntEQ',[23,23],True,'core'),
 ('SIntNE',[23,24],True,'core'),('SIntLT',[-8,3],True,'core'),
 ('SIntLE',[23,23],True,'core'),('SIntBit',[42,3],True,'extended')]:
    b(name,call(name,*[lit('SInt',i) for i in args]),value,tier)

# Boundary property avoids assuming whether SInt is 32-bit or 64-bit.
si('SIntMin+1',call('SIntPlus',call('SIntMin'),lit('SInt',1)),
   -9223372036854775807,'arch64')  # LP64 reference; SBCL hosted FIXNUM differs
# This test is never part of the default portable suite.
b('SIntMax-boundary',call('SIntLT',lit('SInt',0),call('SIntMax')),True)
b('SIntMin-boundary',call('SIntLT',call('SIntMin'),lit('SInt',0)),True)

# BInt, including genuinely non-trivial powers and signed division.
for name, args, val, tier in [
 ('BInt0',[],0,'core'), ('BInt1',[],1,'core'),
 ('BIntNegate',[12],-12,'core'), ('BIntPrev',[12],11,'core'),
 ('BIntNext',[-12],-11,'core'), ('BIntPlus',[1234,8765],9999,'core'),
 ('BIntMinus',[1234,8765],-7531,'core'),
 ('BIntTimes',[1234,56],69104,'core'),
 ('BIntTimesPlus',[1234,56,17],69121,'core'),
 ('BIntMod',[-13,-5],2,'core'),
 ('BIntQuo',[-13,5],-2,'core'), ('BIntRem',[-13,5],-3,'core'),
 ('BIntGcd',[462,1071],21,'core'),
 ('BIntSIPower',[3,7],2187,'extended'),
 ('BIntBIPower',[2,10],1024,'extended'),
 ('BIntPowerMod',[7,5,13],pow(7,5,13),'extended'),
 ('BIntShiftUp',[123,4],1968,'core'), ('BIntShiftDn',[123,3],15,'core'),
]:
    arg_types=['BInt']*len(args)
    if name in ('BIntShiftUp','BIntShiftDn','BIntSIPower'):
        arg_types[-1]='SInt'
    bi(name,call(name,*[lit(t,v) for t,v in zip(arg_types,args)]),val,tier)
si('BIntLength',call('BIntLength',lit('BInt',1025)),11,'extended')
for name, args, value in [
 ('BIntIsZero',[7],False), ('BIntIsNeg',[-10],True),
 ('BIntIsPos',[10],True),('BIntIsEven',[42],True),
 ('BIntIsOdd',[43],True),('BIntEQ',[19,19],True),
 ('BIntNE',[19,20],True),('BIntLT',[-19,20],True),
 ('BIntLE',[20,20],True)]:
    b(name,call(name,*[lit('BInt',v) for v in args]),value,'core')
b('BIntBit',call('BIntBit',lit('BInt',42),lit('SInt',3)),True)
si('SIntToBInt',call('BIntToSInt',call('SIntToBInt',lit('SInt',-12345))),-12345,'core')
si('BIntToSInt',call('BIntToSInt',lit('BInt',-12345)),-12345,'core')

# Cross-format and exact small floating tests.
for ftype in ('SFlo','DFlo'):
    pre=ftype
    for name,args,val in [
        ('0',[],0.0), ('1',[],1.0),
        ('Negate',[lit(ftype,'3.5')],'-3.5'),
        ('Plus',[lit(ftype,'3.5'),lit(ftype,'2.25')],'5.75'),
        ('Minus',[lit(ftype,'3.5'),lit(ftype,'2.25')],'1.25'),
        ('Times',[lit(ftype,'3.5'),lit(ftype,'2.25')],'7.875'),
        ('TimesPlus',[lit(ftype,'3.5'),lit(ftype,'2.25'),lit(ftype,'0.125')],'8.0'),
        ('Divide',[lit(ftype,'7.5'),lit(ftype,'2.5')],'3.0')]:
        fl(pre+name,call(pre+name,*args),val,ftype)
    for name,args,v in [
        ('IsZero',['0.0'],True),('IsNeg',['-3.5'],True),('IsPos',['3.5'],True),
        ('EQ',['3.5','3.5'],True),('NE',['3.5','2.5'],True),
        ('LT',['2.5','3.5'],True),('LE',['3.5','3.5'],True)]:
        b(pre+name,call(pre+name,*[lit(ftype,w) for w in args]),v)
    b(pre+'Min',call(pre+'IsPos',call(pre+'Min')),True)
    b(pre+'Max',call(pre+'IsPos',call(pre+'Max')),True)
    b(pre+'Epsilon',call(pre+'LT',call(pre+'1'),call(pre+'Plus',call(pre+'1'),call(pre+'Epsilon'))),True)
    b(pre+'Next-exact',call(pre+'EQ',call(pre+'Next',call(pre+'1')),
                  call(pre+'Plus',call(pre+'1'),call(pre+'Epsilon'))),True,'strict-float')
    b(pre+'Prev-exact',call(pre+'LT',call(pre+'Prev',call(pre+'1')),call(pre+'1')),True,'strict-float')
    fl(pre+'RPlus',call(pre+'RPlus',lit(ftype,'1.25'),lit(ftype,'0.5'),call('RoundNearest')),'1.75',ftype,'rounding')
    fl(pre+'RMinus',call(pre+'RMinus',lit(ftype,'1.25'),lit(ftype,'0.5'),call('RoundNearest')),'0.75',ftype,'rounding')
    fl(pre+'RTimes',call(pre+'RTimes',lit(ftype,'1.25'),lit(ftype,'2.0'),call('RoundNearest')),'2.5',ftype,'rounding')
    fl(pre+'RTimesPlus',call(pre+'RTimesPlus',lit(ftype,'1.25'),lit(ftype,'2.0'),lit(ftype,'0.5'),call('RoundNearest')),'3.0',ftype,'rounding')
    fl(pre+'RDivide',call(pre+'RDivide',lit(ftype,'2.5'),lit(ftype,'2.0'),call('RoundNearest')),'1.25',ftype,'rounding')

fl('SFloToDFlo',call('SFloToDFlo',lit('SFlo','3.25')),'3.25','DFlo')
# Exact binary32 widening and binary64-to-binary32 ties-to-even boundaries.
fl('SFloToDFlo-next-after-one',
   call('SFloToDFlo',lit('SFlo','1.00000011920928955078125')),
   '1.00000011920928955078125','DFlo')
fl('SFloToDFlo-min-subnormal',
   call('SFloToDFlo',lit('SFlo','1.401298464324817070923729583289916131280e-45')),
   '1.401298464324817070923729583289916131280e-45','DFlo')
fl('DFloToSFlo',call('DFloToSFlo',lit('DFlo','3.25')),'3.25','SFlo')
fl('DFloToSFlo-half-even-lower',
   call('DFloToSFlo',lit('DFlo','1.000000059604644775390625')),
   '1.0','SFlo')
fl('DFloToSFlo-half-even-upper',
   call('DFloToSFlo',lit('DFlo','1.000000178813934326171875')),
   '1.0000002384185791015625','SFlo')
fl('DFloToSFlo-half-even-negative',
   call('DFloToSFlo',lit('DFlo','-1.000000059604644775390625')),
   '-1.0','SFlo')

def bit_pattern(width, value):
    return f'({"Bits"+str(width)} ' + ' '.join(str((value>>(8*i))&255) for i in range(width//8)) + ')'
def bitcast_float(typ, width, value):
    return f'(Cast {typ} {bit_pattern(width,value)})'
def same_float_bits(label, typ, width, expression, expected):
    b(label, f'(BitsOp Bits1 4 (Cast Bits{width} {expression}) {bit_pattern(width,expected)})')

# Exact bit-level conversion edges. NaN payloads are intentionally not compared.
same_float_bits('SFloToDFlo-positive-zero-bits','SFlo',64,
                call('SFloToDFlo',bitcast_float('SFlo',32,0)),0)
same_float_bits('SFloToDFlo-negative-zero-bits','SFlo',64,
                call('SFloToDFlo',bitcast_float('SFlo',32,0x80000000)),0x8000000000000000)
same_float_bits('SFloToDFlo-min-subnormal-bits','SFlo',64,
                call('SFloToDFlo',bitcast_float('SFlo',32,1)),0x36a0000000000000)
same_float_bits('SFloToDFlo-min-normal-bits','SFlo',64,
                call('SFloToDFlo',bitcast_float('SFlo',32,0x00800000)),0x3810000000000000)
same_float_bits('SFloToDFlo-max-finite-bits','SFlo',64,
                call('SFloToDFlo',bitcast_float('SFlo',32,0x7f7fffff)),0x47efffffe0000000)
same_float_bits('SFloToDFlo-negative-max-finite-bits','SFlo',64,
                call('SFloToDFlo',bitcast_float('SFlo',32,0xff7fffff)),0xc7efffffe0000000)
same_float_bits('DFloToSFlo-positive-zero-bits','DFlo',32,
                call('DFloToSFlo',bitcast_float('DFlo',64,0)),0)
same_float_bits('DFloToSFlo-negative-zero-bits','DFlo',32,
                call('DFloToSFlo',bitcast_float('DFlo',64,0x8000000000000000)),0x80000000)
same_float_bits('DFloToSFlo-min-subnormal-underflow','DFlo',32,
                call('DFloToSFlo',bitcast_float('DFlo',64,1)),0)
same_float_bits('DFloToSFlo-negative-subnormal-underflow','DFlo',32,
                call('DFloToSFlo',bitcast_float('DFlo',64,0x8000000000000001)),0x80000000)
same_float_bits('DFloToSFlo-min-subnormal-exact','DFlo',32,
                call('DFloToSFlo',bitcast_float('DFlo',64,0x36a0000000000000)),1)
same_float_bits('DFloToSFlo-min-normal-exact','DFlo',32,
                call('DFloToSFlo',bitcast_float('DFlo',64,0x3810000000000000)),0x00800000)
same_float_bits('DFloToSFlo-max-finite-exact','DFlo',32,
                call('DFloToSFlo',bitcast_float('DFlo',64,0x47efffffe0000000)),0x7f7fffff)
same_float_bits('DFloToSFlo-positive-infinity','DFlo',32,
                call('DFloToSFlo',bitcast_float('DFlo',64,0x7ff0000000000000)),0x7f800000)
same_float_bits('DFloToSFlo-negative-infinity','DFlo',32,
                call('DFloToSFlo',bitcast_float('DFlo',64,0xfff0000000000000)),0xff800000)
def nan_bit_classification(label, typ, src_width, dst_width, expression):
    converted=call('SFloToDFlo' if src_width==32 else 'DFloToSFlo',expression)
    raw=f'(Cast Bits{dst_width} {converted})'
    ebits=8 if dst_width==32 else 11
    fbits=dst_width-ebits-1
    exponent=((1<<ebits)-1)<<fbits
    fraction=(1<<fbits)-1
    exp_is_ones=f'(Cast Bool (BitsOp Bits1 4 (BitsOp Bits{dst_width} 0 {raw} {bit_pattern(dst_width,exponent)}) {bit_pattern(dst_width,exponent)}))'
    frac_zero=f'(Cast Bool (BitsOp Bits1 4 (BitsOp Bits{dst_width} 0 {raw} {bit_pattern(dst_width,fraction)}) {bit_pattern(dst_width,0)}))'
    frac_nonzero=f'(BCall BoolNot {frac_zero})'
    b(label, f'(BCall BoolAnd {exp_is_ones} {frac_nonzero})')

nan_bit_classification('SFloToDFlo-qnan-classification','SFlo',32,64,
                       bitcast_float('SFlo',32,0x7fc00001))
nan_bit_classification('DFloToSFlo-qnan-classification','DFlo',64,32,
                       bitcast_float('DFlo',64,0x7ff8000000000001))
fl('SIntToSFlo',call('SIntToSFlo',lit('SInt',127)),'127.0','SFlo')
fl('SIntToDFlo',call('SIntToDFlo',lit('SInt',127)),'127.0','DFlo')
fl('BIntToSFlo',call('BIntToSFlo',lit('BInt',127)),'127.0','SFlo')
fl('BIntToDFlo',call('BIntToDFlo',lit('BInt',127)),'127.0','DFlo')

# Pointer nil and identity checks (does not reinterpret arbitrary managed data).
b('PtrIsNil',call('PtrIsNil',call('PtrNil')),True,'core')
b('PtrEQ',call('PtrEQ',call('PtrNil'),call('PtrNil')),True,'core')
b('PtrNE',call('PtrNE',call('PtrNil'),call('PtrNil')),False,'core')
b('PtrMagicEQ',call('PtrMagicEQ',call('PtrNil'),call('PtrNil')),True,'extended')

# Legacy SInt conversion and hash result have independent fixed-width oracle.
def signed32(u):
    u &= 0xffffffff
    return u if u < 0x80000000 else u - 0x100000000
si('AldorHash32Combine',call('AldorHash32Combine',lit('SInt',42),lit('SInt',99)),
   signed32(((42 ^ 99) * 16777619)))

# Historical directed-rounding constants have fixed, distinct numeric codes.
for name, value in [('RoundZero',0),('RoundNearest',1),('RoundUp',2),
                    ('RoundDown',3),('RoundDontCare',4)]:
    si(name,call(name),value,'rounding')
for prefix,ftype in [('SFlo','SFlo'),('DFlo','DFlo')]:
    bi(prefix+'Truncate',call(prefix+'Truncate',lit(ftype,'-3.75')),-3,'rounding')
    fl(prefix+'Fraction',call(prefix+'Fraction',lit(ftype,'-3.75')),
       '-0.75',ftype,'rounding')
    bi(prefix+'Round',call(prefix+'Round',lit(ftype,'3.75'),call('RoundZero')),
       3,'rounding')
# Strict legacy byte Character predicates, intentionally red if the Scheme
# runtime performs case-insensitive comparisons or accepts >8-bit Char.
si('CharMax',call('CharOrd',call('CharMax')),255,'strict-char')
b('CharEQ-case',call('CharEQ',lit('Char',65),lit('Char',97)),False,'strict-char')
b('CharLT-case',call('CharLT',lit('Char',90),lit('Char',97)),True,'strict-char')

# Every old type query has at least a representation-distinctness test.
for typ in ('Int8','Int16','Int32','Int64','Int128','Nil','Char','Bool','Byte',
            'HInt','SInt','BInt','SFlo','DFlo','Word','Clos','Ptr','Rec','Arr','TR'):
    comparison = 'DFlo' if typ=='SInt' else 'SInt'
    b('Type'+typ+'-distinct',call('SIntNE',call('Type'+typ),call('Type'+comparison)),
      True,'metadata')
si('SizeOfNil-vs-Ptr',call('SIntMinus',call('SizeOfNil'),call('SizeOfPtr')),
   0,'metadata')
# RawRepSize rounds the size of a representation to the Word boundary.
# SInt and Word are both one Word under the current LP64 compatibility ABI.
si('RawRepSize',call('SIntMinus',call('RawRepSize',call('TypeSInt')),
                      call('SizeOfWord')),0,'metadata')


# Portable metadata properties: use meaningful distinctness, not x==x.
b('TypeSInt-vs-DFlo',call('SIntNE',call('TypeSInt'),call('TypeDFlo')),True,'metadata')
b('TypeBool-vs-Char',call('SIntNE',call('TypeBool'),call('TypeChar')),True,'metadata')
for n in ['Int8','Int16','Int32','Int64','Int128','Char','Bool','Byte','HInt','SInt','BInt',
          'SFlo','DFlo','Word','Clos','Ptr','Rec','Arr','TR']:
    b('SizeOf'+n,call('SIntLT',lit('SInt',0),call('SizeOf'+n)),True,'metadata')

def render_predicate(c: Case) -> str:
    if c.kind=='Bool':
        return c.expression if c.expected=='true' else call('BoolNot',c.expression)
    if c.kind == 'Char':
        return call('SIntEQ',call('CharOrd',c.expression),lit('SInt',c.expected))
    if c.kind in ('SInt','BInt','SFlo','DFlo'):
        return call(c.kind+'EQ',c.expression,lit(c.kind,c.expected))
    raise ValueError(c.kind)


def program(checks: list[Case], filename: str) -> tuple[str, list[tuple[int,str,str]]]:
    seq=[]; met=[]
    # Use every check's unique failure number in the Halt operand.
    for i,c in enumerate(checks,1):
        label=i+99
        seq += [f'     ; {i:03d} {c.label}', f'     (If {render_predicate(c)} {label})',
                f'     (BCall Halt (SInt {i})) (Label {label})']
        met.append((i,c.label,c.tier))
    seq += ['     (Set (Glo 1) (SInt 42))', '     (Return (Values))']
    src = f'''(Unit
 (DFmt
  (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init)
                 (GDecl SInt "answer" -1 4 0 Foam))
  (DDecl Consts (Decl Prog "smoke" -1 4))
  (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
 (DDef
  (Def (Const 0)
   (Prog 0 {100+len(checks)} NOp 0 8192 0 0 0
    (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
    (Seq
{chr(10).join(seq)})))
  (Def (Glo 0) (Clos (Env 0) (Const 0)))
  (Def (Glo 1) (SInt 0))))
'''
    return src,met



def special_fixture(name: str, decls: str, locals_: list[tuple[str,str]], seq: list[str],
                    label_count: int = 140) -> str:
    locs=' '.join(f'(Decl {ty} "{nam}" -1 4)' for ty,nam in locals_)
    return f'''(Unit
 (DFmt
  (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "answer" -1 4 0 Foam))
  (DDecl Consts (Decl Prog "smoke" -1 4))
  (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)
  {decls})
 (DDef
  (Def (Const 0)
   (Prog 0 {label_count} NOp 0 8192 0 0 0
    (DDecl Params) (DDecl Locals {locs}) (DFluid) (DEnv 4)
    (Seq
     {chr(10).join(seq)}
     (Set (Glo 1) (SInt 42)) (Return (Values)))))
  (Def (Glo 0) (Clos (Env 0) (Const 0)))
  (Def (Glo 1) (SInt 0))))
'''


def sequence_checks(pairs: list[tuple[str,str]]) -> list[str]:
    result=[]
    for n,(op,predicate) in enumerate(pairs,1):
        label=n+99
        result += [f'; {n}: {op}', f'(If {predicate} {label})',
                   f'(BCall Halt (SInt {n})) (Label {label})']
    return result


for value in (-32768,-1,0,32767):
    si('HIntToSInt-boundary-'+str(value),call('HIntToSInt',lit('HInt',value)),value)

# Additional formerly unreferenced legacy arithmetic and platform vectors.
b('BIntIsSingle-small',call('BIntIsSingle','(BInt 123)'),True)
b('BIntIsSingle-large',call('BIntIsSingle','(BInt 1267650600228229401496703205376)'),False)
bi('BIntShiftRem-positive',call('BIntShiftRem','(BInt 123)','(SInt 4)'),11)
bi('BIntShiftRem-large',call('BIntShiftRem','(BInt 1267650600228229401496703205499)','(SInt 4)'),11)
bi('BIntShiftRem-large-width',call('BIntShiftRem','(BInt 1267650600228229401496703205499)','(SInt 80)'),123)
bi('BIntShiftRem-over-width',call('BIntShiftRem','(BInt 123)','(SInt 100)'),123)
bi('BIntShiftRem-zero-width',call('BIntShiftRem','(BInt 1267650600228229401496703205499)','(SInt 0)'),0)
si('PlatformRTE',call('PlatformRTE'),1)
si('PlatformOS-posix',call('PlatformOS'),1000)

# D011 exact expression oracle, distinct from ordinary double rounding.
fl('SFloTimesPlus-fused-cancellation',
   call('SFloTimesPlus',lit('SFlo','1.00000011920928955078125'),
        lit('SFlo','0.99999988079071044921875'),lit('SFlo','-1.0')),
   '-1.421085471520200371742249e-14','SFlo')
fl('DFloTimesPlus-fused-cancellation',
   call('DFloTimesPlus',lit('DFlo','1.000000000000000222044605'),
        lit('DFlo','0.999999999999999777955395'),lit('DFlo','-1.0')),
   '-4.930380657631323783823304e-32','DFlo')

# Append new controls without renumbering the established fixture names.
for ftype in ('SFlo','DFlo'):
    pre=ftype
    # Exact (1+2^-p)*(1-2^-p)-1 = -2^(-2*p). The intermediate
    # product rounds to one if cancellation is prematurely discarded.
    p=23 if ftype=='SFlo' else 52
    with localcontext() as context:
        context.prec=200
        power=Decimal(2)**(-p)
        x,y,expected=str(1+power),str(1-power),str(-(power*power))
    fl(pre+'RTimesPlus-cancellation',call(pre+'RTimesPlus',lit(ftype,x),lit(ftype,y),
       lit(ftype,'-1.0'),call('RoundNearest')),expected,ftype,'rounding')

# RTE identifies the executing backend, unlike arithmetic answers. The native
# enum assigns C=1, Common Lisp=2; Scheme retains its established fallback 0.
# Keep exact independent assertions, rather than accepting a union of values.
platform_rte = {'SBCL': '2', 'Guile': '0'}

def generate(registry,out,batch_size=1):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);live={r['name']:r for r in registry if r['namespace']=='legacy'}
    # The original 263 ordinals remain frozen by foam-opcode-ordinals.inc.
    # Build39 added 50 Box/Pair/Arr/Het/Gar operations without renumbering them.
    transport={'RepCellLow','RepCellHigh','RepCellJoin','DataBufferPrepare',
               'DataBufferEnsure','DataBufferGet','DataBufferSet','DataBufferCapture','DataCall'}
    # REP1's pure target queries are qualified by the registered rep1-queries
    # suite in C/interpreter and real SBCL/Guile source/compiled execution.
    # They add no historical arithmetic cases and do not change old coverage.
    parameters={'SFixBits','SFloBits'}
    assert len(live)==329+len(parameters) and transport|parameters<=set(live)
    historical=set(live)-transport-parameters
    assert len(historical)==320
    # These new control operations have real scalar C/D tests in the RepCell
    # and dependent-DataType suites. Keep every historical arithmetic cell.
    assert sum(not op.startswith("Host") and op not in {"TryBoxIData","UnboxIData","IsBoxIData"} for op in historical)==313
    fixtures=[]
    batches={}
    for index,c in enumerate(cases):
        if c.tier=='arch64':continue # Hosted SInt is deliberately not native long.
        ops=sorted(set(re.findall(r'\(BCall\s+(\w+)',c.expression)))
        assert all(op in live for op in ops),ops
        restrictions={}
        key=('PlatformRTE' in ops,)
        prior=batches.get(key)
        if prior is not None and len(prior['checks'])<batch_size:
            name=prior['name']
        else:
            name=f'legacy-{index:03d}-{c.label}'
            prior=dict(name=name,kind='legacy',cases=[],assertions=0,restrictions=restrictions,checks=[])
            batches[key]=prior;fixtures.append(prior)
        prior['checks'].append(c);prior['assertions']+=1
        tests=[dict(id=f'legacy/{live[op]["selector"]}/{c.label}',namespace='legacy',selector=live[op]['selector'],name=op,operands=c.expression,expected=c.expected,fixture=name,approximate=False) for op in ops]
        prior['cases'].extend(tests)
    for fixture in fixtures:
        checks=fixture.pop('checks')
        (out/(fixture['name']+'.fm')).write_text(program(checks,fixture['name'])[0])
        if any(c.label=='PlatformRTE' for c in checks):
            fixture['backend_sources']={}
            fixture['backend_expected']=dict(platform_rte)
            for backend,expected in platform_rte.items():
                name=fixture['name']+'-'+backend+'.fm'
                adapted=[replace(c,expected=expected) if c.label=='PlatformRTE' else c for c in checks]
                (out/name).write_text(program(adapted,fixture['name'])[0])
                fixture['backend_sources'][backend]=name
    tests_dir=Path(__file__).parent
    for stem in ('multires','legacy-word','legacy-list','legacy-array-scan','float-parts','legacy-ptrcasts','gc','format-SFlo','format-DFlo','format-SInt','format-BInt','box-reference-additions','arr-rec-reference-liveness','het-reference-operations','gar-reference-operations'):
        name='legacy-special-'+stem
        text=(tests_dir/(('foam-' if stem.startswith(('arr-','het-','gar-')) else 'foam-legacy-')+stem+'.fm')).read_text()
        (out/(name+'.fm')).write_text(text)
        # Halt is assertion infrastructure, not executed by successful positive cases.
        ops=sorted(set(re.findall(r'\(BCall\s+(\w+)',text)) - {'Halt'})
        assert set(ops)<={r['name'] for r in registry},ops
        ops=[op for op in ops if op in live]
        restrictions={}
        tests=[dict(id=f'legacy/{live[op]["selector"]}/{stem}',namespace='legacy',selector=live[op]['selector'],name=op,operands='see isolated FOAM fixture',expected='independent assertions in fixture',fixture=name,approximate=False) for op in ops]
        fixtures.append(dict(name=name,kind='legacy',cases=tests,assertions=len(re.findall(r'\(BCall\s+Halt',text)),restrictions=restrictions))
    return fixtures
