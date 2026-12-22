#!/usr/bin/env python3
# generated-output-control-selection.py: Unknown subject filters and failed
# real selections must never return PASS.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Unknown subject filters and failed real selections must never return PASS."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    src=Path(sys.argv[1]).resolve()
    out=Path(tempfile.mkdtemp(prefix='foreign-control-selection-'))
    root=out/'root';(root/'bin').mkdir(parents=True);(root/'testout').mkdir()
    marker=out/'compiler-calls'
    compiler=root/'bin/aldor'
    compiler.write_text('#!'+sys.executable+'\nimport pathlib,sys\npathlib.Path('+repr(str(marker))+').open("a").write(repr(sys.argv)+"\\n")\nsys.exit(9)\n')
    compiler.chmod(0o755)
    checks=0
    for case in ('does-not-exist','forn6.c','forn6'):
        target=out/(case+'.json')
        cmd=[sys.executable,str(src/'modernization/tests/generated-output-foreign-controls.py'),str(root),str(src),'--case',case]
        p=subprocess.run(cmd,env=dict(os.environ,ALDOR_PRIMITIVE_RESULT_FILE=str(target)),capture_output=True,text=True)
        (out/(case+'.out')).write_text(p.stdout);(out/(case+'.err')).write_text(p.stderr)
        if case!='forn6':
            assert p.returncode==2 and 'unknown generated-output subject' in p.stderr and not marker.exists(),(case,p.stdout,p.stderr)
        else:
            data=json.loads(target.read_text())
            assert p.returncode!=0 and data['counts']['failed']>0 and data['counts']['passed']==0 and marker.is_file(),(p.stdout,p.stderr)
            assert all('forn6.as' in line for line in marker.read_text().splitlines())
        checks+=1
    print(f'Generated-output selection integrity: {checks} PASS / 0 FAIL; artifacts: {out}')


if __name__=='__main__':main()
