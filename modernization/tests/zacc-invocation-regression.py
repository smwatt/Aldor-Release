#!/usr/bin/env python3
# zacc-invocation-regression.py: Run the real two-level parser generator
# with literal yacc path arguments.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Run the real two-level parser generator with literal yacc path arguments."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from native_test_toolchain import LINUX, cc_command


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='zacc-invocation-',dir=scratch))
    source=src/'aldor/tools/unix';results={};commands=[]
    def check(name,okay):
        results[name]=dict(passed=int(okay),failed=int(not okay),skipped=0,incomplete=0)
    def run(name,argv,work,env=None):
        p=subprocess.run(list(map(str,argv)),cwd=work,env=env,capture_output=True,timeout=60)
        (work/(name+'.out')).write_bytes(p.stdout);(work/(name+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=list(map(str,argv)),cwd=str(work),exit=p.returncode))
        return p
    # zacc consumes y.tab.c. A PATH wrapper invoking plain bison writes
    # grammar.tab.c instead. Scope provider selection to these children.
    child_env = os.environ.copy()
    if LINUX and os.access('/usr/bin/yacc', os.X_OK):
        child_env['PATH'] = '/usr/bin' + os.pathsep + child_env['PATH']
    provider = shutil.which('yacc', path=child_env['PATH'])
    shutil.copyfile(source/'preserve-y.tab.h',out/'zaccgram.h')
    p=run('compile',[*cc_command(),'-D_POSIX_C_SOURCE=200809L','-std=c99','-pedantic-errors','-I'+str(out),
        '-I'+str(source),source/'zacc.c',source/'cenum.c',
        source/'preserve-lex.yy.c',source/'preserve-y.tab.c','-o',out/'zacc'],out)
    check('actual-C99-tool',p.returncode==0 and not p.stderr)
    if p.returncode==0:
        for label,filename in [('ordinary','grammar.y'),('spaced','grammar with spaces.y'),
                               ('literal-shell-characters',"grammar $(false) 'quoted'.y")]:
            work=out/label;work.mkdir();(work/'input.z').write_text("%%\nstart: 'x';\n%%\n")
            yaccfile=work/filename;cfile=work/'output with spaces.c'
            p=run('generate',[out/'zacc','-y',yaccfile,'-c',cfile,'input.z'],work,child_env)
            check(label+'/actual-yacc-generation',p.returncode==0 and not p.stderr and
                  yaccfile.is_file() and cfile.is_file() and 'yyparse' in cfile.read_text())
        # A real failing child must not be replaced by a stale y.tab.c.
        # This wrapper runs the real yacc, then deliberately returns failure.
        work=out/'child-failure';work.mkdir();(work/'input.z').write_text("%%\nstart: 'x';\n%%\n")
        if provider:
            tools=work/'tools';tools.mkdir()
            wrapper=tools/'yacc';wrapper.write_text('#!/usr/bin/env python3\nimport subprocess,sys\nsubprocess.run('+repr([provider])+'+sys.argv[1:],check=True)\nraise SystemExit(9)\n');wrapper.chmod(0o755)
            (work/'output.c').write_text('stale output must not imply success\n')
            p=run('generate',[out/'zacc','-y','grammar.y','-c','output.c','input.z'],work,
                  dict(os.environ,PATH=str(tools)+os.pathsep+os.environ['PATH']))
            check('real-child-failure-propagates',p.returncode==3 and b'Yacc failed' in p.stderr and
                  (work/'output.c').read_text()=='stale output must not imply success\n')
        else:check('yacc-required',False)
    counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
    payload=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out))
    encoded=json.dumps(payload,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Zacc invocation: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
