"""Independent full-range ternary digit arithmetic, aliases and allocation."""
from pathlib import Path
import argparse,json,os,random,re,subprocess
parser=argparse.ArgumentParser();parser.add_argument('--tag',default='');args=parser.parse_args()
base=Path(__file__).resolve().parent.parent;root=Path(os.environ.get('ALDOR_ROOT',str(Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))).resolve()
tmp=base/'build/ternary-tmp';tmp.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,ALDORROOT=str(root),TMPDIR=str(tmp));rng=random.Random(133333);M=(1<<64)-1;G=0xfedcba9876543210
cases=[]
for nr in [0,1,2,3,4,7,16,39,40,41,128]:
 for pattern in range(6):
  for sign in [0,1]:
   for alias in range(5):
    lengths=[nr]*3 if alias else[rng.randrange(nr+1)for _ in range(3)]
    arrays=[]
    for index,n in enumerate(lengths):
     a=[rng.getrandbits(64)for _ in range(n)]
     if pattern==1:a=[M]*n
     if pattern==2:a=[0 if index<2 else M]*n
     if pattern==3:a=[M if index<2 else 0]*n
     if pattern==4:a=[M if (i+index)%2 else 0 for i in range(n)]
     if pattern==5:a=[rng.choice([0,1,M])for _ in range(n)]
     arrays.append(a)
    source=arrays if alias!=4 else[arrays[0]]*3
    values=[sum(d<<(64*i)for i,d in enumerate(a))for a in source]
    high,low=divmod(values[0]+values[1]+(-values[2]if sign else values[2]),1<<(64*nr))
    result=[(low>>(64*i))&M for i in range(nr)]
    after=[[G]*(i+2)+a.copy()+[G]*3 for i,a in enumerate(arrays)]
    resultStart=alias+1 if alias in[1,2,3]else 2
    if alias in[1,2,3]:after[alias-1][resultStart:resultStart+nr]=result
    if alias==4:after[0][2:2+nr]=result
    expected=[high]+sum(after,[])+[G]*2+result+[G]*3
    cases.append((nr,lengths,sign,alias,arrays,expected))
results=[];commands=[]
for q in [3,0]:
 w=base/'build'/f'karatsuba{("-"+args.tag)if args.tag else""}-Q{q}'
 client=(w/'karatsuba-code.as').read_text().replace('#library Algorithms','#library D "digit-arithmetic.ao"\nimport from D,DigitArithmetic;\ninline from DigitArithmetic;\n#library Algorithms',1)
 client+='''
export {kTriple:(DigitSpanRW,DigitSpan,DigitSpan,DigitSpan,Boolean)->Int;}to Foreign C;
kTriple(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,t:DigitSpan,minus?:Boolean):Int=={
 if minus? then setAddSub!(r,x,y,t)else(coerce(setAdd!(r,x,y,t))$Digit pretend Int);
}
''';(w/'triple-code.as').write_text(client)
 def run(label,args,**kw):
  p=subprocess.run(list(map(str,args)),cwd=w,env=env,text=True,capture_output=True,timeout=180,**kw)
  commands.append(dict(argv=list(map(str,args)),exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
  assert p.returncode==0,(label,p.stdout+p.stderr);return p
 run('triple-compile',[root/'bin/aldor','-laxllib','-Q'+str(q),'-Fao','-Fc','-Ffm','triple-code.as'])
 c=(w/'triple-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];g=re.search(r'extern FiClos (G_\w+);',c)[1]
 driver=r'''#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include "triple-code.c"
extern unsigned long storageCounts[32],stoBytesAlloc;extern void storageReset(void);
#define W(n) ((FiWord)(uintptr_t)(n))
static uint64_t read64(void){uint64_t x;if(scanf("%"SCNu64,&x)!=1)exit(3);return x;}
int main(void){fiInitialiseFpu();INIT();((void(*)(FiEnv))GLOBAL->prog->fun)(GLOBAL->env);unsigned cases=read64();
for(unsigned ci=0;ci<cases;++ci){unsigned nr=read64(),ns[3];for(int k=0;k<3;++k)ns[k]=read64();unsigned sign=read64(),alias=read64();
FiWord arrays[3],views[3];uint64_t*original[3];for(int k=0;k<3;++k){arrays[k]=kArray(W(ns[k]+k+5));original[k]=malloc((ns[k]+1)*8);for(unsigned i=0;i<ns[k];++i)original[k][i]=read64();views[k]=kRO(arrays[k],W(k+2),W(k+2+ns[k]));}
FiWord result=kArray(W(nr+5));unsigned resultStart=2;FiWord storage=result;
if(alias){unsigned k=alias==4?0:alias-1;storage=arrays[k];resultStart=k+2;}
FiWord r=kRW(storage,W(resultStart),W(resultStart+nr));long high=0;unsigned long bytes=0,count=0;
for(int pass=0;pass<2;++pass){for(int k=0;k<3;++k){for(unsigned i=0;i<ns[k]+k+5;++i)kPut(arrays[k],W(i),W(UINT64_C(0xfedcba9876543210)));for(unsigned i=0;i<ns[k];++i)kPut(arrays[k],W(i+k+2),W(original[k][i]));}for(unsigned i=0;i<nr+5;++i)kPut(result,W(i),W(UINT64_C(0xfedcba9876543210)));
if(ci%13==0)fiStoForceGC();storageReset();unsigned long before=stoBytesAlloc;
high=(intptr_t)kTriple(r,views[0],alias==4?views[0]:views[1],alias==4?views[0]:views[2],W(sign));bytes=stoBytesAlloc-before;count=0;for(int k=0;k<32;++k)count+=storageCounts[k];}
printf("%lu %lu %ld",count,bytes,high);for(int k=0;k<3;++k)for(unsigned i=0;i<ns[k]+k+5;++i)printf(" %"PRIu64,(uint64_t)(uintptr_t)kGet(arrays[k],W(i)));
printf(" %"PRIu64" %"PRIu64,UINT64_C(0xfedcba9876543210),UINT64_C(0xfedcba9876543210));for(unsigned i=0;i<nr;++i)printf(" %"PRIu64,(uint64_t)(uintptr_t)kGet(storage,W(resultStart+i)));for(int i=0;i<3;++i)printf(" %"PRIu64,UINT64_C(0xfedcba9876543210));puts("");for(int k=0;k<3;++k)free(original[k]);}
return 0;}
'''.replace('INIT()',init+'()').replace('GLOBAL',g)
 # Check the actual destination guards too; alias guards are included above.
 driver=driver.replace('printf(" %"PRIu64" %"PRIu64,UINT64_C(0xfedcba9876543210),UINT64_C(0xfedcba9876543210));','printf(" %"PRIu64" %"PRIu64,(uint64_t)(uintptr_t)kGet(storage,W(resultStart-2)),(uint64_t)(uintptr_t)kGet(storage,W(resultStart-1)));')
 driver=driver.replace('printf(" %"PRIu64,UINT64_C(0xfedcba9876543210));puts','printf(" %"PRIu64,(uint64_t)(uintptr_t)kGet(storage,W(resultStart+nr+i)));puts')
 (w/'triple-driver.c').write_text(driver)
 flags=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];hooks=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
 providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','arithmetic-algorithms','classical-multiplication','karatsuba-core','karatsuba']
 run('triple-link',[*flags,*hooks,'triple-driver.c',*[s+'.o'for s in providers],'count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','triple'])
 data=str(len(cases))+'\n'+''.join(' '.join(map(str,[nr]+ns+[sign,alias]+sum(arrays,[])))+'\n'for nr,ns,sign,alias,arrays,e in cases)
 (w/'triple-cases.txt').write_text(data);r=run('triple-oracle',[w/'triple'],input=data);rows=r.stdout.splitlines();assert len(rows)==len(cases)and not r.stderr
 checks=0;maximum=0
 for i,(line,case)in enumerate(zip(rows,cases)):
  count,bytes_,*values=map(int,line.split());assert values==case[-1],(q,i,case[:4],values[:12],case[-1][:12])
  if q==3:assert count==bytes_==0,(i,count,bytes_)
  maximum=max(maximum,bytes_);checks+=len(values)
 results.append(dict(q=q,contracts=len(cases),checks=checks,maxBytes=maximum));print('PASS ternary digit arithmetic',results[-1],flush=True)
(base/'build'/('ternary'+('-'+args.tag if args.tag else'')+'-results.json')).write_text(json.dumps(dict(results=results,commands=commands),indent=2)+'\n')
