#!/usr/bin/env python3
# grouped-category-exports.py: Every identifier in a grouped category
# declaration remains an export.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Every identifier in a grouped category declaration remains an export."""
import argparse,json,os,pathlib,re,shutil,subprocess,tempfile
from native_test_toolchain import cc_command,cxx_command

CASES={
 'separate':('firstValue: SingleInteger; secondValue: SingleInteger;',
             'firstValue: SingleInteger == 11; secondValue: SingleInteger == 42;',
             'assert(firstValue = 11); assert(secondValue = 42);'),
 'grouped':('(firstValue, secondValue): SingleInteger;',
            'firstValue: SingleInteger == 11; secondValue: SingleInteger == 42;',
            'assert(firstValue = 11); assert(secondValue = 42);'),
 'sequence':('(firstValue, secondValue): SingleInteger; marker: SingleInteger;',
             'firstValue: SingleInteger == 11; secondValue: SingleInteger == 42; marker: SingleInteger == 7;',
             'assert(firstValue = 11); assert(secondValue = 42); assert(marker = 7);'),
 'second-default':('(firstValue, secondValue): () -> SingleInteger; default {secondValue(): SingleInteger == 42;}',
                   'firstValue(): SingleInteger == 11;',
                   'assert(firstValue() = 11); assert(secondValue() = 42);'),
}

def source(declarations,definitions,assertions):
 return ('#include "axllib"\nB435Grouped: Category == with { '+declarations+' }\n'
         'B435Provider: B435Grouped == add { '+definitions+' }\n'
         'import from SingleInteger, B435Provider;\n'+assertions+'\n')


def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('build_root',type=pathlib.Path);ap.add_argument('source_root',type=pathlib.Path)
 a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
 scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
 out=pathlib.Path(tempfile.mkdtemp(prefix='grouped-category-exports-',dir=scratch))
 env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
 results={};commands=[]
 def check(label,ok):results[label]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0)
 def run(label,argv,work,cwd=None):
  argv=list(map(str,argv));p=subprocess.run(argv,cwd=cwd or work,env=env,capture_output=True,timeout=120)
  (work/(label+'.out')).write_bytes(p.stdout);(work/(label+'.err')).write_bytes(p.stderr)
  commands.append(dict(label=label,argv=argv,cwd=str(cwd or work),exit=p.returncode));return p
 def quiet(p):return not p.returncode and not p.stdout+p.stderr
 for profile,flags in [('modern',[]),('historical',['-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new'])]:
  for q in (0,3):
   for case,parts in CASES.items():
    label=profile+'/Q'+str(q)+'/'+case;work=out/profile/('Q'+str(q))/case;work.mkdir(parents=True)
    text=source(*parts);(work/'probe.as').write_text(text)
    p=run('source-Wcheck',[root/'bin/aldor','-Q'+str(q),*flags,'-Qno-musttail','-Wcheck','-Fao','-Fc','probe.as'],work)
    check(label+'/source-Wcheck',quiet(p))
    if not quiet(p):continue
    shutil.copyfile(work/'probe.ao',work/'execution.ao')
    p=run('AO-Wcheck',[root/'bin/aldor','-Q0','-Wcheck','-Ffm=checked.fm','execution.ao'],work)
    check(label+'/AO-Wcheck',quiet(p) and (work/'checked.fm').read_bytes().lstrip().startswith(b'(Unit'))
    code=(work/'probe.c').read_text();match=re.search(r'extern FiClos (G_\w+_probe);',code)
    if not match:raise ValueError('missing actual initializer closure')
    (work/'driver.c').write_text('#include "probe.c"\nint main(void){fiInitialiseFpu();INIT__0_probe();fiCall0(void,'+match[1]+');return 0;}\n')
    p=run('C99',[*cc_command(),'-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work)
    check(label+'/C99',quiet(p))
    if quiet(p):
     p=run('link',[*cxx_command(),'driver.o',root/'lib/libaxllib.a',root/'lib/libfoamlib.a',root/'lib/libfoam.a','-lm','-o','program'],work)
     check(label+'/link',quiet(p))
     if quiet(p):check(label+'/all-values-defaults-execute',quiet(run('execute',[work/'program'],work)))
    interpreted=work/'interpreted';interpreted.mkdir();(interpreted/'probe.as').write_text(text)
    p=run('independent-interpreter',[root/'bin/aldor','-Q'+str(q),*flags,'-Wcheck','-Ginterp','probe.as'],interpreted)
    check(label+'/independent-interpreter',quiet(p))
   work=out/profile/('Q'+str(q))/'missing-second';work.mkdir()
   text=source(CASES['grouped'][0],'firstValue: SingleInteger == 11;','assert(firstValue = 11);')
   (work/'probe.as').write_text(text)
   p=run('reject-incomplete-provider',[root/'bin/aldor','-Q'+str(q),*flags,'-Wcheck','-Fc','probe.as'],work)
   output=p.stdout+p.stderr
   check(profile+'/Q'+str(q)+'/missing-second-rejected',p.returncode!=0 and b'secondValue' in output and b'(Error)' in output and b'Internal Warning' not in output and b'Program fault' not in output)
  for subject in ('hilbert0','matops','t619'):
   work=out/profile/subject;work.mkdir()
   p=run('original-source-Wcheck',[root/'bin/aldor',*flags,'-Wcheck','-Fao','-Fc','-R',work,subject+'.as'],work,src/'lib/axllib/test')
   # Original sources stay in their own include context; retain evidence here.
   check(profile+'/'+subject+'/original-source-Wcheck',quiet(p))
   if quiet(p):
    shutil.copyfile(work/(subject+'.ao'),work/'execution.ao')
    p=run('AO-Wcheck',[root/'bin/aldor','-Q0','-Wcheck','-Ffm=checked.fm','execution.ao'],work)
    check(profile+'/'+subject+'/AO-Wcheck',quiet(p))
    p=run('generated-C99',[*cc_command(),'-std=c99','-pedantic-errors','-fsyntax-only','-I'+str(root/'include'),work/(subject+'.c')],work)
    check(profile+'/'+subject+'/generated-C99',quiet(p))
 counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
 data=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out),scope='Actual grouped/separate/default execution; missing-provider negative checks; original AX0 source/FOAM/C generation only, no Axiom runtime execution')
 text=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(text)
 if os.environ.get('ALDOR_GROUPED_CATEGORY_RESULT_FILE'):pathlib.Path(os.environ['ALDOR_GROUPED_CATEGORY_RESULT_FILE']).write_text(text)
 print('Grouped category exports: '+str(counts)+'; artifacts: '+str(out));return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
