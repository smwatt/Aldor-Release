"""Focused same-toolchain native measurements; no allocation in timed loops."""
from pathlib import Path
import json,os,re,shutil,statistics,subprocess,sys
base=Path(__file__).resolve().parent.parent;w=base/'build'
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
commands=[]
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,capture_output=True,text=True,timeout=60)
 commands.append(dict(argv=args,exit=p.returncode))
 (w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
 if p.returncode or (label=='digit-timings' and p.stderr):raise RuntimeError(label+': '+p.stdout[-1500:]+p.stderr)
 return p
code=(w/'digit-code.c').read_text();mini=(w/'mini-b41-7a-client.c').read_text()
def symbols(s):return re.search(r'\b(INIT__0_\w+)\(void\)',s)[1],re.search(r'extern FiClos (G_\w+);',s)[1]
def clos(s,name):return re.search(r'extern FiClos (G_\w+_'+name+r');',s)[1]
init,glob=symbols(code);mi,mg=symbols(mini)
source=(base/'bench/digit-bench.c').read_text().replace('DIGIT_INIT()',init+'()').replace('DIGIT_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)')
source=source.replace('MINI_DECLARATIONS',f'extern int {mi}(void);\nextern FiClos {mg};\n'+''.join('extern FiClos '+clos(mini,n)+';\n' for n in ['b7Row','b7Set','b7Aug']))
source=source.replace('MINI_INIT()',mi+'()').replace('MINI_INITIALIZE',f'((void(*)(FiEnv)){mg}->prog->fun)({mg}->env)')
source=source.replace('DIGIT_CLOSURES',','.join(clos(code,n) for n in ['digitAdd','digitSub','digitMulOne','digitAddRow','digitSubRow','digitDivOne','digitProduct','digitAugment']))
source=source.replace('MINI_CLOSURES',','.join(clos(mini,n) for n in ['b7Row','b7Set','b7Aug']))
(w/'digit-bench-driver.c').write_text(source)
shutil.copyfile(base.parent/'distro/modernization/tests/foam-b41-7a-reference.c',w/'mini-reference.c')
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','arithmetic-algorithms','classical-multiplication','mini-core','mini-bigint','mini-b41-7a-client']
cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')]
for stem in providers:
 run(stem+'-bench-compile',[*cc,'-c',stem+'.c','-o',stem+'-bench.o'])
run('digit-bench-link',[*cc,'digit-bench-driver.c','mini-reference.c',*[s+'-bench.o' for s in providers],'-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','digit-bench'])
if '--build-only' in sys.argv:
 print('Built digit benchmark/native inspection driver');raise SystemExit(0)
p=run('digit-timings',[w/'digit-bench'])
names=['add','subtract','mul-digit','add-row','sub-row','div-digit','classical-set','classical-augment']
results={}
for line in p.stdout.splitlines():
 op,n,m,provider,sample,it,ns,checksum=map(int,line.split());key=(op,n,m,provider)
 r=results.setdefault(key,dict(operation=names[op],n=n,m=m,provider=['Aldor','Mini','C'][provider],iterations=it,samples_ns=[],checksum=checksum))
 assert r['iterations']==it and r['checksum']==checksum
 r['samples_ns'].append(ns)
for r in results.values():
 assert len(r['samples_ns'])==3
 r['median_ms']=statistics.median(r['samples_ns'])/1e6
 r['ns_per_unit']=statistics.median(r['samples_ns'])/(r['iterations']*(r['n']*r['m'] if r['operation'].startswith('classical') else r['n']))
 print(f"{r['operation']:18} {r['n']:4}x{r['m']:<4} {r['provider']:5} {r['median_ms']:8.3f} ms {r['ns_per_unit']:7.3f} ns/unit",flush=True)
assert len(results)==69,len(results)
(w/'digit-bench.json').write_text(json.dumps(dict(results=list(results.values()),commands=commands),indent=2)+'\n')
print('PASS digit benchmarks: 69 configurations x 3 samples; all result/guard checks pass')
