"""Matched independent mutation/alias/escape/GC controls for the compiler patch."""
from pathlib import Path
import json,os,re,shutil,subprocess

base=Path(__file__).resolve().parent.parent;work=base/'build/L1.13-compiler';out=work/'evidence/record-controls';out.mkdir(exist_ok=True)
cc='/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang'
rows=[]
for tag in ['staging-gcc-nanbox','record-args']:
 root=work/'installations'/tag;env=dict(os.environ,ALDORROOT=str(root),TMPDIR=str(work/'tmp'),PYTHONDONTWRITEBYTECODE='1')
 for q in [0,3]:
  w=out/(tag+'-Q'+str(q));w.mkdir(exist_ok=True);commands=[]
  def run(label,args,**kw):
   p=subprocess.run(list(map(str,args)),cwd=w,env=env,text=True,capture_output=True,timeout=120,**kw)
   (w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
   commands.append(dict(argv=list(map(str,args)),exit=p.returncode));(w/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
   assert p.returncode==0,(tag,q,label,(p.stdout+p.stderr)[-4000:]);return p
  shutil.copyfile(base/'bench/l1.13-record-control.as',w/'control.as')
  run('generate',[root/'bin/aldor','-laxllib','-Q'+str(q),'-Fao','-Fc','-Ffm','control.as'])
  c=(w/'control.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];g=re.search(r'extern FiClos (G_\w+);',c)[1]
  decl=[]
  for ret,name,args in re.findall(r'^(Fi\w+|void)\n(r13\w+)\((.*?)\)\n\{',c,re.M|re.S):decl.append('extern '+ret+' '+name+'('+args+');')
  driver='''#include "foam_c.h"
#include <stdio.h>
extern unsigned long storageCounts[32],stoBytesAlloc;
extern void storageReset(void);
DECL
int main(void){fiInitialiseFpu();INIT();((void(*)(FiEnv))GLOBAL->prog->fun)(GLOBAL->env);
 long(*f[5])(long)={(long(*)(long))r13Walk,(long(*)(long))r13Mutate,(long(*)(long))r13Alias,(long(*)(long))r13Escape,(long(*)(long))r13Object};
 for(int k=0;k<5;++k)f[k](1);
 long inputs[5]={0,1,2,17,80};for(int k=0;k<5;++k)for(int j=0;j<5;++j){
  long n=inputs[j];storageReset();unsigned long before=stoBytesAlloc;long v=f[k](n);unsigned long count=0;
  for(int z=0;z<32;++z)count+=storageCounts[z];printf("%d %ld %ld %lu %lu\\n",k,n,v,count,stoBytesAlloc-before);
 }return 0;}
'''.replace('DECL',f'extern int {init}(void);extern FiClos {g};\n'+'\n'.join(decl)).replace('INIT()',init+'()').replace('GLOBAL',g)
  (w/'driver.c').write_text(driver)
  flags=[cc,'-std=c99','-O3','-I'+str(root/'include')];hooks=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
  run('control-c',[*flags,*hooks,'-c','control.c','-o','control.o'])
  run('counts',[*flags,'-c',base/'test/storage-count.c','-o','count.o'])
  run('link',[*flags,'driver.c','control.o','count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','check'])
  result=run('execute',[w/'check']);assert not result.stderr
  actual=[]
  for line in result.stdout.splitlines():
   k,n,v,objects,bytes_=map(int,line.split());expected=11+3*n if k==0 else 3*n+6 if k in[1,2]else 3*n+11 if k==3 else 10+2*n
   assert v==expected,(tag,q,k,n,v,expected)
   actual.append(dict(kind=k,n=n,value=v,objects=objects,bytes=bytes_))
  assert len(actual)==25
  rows.append(dict(tag=tag,q=q,cases=actual));run('assembly',['/usr/bin/otool','-tvV','check'])
  print('PASS record controls',tag,q,'25 mutation/alias/escape/GC results;',[(r['kind'],r['objects'])for r in actual if r['n']==80],flush=True)
(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
