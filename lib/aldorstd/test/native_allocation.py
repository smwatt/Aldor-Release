# native_allocation.py: Diagnostic allocator observer; mathematical native
# archives remain untouched.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Diagnostic allocator observer; mathematical native archives remain untouched.

Reuse the source-matched store.allocate instrumentation from the established
GenSciMark counter-runtime experiment. No timing or installed-runtime change.
"""
from pathlib import Path
import difflib,hashlib,os,shutil

def build_runtime(root,out,profile,run):
    src=Path(__file__).resolve().parents[3]/'aldor/src'
    work=out/'allocation-runtime';work.mkdir(exist_ok=True)
    original=(src/'sto_btree.c0').read_text();needle='allocate(unsigned code, ULong nbytes)\n{'
    assert original.count(needle)==1
    text=original.replace(needle,needle+'\n        g21AllocationObserved(code,nbytes);')
    anchor='ULong          stoBytesOwn;';assert text.count(anchor)==1
    text=text.replace(anchor,'extern void g21AllocationObserved(unsigned,unsigned long);\n'+anchor)
    (work/'sto_btree.c0').write_text(text);shutil.copyfile(src/'store.cpp',work/'store.cpp')
    (work/'instrumentation.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='production/sto_btree.c0',tofile='diagnostic/sto_btree.c0')))
    # Use the distribution's actual C++20/SDK/toolchain flags. Its library
    # destination is this diagnostic directory, never the installation.
    script=work/'build.sh';script.write_text('''#!/bin/bash
set -e
source "$ALDORROOT/toolbin/build-fns.sh"
export CFLAGS="-DFOAM_RTS -O -DNDEBUG"
export LIBPATH="$PWD"
set -x
compileCppIntoLib "$PWD/store" liballocation "-I$1"
''')
    run(work,'runtime-observer',['bash',script,src])
    result=run(work,'observer-object',['ar','p','liballocation.a','store.o'],binary=True)
    (work/'store.o').write_bytes(result.stdout)
    shutil.copyfile(root/'lib/libfoam.a',work/'libfoam.a')
    run(work,'replace-store',['ar','r','libfoam.a','store.o']);run(work,'index-store',['ranlib','libfoam.a'])
    import json
    (work/'provenance.json').write_text(json.dumps(dict(sourceStoreSHA256=hashlib.sha256((src/'store.cpp').read_bytes()).hexdigest(),sourceAllocatorSHA256=hashlib.sha256(original.encode()).hexdigest(),originalRuntimeSHA256=hashlib.sha256((root/'lib/libfoam.a').read_bytes()).hexdigest(),observedRuntimeSHA256=hashlib.sha256((work/'libfoam.a').read_bytes()).hexdigest(),profile=profile,buildHelperSHA256=hashlib.sha256((root/'toolbin/build-fns.sh').read_bytes()).hexdigest(),scope='One observer call at allocation request; unchanged policy, layout, root scan, and installed mathematical/native archives'),indent=2)+'\n')
    return work
