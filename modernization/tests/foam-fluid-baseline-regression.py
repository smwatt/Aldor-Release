#!/usr/bin/env python3
# foam-fluid-baseline-regression.py: Reject dormant, hybrid, stale and
# unverifiable instruction comparisons.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Reject dormant, hybrid, stale and unverifiable instruction comparisons."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    spec = importlib.util.spec_from_file_location('instructions', Path(__file__).with_name('foam-fluid-instructions.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    checks = 0
    with tempfile.TemporaryDirectory(prefix='instruction-baseline-regression-') as tmp:
        work = Path(tmp).resolve()
        src = work/'distro'; src.mkdir()
        (src/'input').write_text('original source\n')
        tool = work/'clang++'; tool.write_bytes(b'toolchain')
        root, prior = work/'current', work/'prior'
        for directory, data in ((root, b'candidate'), (prior, b'independent compiler')):
            for name in ('bin','include','lib','toolbin'):(directory/name).mkdir(parents=True)
            (directory/'bin/aldor').write_bytes(data)
        (root/'.aldor-build-profile').write_text('boxing=1\n')
        from instruction_compilers import inventory, PREFLUID_REVISION
        record = dict(optimization='-O2', c_optimization='-O2', boxing='1', exit=0,
                      source=str(src), source_sha256=inventory(src),
                      cxx=str(tool), cxx_sha256=hashlib.sha256(tool.read_bytes()).hexdigest(),
                      revision=PREFLUID_REVISION,
                      products={name:inventory(prior/name) for name in ('bin','include','lib','toolbin')})
        manifest=prior/'.aldor-instruction-compiler.json'
        def restore():manifest.write_text(json.dumps(record))
        restore()
        def select():return module.select_baseline(root,src,{'ALDOR_INSTRUCTION_BASELINE_ROOT':str(prior)})
        def reject(action, reason):
            nonlocal checks
            try:action()
            except ValueError as exc:assert reason in str(exc), str(exc)
            else:raise AssertionError('invalid comparison accepted')
            checks+=1
        assert select()[0]==prior;checks+=1
        reject(lambda:module.select_baseline(root,src,{'ALDOR_INSTRUCTION_BASELINE_ROOT':str(root)}),'independent predecessor')
        reject(lambda:module.select_baseline(root,src,{'ALDOR_INSTRUCTION_BASELINE_ROOT':str(work/'absent')}),'provenance missing')
        for key,value,reason in (('optimization','-O0','optimization/boxing'),
                                 ('c_optimization','-O0','complete C99/C++ optimization'),
                                 ('boxing','2','optimization/boxing'),
                                 ('exit',9,'optimization/boxing'),
                                 ('revision','a'*40,'pinned pre-fluid')):
            changed=dict(record);changed[key]=value;manifest.write_text(json.dumps(changed))
            reject(select,reason);restore()
        (prior/'bin/aldor').write_bytes(b'candidate');reject(select,'independent predecessor')
        (prior/'bin/aldor').write_bytes(b'changed');reject(select,'products differ')
        (prior/'bin/aldor').write_bytes(b'independent compiler')
        (prior/'include/stale.h').write_text('hybrid header');reject(select,'products differ')
        (prior/'include/stale.h').unlink()
        (src/'input').write_text('changed');reject(select,'source differs')
        (src/'input').write_text('original source\n')
        tool.write_bytes(b'changed tool');reject(select,'toolchain differs');tool.write_bytes(b'toolchain')
        # A valid complete predecessor still cannot stand in for the wrong
        # AO29 reader generation. Exercise the real selection boundary.
        from historical_reader import resolve as reader, REVISIONS
        distro = Path(__file__).resolve().parents[2]
        reader_record = dict(record, role='historical-reader', revision=
            subprocess.check_output(['git', '-C', str(distro.parent),
                'rev-parse', REVISIONS['frontend']], text=True).strip())
        manifest.write_text(json.dumps(reader_record))
        assert reader(distro, root, 'frontend', prior/'bin/aldor')[0] == prior
        checks += 1
        reject(lambda: reader(distro, root, 'nonassoc', prior/'bin/aldor'),
               'wrong historical reader provenance')
        reject(lambda: reader(distro, root, 'builtin', prior/'bin/aldor'),
               'wrong historical reader provenance')
        manifest.write_text(json.dumps(dict(reader_record, role='performance-baseline')))
        reject(lambda: reader(distro, root, 'frontend', prior/'bin/aldor'),
               'wrong historical reader provenance')
        restore()
        path=work/'trace.json'
        def trace(rc=0,stdout='count=1\n',stderr=''):
            return module.validate_trace(subprocess.CompletedProcess([],rc,stdout,stderr),path)
        reject(trace,'successful trace')
        path.write_text('[]');reject(trace,'empty or malformed')
        path.write_text('[{"pc":"0x1","function":"call","op":"ret","args":""}]')
        assert len(trace())==1;checks+=1
        reject(lambda:trace(rc=9),'successful trace')
        reject(lambda:trace(stderr='Traceback'),'successful trace')
        reject(lambda:trace(stdout='count=2\n'),'count differs')
    print(f'Instruction baseline/reader/trace integrity: {checks} PASS / 0 FAIL')


if __name__=='__main__':main()
