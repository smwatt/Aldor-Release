"""L1.11 local source-matched cohorts; no installed or repository-external writes."""
from pathlib import Path
import ast,hashlib,json,os,re,shutil,subprocess
BASE=Path(__file__).resolve().parent.parent
ROOT=(Path.home()/'bin/aldor'/os.uname().machine/'vCurrent').resolve()
PROFILE=dict(line.split('=',1)for line in (ROOT/'.aldor-build-profile').read_text().splitlines()if'='in line)
CC=os.environ.get('HOST_CC',PROFILE['cc'])
TMP=BASE/'build/L1.11-tmp';TMP.mkdir(exist_ok=True)
ENV=dict(os.environ,ALDORROOT=str(ROOT),PATH=str(ROOT/'bin')+os.pathsep+os.environ['PATH'],TMPDIR=str(TMP),CLANG_MODULE_CACHE_PATH=str(TMP/'clang-cache'),PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0')
PROVIDERS=next(ast.literal_eval(n.value)for n in ast.parse((BASE/'test/radix-public-check.py').read_text()).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='providers'for t in n.targets))
def run(w,label,args,required=True,**kw):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,env=ENV,text=True,capture_output=True,timeout=kw.pop('timeout',240),**kw)
 (w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
 f=w/'commands.json';rows=json.loads(f.read_text())if f.exists()else[];rows.append(dict(argv=args,cwd=str(w),exit=p.returncode));f.write_text(json.dumps(rows,indent=2)+'\n')
 if required:assert p.returncode==0,(label,p.returncode,(p.stdout+p.stderr)[-4000:])
 return p
def build(q='Q3',extra=()):
 w=BASE/'build'/('L1.11-'+q);w.mkdir(exist_ok=True)
 baseline=json.loads((BASE/'build/L1.11-baseline/environment.json').read_text())
 assert str(ROOT)==baseline['root']
 for name,h in baseline['hashes'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,('installation changed',name)
 for name in ['storage','span-rep','integer-rep','modular-body','ntt-kernel']:
  shutil.copy2(BASE/'src'/(name+'.as'),w/(name+'.as'))
 cc=[CC,'-std=c99','-O3','-DFOAM_BOX_REP='+PROFILE['boxing'],'-I'+str(ROOT/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0AllocScalar=storageScalarAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
 rf=w/'receipts.json';receipts=json.loads(rf.read_text())if rf.exists()else{}
 headerHash=hashlib.sha256(b''.join((BASE/'src'/(name+'.as')).read_bytes()for name in ['storage','span-rep','integer-rep','modular-body','ntt-kernel'])).hexdigest();dirty=receipts.get('__headers__')!=headerHash
 for name in PROVIDERS+list(extra):
  text=(BASE/'src'/(name+'.as')).read_bytes();h=hashlib.sha256(text).hexdigest()
  dirty=dirty or receipts.get(name)!=h or not(w/(name+'.o')).exists()
  if dirty:
   (w/(name+'.as')).write_bytes(text);flags=['-Q0']if q=='Q0'else['-Q3','-Qno-inline']if q=='noinline'else['-Q3']
   run(w,name+'-aldor',[ROOT/'bin/aldor','-laxllib',*flags,'-Fao','-Fc','-Ffm',name+'.as'])
   run(w,name+'-c',[*cc,*inst,'-c',name+'.c','-o',name+'.o']);receipts[name]=h;rf.write_text(json.dumps(receipts,indent=2)+'\n')
 receipts['__headers__']=headerHash;rf.write_text(json.dumps(receipts,indent=2)+'\n')
 run(w,'counter',[*cc,'-c',BASE/'test/storage-count.c','-o','count.o'])
 return w,cc,inst
def initializer(w,name,prefix):
 c=(w/(name+'.c')).read_text();i=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];g=re.search(r'extern FiClos (G_\w+);',c)[1]
 return f'extern int {i}(void);extern FiClos {g};\nstatic void {prefix}(void){{{i}();((void(*)(FiEnv)){g}->prog->fun)({g}->env);}}\n'
if __name__=='__main__':
 import sys
 w,_,_=build(sys.argv[1]if len(sys.argv)>1 else'Q3',sys.argv[2:]);print('PASS built',w)
