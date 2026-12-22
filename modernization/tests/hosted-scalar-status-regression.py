#!/usr/bin/env python3
# hosted-scalar-status-regression.py: Exercise the actual hosted runner's
# final status/exit reporting in subprocesses.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exercise the actual hosted runner's final status/exit reporting in subprocesses.

These are reporting controls, not fabricated numerical execution results.
"""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    src=Path(sys.argv[1]).resolve()
    path=src/'modernization/tests/foam-hosted-scalar-regression.py'
    source=path.read_text();tree=ast.parse(source)
    main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    first=next(i for i,n in enumerate(main.body) if isinstance(n,ast.Assign)
               and any(isinstance(target,ast.Name) and target.id=='totals' for target in n.targets))
    tail=ast.FunctionDef(name='finish',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg='results'),ast.arg(arg='out')],kwonlyargs=[],kw_defaults=[],defaults=[]),
                         body=main.body[first:],decorator_list=[])
    module=ast.fix_missing_locations(ast.Module(body=[tail],type_ignores=[]))
    program='import json,sys\n'+ast.unparse(module)+'\nraise SystemExit(finish(json.loads(sys.argv[1]),"retained-diagnostics"))\n'
    out=Path(tempfile.mkdtemp(prefix='hosted-status-regression-'));commands=[]
    for name,counts,expected in [('pass',(2,0,0,0),0),('fail',(0,1,0,0),1),
                                ('incomplete',(0,0,0,1),1),('inapplicable',(0,0,1,0),0),
                                ('pass-with-incomplete',(2,0,0,1),1)]:
        row=dict(zip(('passed','failed','skipped','incomplete'),counts))
        p=subprocess.run([sys.executable,'-c',program,json.dumps({'controlled-report-row':row})],capture_output=True,text=True)
        (out/(name+'.out')).write_text(p.stdout);(out/(name+'.err')).write_text(p.stderr)
        assert p.returncode==expected and not p.stderr,(name,p.stdout,p.stderr)
        expected_counts=' '.join(k+'='+str(v) for k,v in zip(('PASS','FAIL','SKIP','INCOMPLETE'),counts))
        assert 'Hosted scalar: '+expected_counts in p.stdout,(name,p.stdout)
        commands.append(dict(case=name,exit=p.returncode,reported_counts=row))
    (out/'results.json').write_text(json.dumps(dict(source=str(path),source_sha256=hashlib.sha256(source.encode()).hexdigest(),commands=commands,passed=len(commands),failed=0),indent=2)+'\n')
    print(f'Hosted final status propagation: {len(commands)} PASS / 0 FAIL; artifacts: {out}')


if __name__=='__main__':main()
