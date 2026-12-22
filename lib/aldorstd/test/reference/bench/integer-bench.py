"""Two separate cutoff experiments; repeated native timings and raw evidence."""
from pathlib import Path
import json,os,re,shutil,statistics,subprocess,sys
if hasattr(sys,'set_int_max_str_digits'):sys.set_int_max_str_digits(0)
base=Path(__file__).resolve().parent.parent;w=base/'build';root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH']);commands=[]
env.pop('L1_ALLOC_CONTROL',None)
if '--alloc-control' in sys.argv:env['L1_ALLOC_CONTROL']='1'
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,capture_output=True,text=True,timeout=600);commands.append(dict(argv=args,exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
 if p.returncode or p.stderr:raise RuntimeError(label+': '+(p.stdout+p.stderr)[-2000:])
 return p
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','arithmetic-algorithms','classical-multiplication','karatsuba-core','karatsuba','division-core','classical-division','modular','ntt-field','ntt','hybrid-multiplication','recip-core','reciprocal-division','radix-parameters','radix-conversion','recursive-radix','hybrid-division','integer-core','integer-functions','new-integer','bigint-producer','bigint-controls','karatsuba-code','mini-core','mini-bigint','mini-compare']
# Generic category client is compiled independently; configure outside timing.
shutil.copyfile(base/'test/karatsuba-code.as',w/'karatsuba-code.as');run('bench-category-client',[root/'bin/aldor','-laxllib','-Q3','-Fao','-Fc','-Ffm','karatsuba-code.as'])
code=(w/'bigint-client.c').read_text()
def sym(s):return re.search(r'\b(INIT__0_\w+)\(void\)',s)[1],re.search(r'extern FiClos (G_\w+);',s)[1]
i,g=sym(code);decl='';initial=''
for stem in ['bigint-controls','karatsuba-code','mini-core','mini-bigint','mini-compare']:
 ei,eg=sym((w/(stem+'.c')).read_text());decl+=f'extern int {ei}(void);extern FiClos {eg};\n';initial+=f'{ei}();((void(*)(FiEnv)){eg}->prog->fun)({eg}->env);\n'
micro_cases=[]
for op,name in [(0,'add'),(1,'sub'),(2,'mul')]:
 for tag,x,y in [('small',123,-77),('promote',(1<<47)-1,((1<<47)-1)*(-1 if op==1 else 1)),('mixed',(1<<256)-1,-((1<<45)+1)),('allocated-8',(1<<512)-1,(1<<509)+13),('allocated-64',(1<<4096)-1,(1<<4003)+13)]:
  v=x+y if op==0 else x-y if op==1 else x*y;micro_cases.append('{'+','.join([json.dumps(tag+'-'+name),json.dumps(str(x)),json.dumps(str(y)),json.dumps(str(v)),str(op)])+'}')
for bits in [256,4096,16384]:
 x=(1<<bits)-1;v=x//0xffffffffffffffc5;micro_cases.append('{'+','.join([json.dumps('digit-division-'+str(bits)),json.dumps(str(x)),json.dumps('0'),json.dumps(str(v)),'3'])+'}')
s=(base/'bench/integer-bench.c').read_text().replace('MICRO_CASES',',\n'.join(micro_cases)).replace('TASK_INIT()',i+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){g}->prog->fun)({g}->env)').replace('EXTRA_DECLARATIONS',decl).replace('EXTRA_INITIALIZE',initial);(w/'integer-bench-driver.c').write_text(s)
cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
for stem in providers:run(stem+'-ibc',[*cc,*inst,'-c',stem+'.c','-o',stem+'-ibc.o'])
shutil.copyfile(base/'test/storage-count.c',w/'storage-count.c');run('integer-count',[*cc,'-c','storage-count.c','-o','storage-count-ibc.o'])
run('integer-bench-link',[*cc,*inst,'integer-bench-driver.c',*[s+'-ibc.o' for s in providers],'storage-count-ibc.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','integer-bench'])
if '--build-only' in sys.argv:print('Built integer benchmark');raise SystemExit(0)
stage='recursive' if '--recursive' in sys.argv else 'refine' if '--refine' in sys.argv else 'crossover' if '--crossover' in sys.argv else 'verification' if '--verification' in sys.argv else 'holdout' if '--holdout' in sys.argv else 'micro' if '--micro' in sys.argv else 'kernel-top' if '--kernel-top' in sys.argv else 'top';selected=next((a.split('=')[1] for a in sys.argv if a.startswith('--cutoff=')),'32')
if stage in ['top','crossover','holdout','verification','micro']:
 configured=re.search(r'recursiveDefault ==> \((\d+)@SingleInteger',(base/'src/integer-core.as').read_text())[1]
 assert selected==configured,'Public measurements must use the configured Integer recursive cutoff'
if stage in ['top','crossover','holdout','verification']:
 sizes=[8,16,24,32,48,64,80,96,128,160,192,256,384,512,768,1024] if stage=='top' else [33,35,36,38,40,42,44,46,48,50,56,60,64] if stage=='crossover' else [47,49,73,111,127,129,219,517] if stage=='holdout' else [67,103,137,229,541,1009]
 output=[]
 for n in sizes:
  for ratio in ([1,3,7,19,32] if stage=='verification' else [1,2,4,8,16]):
   for pattern in range(3):
    output.append(run(f'integer-{stage}-{n}-{n*ratio}-{pattern}',[w/'integer-bench',selected,'pair',n,n*ratio,pattern]).stdout)
 p=subprocess.CompletedProcess([],0,stdout=''.join(output));(w/('integer-'+stage+'.out')).write_text(p.stdout)
else:p=run('integer-'+stage,[w/'integer-bench',selected,'top' if stage=='kernel-top' else stage])
results={}
if stage=='micro':
 for line in p.stdout.splitlines():
  _,name,provider,sample,it,ns,ac,ab=line.split();r=results.setdefault((name,provider),dict(name=name,provider=provider,iterations=int(it),samples_ns=[],allocations=int(ac),bytes=int(ab)));r['samples_ns'].append(int(ns))
 for r in results.values():
  assert len(r['samples_ns'])==5;r['median_ns']=statistics.median(r['samples_ns'])/r['iterations'];print(r['name'],r['provider'],round(r['median_ns'],2),'ns/op',r['allocations'],'generated calls',r['bytes'],'runtime bytes')
 (w/'integer-micro-results.json').write_text(json.dumps(dict(results=list(results.values()),commands=commands),indent=2)+'\n');print('PASS micro',len(results),'configurations x 5; results validated');raise SystemExit(0)
for line in p.stdout.splitlines():
 st,nx,ny,c,pattern,sample,kind,it,ns,ac,ab=line.split();key=(int(nx),int(ny),int(c),int(pattern),kind);r=results.setdefault(key,dict(nx=int(nx),ny=int(ny),cutoff=int(c),pattern=int(pattern),kind=kind,iterations=int(it),samples_ns=[],allocations=int(ac),bytes=int(ab)));r['samples_ns'].append(int(ns));assert r['allocations']==int(ac);r.setdefault('bytes_samples',[]).append(int(ab))
for r in results.values():
 assert len(r['samples_ns'])==5
 samples=[n/r['iterations'] for n in r['samples_ns']];r['bytes']=statistics.median(r['bytes_samples']);r['median_ns']=statistics.median(samples);r['min_ns']=min(samples);r['max_ns']=max(samples)
(w/('integer-'+stage+'-results.json')).write_text(json.dumps(dict(results=list(results.values()),commands=commands),indent=2)+'\n')
print('PASS',stage,len(results),'configurations x 5; all independent C result comparisons pass')
if stage in ['recursive','refine']:
 for c in sorted({r['cutoff'] for r in results.values()}):
  ratios=[]
  for r in results.values():
   if r['cutoff']!=c:continue
   peers=[v['median_ns'] for v in results.values() if (v['nx'],v['ny'],v['pattern'])==(r['nx'],r['ny'],r['pattern'])]
   ratios.append(r['median_ns']/min(peers))
  print(c,'median relative to fastest',round(statistics.median(ratios),3),'worst',round(max(ratios),3))
else:
 for ratio in [1,2,4,8,16]:
  for n in sorted({r['nx'] for r in results.values()}):
   for kind in ['kernel','public']:
    peers=[r for r in results.values() if r['nx']==n and r['ny']==n*ratio and r['kind']==kind]
    if not peers:continue
    a=statistics.median([r['median_ns'] for r in peers if r['cutoff']==0]);b=statistics.median([r['median_ns'] for r in peers if r['cutoff']!=0]);print(ratio,n,kind,round(a,1),round(b,1),round(a/b,3))
