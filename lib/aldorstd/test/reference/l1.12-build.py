"""Small source-matched native cohorts for the focused multiplication comparison."""
from pathlib import Path
import ast, hashlib, json, os, re, shutil, subprocess, sys

BASE=Path(__file__).resolve().parent.parent
WORK=BASE/'build/L1.12'
ROOT=(Path.home()/'bin/aldor'/os.uname().machine/'vCurrent').resolve()
CC='/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang'
ENV=dict(os.environ,ALDORROOT=str(ROOT),PATH=str(ROOT/'bin')+os.pathsep+os.environ['PATH'],
         TMPDIR=str(WORK/'tmp'),CLANG_MODULE_CACHE_PATH=str(WORK/'tmp/clang-cache'),
         PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0')
PROVIDERS=next(ast.literal_eval(n.value)for n in ast.parse((BASE/'test/radix-public-check.py').read_text()).body
               if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='providers'for t in n.targets))
HOOKS=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
CCFLAGS=[CC,'-std=c99','-O3','-I'+str(ROOT/'include'),'-I/opt/homebrew/opt/gmp/include']

def run(w,label,args,**kwargs):
    p=subprocess.run(list(map(str,args)),cwd=w,env=ENV,capture_output=True,text=True,
                     timeout=kwargs.pop('timeout',240),**kwargs)
    (w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
    file=w/'commands.json';rows=json.loads(file.read_text())if file.exists()else[]
    rows.append(dict(argv=list(map(str,args)),exit=p.returncode));file.write_text(json.dumps(rows,indent=2)+'\n')
    assert p.returncode==0,(label,p.returncode,(p.stdout+p.stderr)[-4000:])
    return p

def build(tag,source=None,q=3):
    w=WORK/tag/('Q'+str(q));w.mkdir(parents=True,exist_ok=True)
    source=Path(source)if source else BASE/'src'
    original=json.loads((WORK/'environment.json').read_text())
    assert str(ROOT)==original['root']
    for name,h in original['hashes'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,name
    receiptsFile=w/'receipts.json';receipts=json.loads(receiptsFile.read_text())if receiptsFile.exists()else{}
    headers=['storage','span-rep','integer-rep','modular-body','ntt-kernel']
    headerHash=hashlib.sha256(b''.join((source/(n+'.as')).read_bytes()for n in headers)).hexdigest()
    dirty=receipts.get('__headers__')!=headerHash
    for n in headers:shutil.copyfile(source/(n+'.as'),w/(n+'.as'))
    for n in PROVIDERS:
        data=(source/(n+'.as')).read_bytes();h=hashlib.sha256(data).hexdigest()
        dirty=dirty or receipts.get(n)!=h or not(w/(n+'.o')).exists()
        if dirty:
            (w/(n+'.as')).write_bytes(data)
            run(w,n+'-aldor',[ROOT/'bin/aldor','-laxllib','-Q'+str(q),'-Fao','-Fc','-Ffm',n+'.as'])
            run(w,n+'-c',[*CCFLAGS,*HOOKS,'-c',n+'.c','-o',n+'.o'])
            receipts[n]=h
        receipts['__headers__']=headerHash;receiptsFile.write_text(json.dumps(receipts,indent=2)+'\n')
    for name,path in [('l1.12-client',BASE/'bench/l1.12-client.as')]:
        shutil.copyfile(path,w/(name+'.as'))
        run(w,name+'-aldor',[ROOT/'bin/aldor','-laxllib','-Q'+str(q),'-Fao','-Fc','-Ffm',name+'.as'])
        run(w,name+'-c',[*CCFLAGS,*HOOKS,'-Werror=uninitialized','-c',name+'.c','-o',name+'.o'])
    c=(w/'l1.12-client.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];g=re.search(r'extern FiClos (G_\w+);',c)[1]
    declarations=['#include "foam_c.h"',f'extern int {init}(void);',f'extern FiClos {g};']
    for result,name,args in re.findall(r'^(Fi\w+|void)\n(l12\w+)\((.*?)\)\n\{',c,re.M|re.S):
        declarations.append('extern '+result+' '+name+'('+args+');')
    (w/'entry.h').write_text('\n'.join(declarations)+'\n')
    (w/'init.h').write_text(f'static void taskInit(void){{fiInitialiseFpu();{init}();((void(*)(FiEnv)){g}->prog->fun)({g}->env);}}\n')
    run(w,'counter-c',[*CCFLAGS,'-c',BASE/'test/storage-count.c','-o','count.o'])
    shutil.copyfile(BASE/'bench/l1.12-driver.c',w/'driver.c')
    run(w,'link',[*CCFLAGS,*HOOKS,'-I'+str(w),'driver.c',
                  *[n+'.o'for n in PROVIDERS],'l1.12-client.o','count.o','-L'+str(ROOT/'lib'),'-laxllib','-lfoam','-lm',
                  '-L/opt/homebrew/opt/gmp/lib','-lgmp','-Wl,-map,bench.map','-o','bench'])
    run(w,'assembly',['/usr/bin/otool','-tvV',w/'bench'])
    return w

if __name__=='__main__':
    w=build(sys.argv[1],sys.argv[2]if len(sys.argv)>2 else None,int(sys.argv[3])if len(sys.argv)>3 else 3)
    print('PASS source-matched cohort',w)
