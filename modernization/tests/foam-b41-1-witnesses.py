#!/usr/bin/env python3
# foam-b41-1-witnesses.py: B41.1: unchanged production optimizer
# observations, not correctness passes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.1: unchanged production optimizer observations, not correctness passes."""
import importlib.util
import re
from pathlib import Path


def witnesses(src, out, run, check, driver):
    spec=importlib.util.spec_from_file_location('optimizer_fixtures',src/'modernization/tests/foam-scalar-optimizer-regression.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    observations={}
    def execute(name, text, stage):
        work=out/name;work.mkdir();(work/'input.fm').write_text(text)
        rc,so,_=run('production-pass',[driver,stage,'input.fm','output.fm','3'],work)
        audit=rc==0 and 'AUDIT 1' in so
        check('witness-audit/'+name,audit)
        result=(work/'output.fm').read_text() if (work/'output.fm').exists() else ''
        return result
    for op,expected in [('EQ',0),('NE',1),('LT',1)]:
        text=module.unit(f'(Set (Glo 1) (Cast SInt (BCall Char{op} (Char 65) (Char 66))))')
        after=execute('char-'+op,text,'cfold')
        values=re.findall(r'\(Bool\s+([01])\)',after)
        observed=int(values[0]) if len(values)==1 else None
        observations['char-'+op]=dict(observed=observed,expected=expected,known_defect=observed!=expected)
        check('witness-observation/char-'+op,observed=={'EQ':1,'NE':0,'LT':0}[op])
    for truth in (0,1):
        for label,cond in [('legacy',f'(BCall SIntEQ (SInt 5) (SInt {5 if truth else 6}))'),
                           ('modern',f'(Cast Bool (BCall Int32_EQ (Bits32 5 0 0 0) (Bits32 {5 if truth else 6} 0 0 0)))'),
                           ('bits1',f'(Cast Bool (Bits1 {truth}))')]:
            text=module.unit(f'(If {cond} 0) (Set (Glo 1) (SInt 11)) (Goto 1) (Label 0) (Set (Glo 1) (SInt 22)) (Label 1)').replace('(Prog 0 0 NOp','(Prog 0 2 NOp',1)
            after=execute(f'branch-{label}-{truth}',text,'pipeline')
            count=after.count('(If')
            observations[f'branch-{label}-{truth}']=dict(remaining_If=count,expected_If=0,known_gap=count!=0,responsible='cfold evaluation -> peepIf -> jflow/CFG cleanup')
            check(f'witness-observation/branch-{label}-{truth}',count==(0 if label=='legacy' else 1))
        for label,discriminant in [('legacy',f'(SInt {truth})'),('modern',f'(Cast SInt (Bits64 {truth} 0 0 0 0 0 0 0))')]:
            text=module.unit(f'(Select {discriminant} 0 1) (Label 0) (Set (Glo 1) (SInt 11)) (Goto 2) (Label 1) (Set (Glo 1) (SInt 22)) (Label 2)').replace('(Prog 0 0 NOp','(Prog 0 3 NOp',1)
            after=execute(f'select-{label}-{truth}',text,'peep');count=after.count('(Select')
            observations[f'select-{label}-{truth}']=dict(remaining_Select=count,expected_Select=0,known_gap=count!=0)
            check(f'witness-observation/select-{label}-{truth}',count==(0 if label=='legacy' else 1))
    base=(src/'modernization/tests/foam-b41-1-array.fm').read_text()
    for label in ('legacy','modern'):
        text=base if label=='legacy' else base.replace('(ANew Word (SInt 4))','(ANew Word (Cast SInt (Bits64 4 0 0 0 0 0 0 0)))')
        for stage in ('emerg','pipeline'):
            after=execute(f'array-{label}-{stage}',text,stage)
            count=len(re.findall(r'\((?:ANew|RNew|PushEnv)\b',after))
            observations[f'array-{label}-{stage}']=dict(remaining_allocations=count,expected=0,known_gap=count!=0,mechanism='B41.5 typed extent/index repair; original B41.1 evidence retains the failure')
            check(f'witness-observation/array-{label}-{stage}',count==0)
    after=execute('strict-selfdiv',(src/'modernization/tests/foam-b41-1-selfdiv.fm').read_text(),'peep')
    observed='DFloDivide' not in after and bool(re.search(r'\(DFlo\s+1(?:\.0*)?(?:e\+?0+)?\)',after,re.I))
    observations['strict-selfdiv']=dict(rewritten_to_one=observed,expected='retain division without finite/nonzero and exception proofs',known_defect=observed,counterexamples=['+0','-0','NaN','+Inf','-Inf'])
    check('witness-observation/strict-selfdiv',observed)
    return observations
