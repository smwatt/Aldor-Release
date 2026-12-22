#!/usr/bin/env python3
# hosted-runtime-identity-regression.py: Source-matched hosted inputs are
# required before executing any fixture.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Source-matched hosted inputs are required before executing any fixture."""
import shutil,tempfile,sys
from pathlib import Path
from hosted_runtime_inputs import verify,FILES


def main():
    source=Path(sys.argv[1]);out=Path(tempfile.mkdtemp(prefix='hosted-runtime-identity-'));root=out/'root';(root/'lib').mkdir(parents=True)
    for name in set(FILES['SBCL']+FILES['Guile']):shutil.copyfile(source/'aldor/lib/libfoam'/name,root/'lib'/name)
    count=0
    verify(root,source,['SBCL','Guile']);count+=1
    for backend,name in [('SBCL','foam_l.lsp'),('Guile','foam_s_primitives.scm')]:
        p=root/'lib'/name;old=p.read_bytes();p.write_bytes(old+b'\n')
        try:
            try:verify(root,source,[backend])
            except ValueError as e:assert 'does not match source' in str(e);count+=1
            else:raise AssertionError('stale runtime accepted')
        finally:p.write_bytes(old)
    (root/'lib/foam_s_loader.scm').unlink()
    try:verify(root,source,['Guile'])
    except ValueError as e:assert 'missing' in str(e);count+=1
    else:raise AssertionError('missing runtime accepted')
    verify(root,source,['SBCL']);count+=1
    print(f'Hosted runtime input identity: {count} PASS / 0 FAIL / 0 SKIP; artifacts: {out}')


if __name__=='__main__':main()
