#!/usr/bin/env python3
# axllib-ao-reconciliation.py: Reviewed AO29 source contracts and the
# actual complete CompOk shell gate.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Reviewed AO29 source contracts and the actual complete CompOk shell gate."""
import argparse
import collections
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from axllib_ao_contracts import census, digest, PROFILES, structure
from native_test_toolchain import cc_command, source_calling_flag


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path)
    ap.add_argument('source_root',type=Path)
    selection=ap.add_mutually_exclusive_group()
    selection.add_argument('--case',action='append',help='Narrow subject stem; omits the complete shell suite')
    selection.add_argument('--compok-only',action='store_true',help='Run the actual complete shell suite after separately validating subject batches')
    a=ap.parse_args()
    root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='axllib-ao-reconciliation-',dir=scratch))
    tests,refs=src/'lib/axllib/test',src/'lib/axllib/testout'
    contract=json.loads((src/'modernization/tests/build43-4d-ao-contract.json').read_text())
    classes,cases=census(src)
    selected=contract['cases']
    if a.case:
        selected=[r for r in selected if Path(r['source']).stem in a.case]
        if len(selected)!=len(set(a.case)):ap.error('unknown or duplicate subject')
    elif a.compok_only:
        selected=[]
    results,commands,comparisons={ },[],[]
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PYTHONDONTWRITEBYTECODE='1',
             PATH=str(root/'toolbin')+os.pathsep+str(root/'bin')+os.pathsep+os.environ['PATH'])
    spec=importlib.util.spec_from_file_location('hosted_link',src/'hosted-link.py')
    hl=importlib.util.module_from_spec(spec);spec.loader.exec_module(hl)
    linker=hl.HostedLinker(root,src,cache=out/'interface-cache')
    def check(name,ok,reason=''):
        results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0,reason=reason)
    def run(label,argv,work,cwd=tests,changes=None):
        argv=list(map(str,argv));e=dict(env);e.update(changes or {})
        try:p=subprocess.run(argv,cwd=cwd,env=e,capture_output=True,timeout=300)
        except subprocess.TimeoutExpired as error:
            p=subprocess.CompletedProcess(argv,124,error.stdout or b'',(error.stderr or b'')+b'\ntimeout\n')
        (work/(label+'.stdout')).write_bytes(p.stdout);(work/(label+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv,cwd=str(cwd),environment=changes or {},exit=p.returncode))
        return p
    by_name={r['source']:r for r in cases}
    check('census/complete-active-set',set(classes['CompOk'])=={r['source'] for r in contract['cases'] if r['active']})
    check('census/complete-directives',set(by_name)=={r['source'] for r in contract['cases']})
    for row in selected:
        name=Path(row['source']).stem
        actual=by_name.get(row['source'],{})
        dependencies=row.get('source_dependencies',{})
        check(name+'/original-contract',actual.get('source_sha256')==row['source_sha256'] and
              actual.get('options')==row['options'] and actual.get('active')==row['active'] and
              all((src.parent/path).is_file() and digest(src.parent/path)==sha for path,sha in dependencies.items()))
        for profile,flags in PROFILES.items():
            proof=row['profiles'][profile];work=out/name/profile;work.mkdir(parents=True)
            expected=proof['source_diagnostics_template'].replace('{build_root}',str(root)).encode()
            label=name+'/'+profile
            p=run('source',[root/'bin/aldor',*row['options'],*flags,'-R',work,row['source']],work)
            ao=work/(name+'.ao')
            generated=p.returncode==0 and ao.is_file()
            check(label+'/source',generated)
            check(label+'/exact-source-diagnostics',p.stdout==expected and not p.stderr)
            if not generated:continue
            check(label+'/reviewed-output',digest(ao)==proof['sha256'])
            repeat=work/'repeat';repeat.mkdir()
            p=run('repeat',[root/'bin/aldor',*row['options'],*flags,'-R',repeat,row['source']],work)
            check(label+'/deterministic',p.returncode==0 and (repeat/ao.name).is_file() and ao.read_bytes()==(repeat/ao.name).read_bytes())
            p=run('decode',[root/'bin/aldor','-Q0','-Ffm','-R',work,ao],work)
            fm=work/(name+'.fm')
            check(label+'/readable-AO29',p.returncode==0 and not p.stdout and not p.stderr and fm.is_file())
            if not fm.is_file():continue
            try:
                shape=structure(fm.read_text());metadata=linker.interface(ao)
                hl.write_json(work/'interface.json',metadata)
                okay=metadata['initializers']==proof['initializer_identities'] and len(metadata['formats'])==proof['format_count'] and shape['carriers']==proof['carrier_counts'] and shape['explicit_values_counts']==proof['value_result_counts']
                okay=okay and sorted(g['identity'] for g in metadata['globals'] if g['direction']=='export')==proof['export_identities']
                okay=okay and dict(collections.Counter(g['direction']+'/'+g['protocol'] for g in metadata['globals']))==proof['global_counts']
                check(label+'/typed-interface-and-results',okay)
            except (ValueError,hl.LinkError,OSError) as error:
                check(label+'/typed-interface-and-results',False,str(error))
            checked=work/'checked';checked.mkdir()
            p=run('audit',[root/'bin/aldor','-Q0','-Wcheck','-Fao','-R',checked,fm],work)
            check(label+'/FOAM-audit',p.returncode==0 and not p.stdout and not p.stderr and (checked/ao.name).is_file())
            consumer=work/'consumer';consumer.mkdir()
            original=(tests/row['source']).read_text()
            header='ax0' if '#include "ax0' in original else 'axllib.as'
            preamble='#include "'+header+'"\n'
            for alias,target in re.findall(r'^#library\s+(\w+)\s+"([^"\n]+)"',original,re.M):
                preamble+='#library '+alias+' "'+target+'"\nimport from '+alias+';\n'
            escaped=str(ao).replace('_','__').replace('"','_"')
            (consumer/'client.as').write_text(preamble+'#library Checked "'+escaped+'"\nimport from Checked;\n')
            p=run('import-consumer',[root/'bin/aldor','-Fao','client.as'],consumer,cwd=consumer)
            check(label+'/source-level-AO-consumer',p.returncode==0 and (consumer/'client.ao').is_file())
            native=work/'C99';native.mkdir()
            p=run('C-generate',[root/'bin/aldor',*row['options'],*flags,'-Q0','-Fc','-R',native,ao],native)
            code=native/(name+'.c')
            check(label+'/C99-generation',p.returncode==0 and code.is_file())
            if code.is_file():
                for host,cc in [('Clang',shutil.which('clang')),('GCC15',shutil.which('gcc-mp-15') or shutil.which('gcc-15'))]:
                    if not cc:
                        check(label+'/'+host+'/available',False,'Required C99 compiler absent')
                        continue
                    argv=[cc,'-std=c99','-pedantic-errors','-fsyntax-only','-I'+str(root/'include'),'-I'+str(tests),code]
                    p=run(host+'-syntax',argv,native)
                    check(label+'/'+host+'/C99-syntax',p.returncode==0)
                    if name=='forn3':
                        p=run(host+'-math-header',[*argv[:-1],'-include','math.h',code],native)
                        check(label+'/'+host+'/math-interface',p.returncode==0 and not p.stderr,
                              'First-class sin/cos/tan declarations must agree with the native header')
                    if name=='forn0':
                        p=run(host+'-real-headers',[*argv[:-1],'-include','stdio.h','-include','stdlib.h',code],native)
                        check(label+'/'+host+'/libc-interface',p.returncode==0 and not p.stdout and not p.stderr,
                              'Actual libc prototypes/calls must agree with the explicit typed adapter')
            if name in ('t1085','t1094'):
                q1=work/'Q1';q1.mkdir()
                p=run('original-MFmt-Q1',[root/'bin/aldor',*row['options'],*flags,'-Q1','-Fao','-Ffm','-Fc','-R',q1,row['source']],q1)
                check(label+'/historical-MFmt-Q1-generation',p.returncode==0 and (q1/(name+'.c')).is_file())
                qa=q1/'audit';qa.mkdir()
                p=run('MFmt-audit',[root/'bin/aldor','-Q0','-Wcheck','-Fao','-R',qa,q1/(name+'.fm')],q1)
                check(label+'/historical-MFmt-Q1-audit',p.returncode==0 and not p.stdout and not p.stderr)
                for host,cc in [('Clang',shutil.which('clang')),('GCC15',shutil.which('gcc-mp-15') or shutil.which('gcc-15'))]:
                    if cc:
                        p=run(host+'-MFmt-Q1',[cc,'-std=c99','-pedantic-errors','-fsyntax-only',
                            '-I'+str(root/'include'),q1/(name+'.c')],q1)
                        check(label+'/'+host+'/historical-MFmt-Q1-C99',p.returncode==0 and not p.stderr)
            ref=src.parent/proof['reference']
            equal=ref.is_file() and ref.read_bytes()==ao.read_bytes()
            if row['status']=='ACCEPTED':
                check(label+'/exact-reference',equal)
            else:
                results[label+'/unresolved-reference']=dict(passed=0,failed=0,skipped=0,incomplete=1,reason=row['justification'])
            comparisons.append(dict(source=row['source'],profile=profile,reference=str(ref),
                reference_exists=ref.is_file(),reference_sha256=digest(ref) if ref.is_file() else None,
                actual_sha256=digest(ao),exact_equal=equal,status=row['status']))
    if not a.case:
        tool=src/'aldor/subcmd/testaldor';harness=out/'testaldor'
        p=run('build-driver',[*cc_command(),'-std=c99','-pedantic-errors','-I'+str(src/'aldor/src'),
            tool/'testaldor.c',tool/'util.c','-o',harness],out)
        check('actual-CompOk/source-built-driver',p.returncode==0 and not p.stderr)
        # This is the real build.sh dispatcher/class list/exit propagation.
        # A child-shell function selects our source-built comparator without
        # replacing any installed tool in the supplied verified root.
        # build-fns.sh deliberately resets ALDORARGS while configuring the
        # installed world. Select client optimizer flags at invocation time,
        # after that reset, without changing the world's profile stamp.
        script='testaldor() { ALDORARGS="$ALDOR_AO_PROFILE_ARGS" "$ALDOR_AO_TEST_DRIVER" "$@"; }; export -f testaldor; bash build.sh test -only comp -mode ok'
        canonical=root/'testout/lib/axllib'
        def primary_logs():
            return {p.name:p.read_bytes() for p in canonical.glob('*') if p.is_file() and
                    (p.name=='results.tsv' or p.name.startswith('tout-'))}
        original_logs=primary_logs()
        for profile,flags in PROFILES.items():
            work=out/'actual-CompOk'/profile;work.mkdir(parents=True)
            p=run('suite',['bash','-c',script],work,changes=dict(ALDOR_AO_TEST_DRIVER=str(harness),
                ALDOR_AO_PROFILE_ARGS=' '.join([source_calling_flag(),*flags]),ALDOR_TEST_OPTIMIZER_PROFILE=profile,
                ALDOR_AXLLIB_TESTOUT=str(work/'testout')))
            rows=re.findall(rb'^>> (.+?): \(compilation\) (.+)$',p.stdout,re.M)
            check('actual-CompOk/'+profile+'/census',len(rows)==len(classes['CompOk']) and
                  {n.decode() for n,_ in rows}==set(classes['CompOk']))
            check('actual-CompOk/'+profile+'/exit',p.returncode==0,'Full actual CompOk exit; unresolved subjects must fail')
            for source,status in rows:
                check('actual-CompOk/'+profile+'/'+source.decode(),status==b'OK',status.decode())
            check('actual-CompOk/'+profile+'/preserves-primary-logs',primary_logs()==original_logs)
            diagnostic_dir=work/'testout'
            check('actual-CompOk/'+profile+'/private-results',(diagnostic_dir/'results.tsv').is_file())
            for name in ['results.tsv','tout-ok.log','tout-all.log']:
                if (diagnostic_dir/name).exists():shutil.copy2(diagnostic_dir/name,work/name)
    commands.extend(linker.commands)
    data=dict(results=results,commands=commands,comparisons=comparisons,artifact_dir=str(out),
              mode='actual-CompOk-only' if a.compok_only else 'subjects' if a.case else 'complete',subject_count=len(selected),
              compiler_sha256=digest(root/'bin/aldor'),contract_sha256=digest(src/'modernization/tests/build43-4d-ao-contract.json'))
    data['counts']={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
    encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('AxlLib AO reconciliation: '+str(data['counts'])+' artifacts '+str(out))
    return int(bool(data['counts']['failed'] or data['counts']['incomplete']))


if __name__=='__main__':raise SystemExit(main())
