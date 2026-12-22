#!/usr/bin/env python3
# generated-c-compare-regression.py: Two failed generators must not pass
# the optional release comparison.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Two failed generators must not pass the optional release comparison."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    src=Path(sys.argv[1]).resolve()
    out=Path(tempfile.mkdtemp(prefix='generated-c-comparison-controls-'))
    source=out/'source/lib/algebra/src';source.mkdir(parents=True)
    checks={};commands=[]
    for name in ('A','B'):
        root=out/name;(root/'bin').mkdir(parents=True);(root/'lib').mkdir()
        for lib in ('libaldor.al','libalgebra.al','libalgebra-gmp.al'):
            (root/'lib'/lib).write_text('comparison fingerprint fixture\n')
        (root/'bin/extract').write_text('#!/usr/bin/env python3\nimport sys,pathlib\npathlib.Path(sys.argv[sys.argv.index("-o")+1]).write_text("extracted control\\n")\n')
        (root/'bin/aldor').write_text('''#!/usr/bin/env python3
import os,sys,pathlib
mode=os.environ['COMPARE_CONTROL_MODE'];side=pathlib.Path(__file__).resolve().parents[1].name
if mode=='both-fail' or (mode=='one-fail' and side=='B'):raise SystemExit(2)
p=pathlib.Path(sys.argv[-1]).with_suffix('.c')
p.write_text('int answer = '+('41' if mode=='different' and side=='B' else '42')+';\\n')
''')
        for tool in ('aldor','extract'):(root/'bin'/tool).chmod(0o755)
    for mode in ('identical','both-fail','one-fail','different','empty'):
        (source/'control.as').write_text('no selected fixture\n' if mode=='empty' else '-- ALDORTEST\n')
        target=out/mode
        argv=['bash',str(src/'modernization/generated-c-compare.sh'),'control',str(out/'A'),str(out/'B'),str(out/'source'),str(target)]
        p=subprocess.run(argv,env=dict(os.environ,COMPARE_CONTROL_MODE=mode),capture_output=True,text=True,timeout=60)
        target.mkdir(exist_ok=True);(target/'stdout').write_text(p.stdout);(target/'stderr').write_text(p.stderr)
        rows=list(csv.DictReader((target/'results.tsv').open(),delimiter='\t'))
        commands.append(dict(argv=argv,exit=p.returncode))
        checks[mode+'/exit']=(p.returncode==0)==(mode=='identical')
        checks[mode+'/complete-rows']=len(rows)==(0 if mode=='empty' else 2)
        checks[mode+'/classification']=all(r['identical']==('YES' if mode=='identical' else 'NO') for r in rows)
    (out/'results.json').write_text(json.dumps(dict(checks=checks,commands=commands),indent=2)+'\n')
    print(f'Generated-C comparison controls: {sum(checks.values())} PASS / {sum(not x for x in checks.values())} FAIL / 0 SKIP')
    print('Artifacts: '+str(out))
    return int(not all(checks.values()))


if __name__=='__main__':raise SystemExit(main())
