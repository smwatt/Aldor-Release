"""Independent primality/root certificates and full-range modular oracles."""
from pathlib import Path
import json, math, os, random, re, shutil, subprocess, sys

base=Path(__file__).resolve().parent.parent
source=next((Path(a.split('=',1)[1]).resolve()for a in sys.argv if a.startswith('--source=')),base/'src')
static='--static-field' in sys.argv
kind='modular-static'if static else'modular'
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
from field_parameters import verified_fields
fields=verified_fields()
if static:fields=[f for f in fields if f['p']==15564440312192434177]
(base/'build/L1.7-fields.json').write_text(json.dumps(fields,indent=2)+'\n')
commands=[];results=[];rng=random.Random(170065)
for qlevel in ([3,0] if '--all' in sys.argv else [3]):
    w=base/'build'/f'{kind}-Q{qlevel}';w.mkdir(exist_ok=True)
    providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','modular']
    if static:providers+=['ntt-field']
    def run(label,args,**kw):
        args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=180,**kw)
        commands.append(dict(argv=args,exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
        if p.returncode or p.stderr:raise RuntimeError(label+': '+(p.stdout+p.stderr)[-2500:])
        return p
    for s in providers+['storage','span-rep','modular-body']:
        shutil.copyfile(source/(s+'.as'),w/(s+'.as'))
    for s in providers:run(s,[root/'bin/aldor','-laxllib',f'-Q{qlevel}','-Fao','-Fc','-Ffm',s+'.as'])
    client=(base/'test/modular-code.as').read_text()
    if static:
        client=client.replace('#library Mod','#library F "ntt-field.ao"\nimport from F;\n#library Mod',1)
        client=client.replace('FieldTest(MontgomeryResidues(p,bits))','FieldTest(FFTPrime)')
    (w/'modular-code.as').write_text(client)
    run('client',[root/'bin/aldor','-laxllib',f'-Q{qlevel}','-Fao','-Fc','-Ffm','modular-code.as'])
    code=(w/'modular-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1];glob=re.search(r'extern FiClos (G_\w+);',code)[1]
    driver=r'''
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include "modular-code.c"
extern void storageReset(void);
extern unsigned long storageCounts[32],stoBytesAlloc;
#define W(x) ((FiWord)(uintptr_t)(x))
int main(void){setvbuf(stdout,0,_IOLBF,0);fiInitialiseFpu();INITIALIZE;uint64_t p,bits,method,op,a,b,lastp=0,lastbits=0,lastmethod=0;unsigned cases=0;
 while(scanf("%" SCNu64 " %" SCNu64 " %" SCNu64 " %" SCNu64 " %" SCNu64 " %" SCNu64,&p,&bits,&method,&op,&a,&b)==6){
  if(p!=lastp||bits!=lastbits||method!=lastmethod){mConfigure(W(p),W(bits),W(method));lastp=p;lastbits=bits;lastmethod=method;}
  (void)mRun(W(op),W(a),W(b));
  if(cases++%97==0)fiStoForceGC();storageReset();unsigned long before=stoBytesAlloc;
  FiWord v=mRun(W(op),W(a),W(b));unsigned long count=0;for(unsigned j=0;j<32;++j)count+=storageCounts[j];
  printf("%" PRIu64 " %lu %lu\n",(uint64_t)(uintptr_t)v,count,stoBytesAlloc-before);
 }
}
'''.replace('INITIALIZE',f'{init}();((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)')
    (w/'driver.c').write_text(driver)
    cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
    for s in providers:run(s+'-c',[*cc,*inst,'-c',s+'.c','-o',s+'.o'])
    shutil.copyfile(base/'test/storage-count.c',w/'storage-count.c');run('count',[*cc,'-c','storage-count.c','-o','count.o'])
    run('link',[*cc,*inst,'driver.c',*[s+'.o' for s in providers],'count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','check'])
    cases=[]
    for f in fields:
        p=f['p'];points=[0,1,2,p//2,p//2+1,p-2,p-1,p,(1<<f['bits'])-1]
        points += [rng.randrange(1<<f['bits']) for _ in range(30 if qlevel==3 else 4)]
        for method in range(3):
            for a in points:
                for b in points[:9]+[rng.randrange(p)]:
                    for op in [0,1,2,3]:
                        value=[a%p,(a+b)%p,(a-b)%p,(a*b)%p][op]
                        cases.append((p,f['bits'],method,op,a,b,value))
                for op,b,value in [(4,37,pow(a,37,p))]+([(5,0,pow(a,-1,p))] if a%p else []):
                    cases.append((p,f['bits'],method,op,a,b,value))
    data=''.join(' '.join(map(str,c[:6]))+'\n' for c in cases)
    (w/'cases.txt').write_text(data);out=run('oracle',[w/'check'],input=data).stdout.splitlines()
    assert len(out)==len(cases),(len(out),len(cases),out[-5:])
    maxbytes=0
    for i,(row,c) in enumerate(zip(out,cases)):
        value,objects,nbytes=map(int,row.split());assert value==c[-1],(i,c,value)
        if qlevel==3:assert objects==0 and nbytes==0,(i,c,objects,nbytes)
        maxbytes=max(maxbytes,nbytes)
    results.append(dict(q=qlevel,checks=len(cases),maxBytes=maxbytes));print('PASS modular',results[-1],flush=True)
    run('assembly',['/usr/bin/otool','-tvV','check'])
(base/'build'/(kind+'-results.json')).write_text(json.dumps(dict(fields=fields,results=results,commands=commands),indent=2)+'\n')
