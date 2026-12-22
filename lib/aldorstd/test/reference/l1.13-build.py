"""Source-matched compiler/library cohorts; all products and temporaries private."""
from pathlib import Path
import argparse,ast,hashlib,json,os,re,shutil,subprocess

base=Path(__file__).resolve().parent.parent;work=base/'build/L1.13'
cc='/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang'
providers=next(ast.literal_eval(n.value)for n in ast.parse((base/'test/radix-public-check.py').read_text()).body
    if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='providers'for t in n.targets))
p=argparse.ArgumentParser();p.add_argument('tag');p.add_argument('--root',type=Path,default=Path.home()/'bin/aldor'/os.uname().machine/'vCurrent')
p.add_argument('--source',type=Path,default=base/'build/retained-L1.12-final/source/src');p.add_argument('--q',type=int,default=3)
p.add_argument('--natural',action='store_true');p.add_argument('--natural-source',type=Path);p.add_argument('--profile',action='store_true');p.add_argument('--memory',action='store_true');p.add_argument('--toom',action='store_true');a=p.parse_args()
assert not a.memory or a.profile,'Memory accounting requires diagnostic phase boundaries'
root=a.root.resolve();w=work/a.tag;w.mkdir(parents=True,exist_ok=True);tmp=base/'build/L1.13-compiler/tmp';tmp.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,ALDORROOT=str(root),ALDOR_ROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'],
    TMPDIR=str(tmp),CLANG_MODULE_CACHE_PATH=str(tmp/'clang-cache'),PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0')
hooks=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
flags=[cc,'-std=c99','-O3','-I'+str(root/'include'),'-I/opt/homebrew/opt/gmp/include']
commands=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(label,args,**kw):
    r=subprocess.run(list(map(str,args)),cwd=w,env=env,capture_output=True,text=True,timeout=300,**kw)
    (w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr)
    commands.append(dict(argv=list(map(str,args)),exit=r.returncode));(w/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    assert r.returncode==0,(label,(r.stdout+r.stderr)[-4000:]);return r
oldFile=w/'receipts.json';receipts=json.loads(oldFile.read_text())if oldFile.exists()else{}
rootHashes={n:sha(root/n)for n in ['bin/aldor','lib/libfoam.a','lib/libaxllib.a','lib/libaxllib.al','include/foam_c.h','include/foamc_adapter.h']}
identity=dict(root=str(root),hashes=rootHashes,q=a.q,natural=a.natural,profile=a.profile)
if a.toom:identity['toom']=True
if a.memory:identity['memory']=True
identityFile=w/'identity.json'
if identityFile.exists():assert json.loads(identityFile.read_text())==identity,'Use a different cohort for a different compiler/configuration'
identityFile.write_text(json.dumps(identity,indent=2)+'\n')
headerNames=['storage','span-rep','integer-rep','modular-body','ntt-kernel']
sources={s:(a.source/(s+'.as')).read_bytes()for s in providers+headerNames}
if a.profile:
    import importlib.util
    spec=importlib.util.spec_from_file_location('profile13',base/'bench/l1.13-profile.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    sources=m.instrument(sources,memory=a.memory)
if a.natural:
    providers=providers+['l1.13-natural-karatsuba'];sources['l1.13-natural-karatsuba']=(a.natural_source or base/'bench/l1.13-natural-karatsuba.as').read_bytes()
if a.toom:
    providers=providers+['l1.13-toom'];sources['l1.13-toom']=(base/'bench/l1.13-toom.as').read_bytes()
for name in headerNames:(w/(name+'.as')).write_bytes(sources[name])
dirty=receipts.get('__headers__')!=hashlib.sha256(b''.join(sources[n]for n in headerNames)).hexdigest()
receipts['__headers__']=hashlib.sha256(b''.join(sources[n]for n in headerNames)).hexdigest()
for name in providers:
    data=sources[name];h=hashlib.sha256(data).hexdigest();dirty=dirty or receipts.get(name)!=h or not(w/(name+'.o')).exists()
    if dirty:
        (w/(name+'.as')).write_bytes(data)
        run(name,[root/'bin/aldor','-laxllib','-Q'+str(a.q),'-Fao','-Fc','-Ffm',name+'.as'])
        run(name+'-c',[*flags,*hooks,'-c',name+'.c','-o',name+'.o']);receipts[name]=h
        oldFile.write_text(json.dumps(receipts,indent=2)+'\n')
client=(base/'bench/l1.12-client.as').read_text()
# Preserve that accepted benchmark source unchanged. Configure only this copy
# from the selected source cohort, including frozen40 versus current32.
configuration=sources['integer-core'].decode()
recursive=int(re.search(r'recursiveDefault\s*==>\s*\((\d+)@',configuration)[1])
client=client.replace('PreparedHybrid==HybridMultiplication(40@',f'PreparedHybrid==HybridMultiplication({recursive}@')
if a.natural:
    client=client.replace('#library B ', '#library Natural "l1.13-natural-karatsuba.ao"\nimport from Natural;\n#library B ',1)
    client=client.replace(' else if kind=3 then {',' else if kind=4 then {query:=size$L12Test(NaturalKaratsuba(c));product:=run$L12Test(NaturalKaratsuba(c));}\n else if kind=3 then {')
if a.toom:
    client=client.replace('#library B ','#library T3 "l1.13-toom.ao"\nimport from T3;\n#library B ',1)
    pos=client.index('define L12Category:')
    definitions=f'ToomLeaf==KaratsubaMultiplication({recursive}@SingleInteger pretend SNat);\n'
    for n in range(1,4):definitions+=f'Toom{n}==Toom3Multiplication({"ToomLeaf"if n==1 else"Toom"+str(n-1)},128@SingleInteger pretend SNat);\n'
    client=client[:pos]+definitions+client[pos:]
    branches=''.join(f' else if kind={n+4} then {{query:=size$L12Test(Toom{n});product:=run$L12Test(Toom{n});}}\n'for n in range(1,4))
    client=client.replace(' else if kind=3 then {',branches+' else if kind=3 then {')
(w/'l1.13-client.as').write_text(client)
run('client',[root/'bin/aldor','-laxllib','-Q'+str(a.q),'-Fao','-Fc','-Ffm','l1.13-client.as'])
run('client-c',[*flags,*hooks,'-Werror=uninitialized','-c','l1.13-client.c','-o','client.o'])
c=(w/'l1.13-client.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];g=re.search(r'extern FiClos (G_\w+);',c)[1]
decl=['#include "foam_c.h"',f'extern int {init}(void);',f'extern FiClos {g};']
for ret,name,args in re.findall(r'^(Fi\w+|void)\n(l12\w+)\((.*?)\)\n\{',c,re.M|re.S):decl.append('extern '+ret+' '+name+'('+args+');')
(w/'entry.h').write_text('\n'.join(decl)+'\n');(w/'init.h').write_text(f'static void taskInit(void){{fiInitialiseFpu();{init}();((void(*)(FiEnv)){g}->prog->fun)({g}->env);}}\n')
driver=(base/'bench/l1.12-driver.c').read_text()
driver=driver.replace('c==-4?3:c<0?2:c?1:0','c<=-6?-c-1:c==-5?4:c==-4?3:c<0?2:c?1:0')
driver=driver.replace('W(c>0?c:32)','W(c==-5?40:c>0?c:32)')
driver=driver.replace('if(bytes||ac||storageBytes)fail("prepared product allocation");','if((bytes||ac||storageBytes)&&!(k<count&&cuts[k]==-5))fail("prepared product allocation");')
profileFlags=[]
if a.profile:
    driver='#include "profile.h"\n'+driver;driver=driver.replace('storageReset();unsigned long before=stoBytesAlloc,gc=collections;uint64_t start=ticks();',
        'l13Reset();storageReset();unsigned long before=stoBytesAlloc,gc=collections;uint64_t start=ticks();')
    driver=driver.replace('if(s>=0)report(k<count?cuts[k]:k==count?-2:-3,s,it,elapsed,bytes,ac,collections-gc,nw);',
        'if(s>=0){report(k<count?cuts[k]:k==count?-2:-3,s,it,elapsed,bytes,ac,collections-gc,nw);if(k<count)l13Report(cuts[k],s,it,elapsed);}')
    shutil.copyfile(base/'bench/l1.13-profile.h',w/'profile.h');shutil.copyfile(base/'bench/l1.13-profile.c',w/'profile.c')
    profileFlags=['profile.c']
(w/'driver.c').write_text(driver)
run('counts',[*flags,'-c',base/'test/storage-count.c','-o','count.o'])
run('link',[*flags,*hooks,'-I'+str(w),'driver.c',*profileFlags,*[n+'.o'for n in providers],'client.o','count.o',
    '-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-L/opt/homebrew/opt/gmp/lib','-lgmp','-Wl,-map,bench.map','-o','bench'])
run('assembly',['/usr/bin/otool','-tvV','bench'])
(w/'source-manifest.json').write_text(json.dumps({p.name:sha(p)for p in w.iterdir()if p.is_file()and p.suffix in['.as','.c','.fm','.ao','.o','.h']},indent=2)+'\n')
print('PASS source-matched',a.tag,root,'natural',a.natural,'profile',a.profile,flush=True)
