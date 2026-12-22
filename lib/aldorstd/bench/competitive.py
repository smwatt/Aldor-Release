#!/usr/bin/env python3
# competitive.py: AS1.1: installed public clients, prepared kernels and
# independent oracles.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""AS1.1: installed public clients, prepared kernels and independent oracles.

No installation is modified. --std-root must already contain AldorStd; see
README.md for building an owned installation. Build/check and timing phases
are separate so compilation cannot contaminate this runner's measurements.
"""
from pathlib import Path
from functools import lru_cache
import argparse,hashlib,json,math,os,random,re,shutil,statistics,subprocess,time

HERE=Path(__file__).resolve().parent

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dense(bits,seed=0):return random.Random(0xA511+bits*97+seed).getrandbits(bits)|(1<<(bits-1))
def fib(n):
    a,b=0,1
    for _ in range(n):a,b=b,a+b
    return a
def root(x,k):
    lo,hi=0,1<<((x.bit_length()+k-1)//k)
    while lo+1<hi:
        m=(lo+hi)//2
        if m**k<=x:lo=m
        else:hi=m
    return hi if hi**k==x else lo
@lru_cache(maxsize=1)
def reference_division(x,y):
    # Independent Python oracle, outside all clocks. Reuse it for the same
    # operands across providers and q/r/qr/mod cases, including metadata.
    q=abs(x)//abs(y)*(-1 if (x<0)!=(y<0) else 1)
    return q,x-q*y
def oracle(op,x,y,z,k):
    q,r=reference_division(x,y)if op in [3,4,5,10]and y else(0,0)
    if op==0:a=x+y
    elif op==1:a=x-y
    elif op==2:a=x*y
    elif op in [3,5]:a=q
    elif op==4:a=r
    elif op==6 or op==15:a=math.gcd(x,y)
    elif op==7:a=x**y
    elif op==8:a=-x
    elif op==9:a=x*y+z
    elif op==10:a=x%abs(y)
    elif op==11:a=math.factorial(k)
    elif op==12:a=fib(k)
    elif op==13:a=((x*x+y)*x+z)*x+1
    elif op==14:a=pow(x,y,z)
    elif op==16:a=pow(x,-1,y)
    elif op==17:a=math.isqrt(x)
    elif op==18:a=root(x,k)
    else:a=x
    return a,r if op==5 else 0,0

def cases(extended):
    out=[]
    def add(name,op,x,y=1,z=1,k=0,family='public',it=100,providers=None):
        out.append(dict(name=name,op=op,x=x,y=y,z=z,k=k,family=family,iterations=it,providers=providers))
    for op in [0,1,2,3,4,5,6,8,9,10,13]:add('small-'+str(op),op,12345,37,5,it=100000)
    add('small-compare',0,12345,37,family='compare',it=1000000,providers=['standard','historical','gmp-reuse'])
    add('polynomial-common-immediate',13,5,3,1,it=100000)
    add('polynomial-allocated',13,dense(129,5),3,1,it=100)
    for order in [0,1]:
        for op in [0,1,2,3,4]:
            x,y=(37,dense(257,9))if not order else(dense(257,9),37)
            add(f'mixed-{order}-{op}',op,x,y,it=100)
    for b in [46,47,48,61,62,63,64]:
        for op,y in [(0,17),(1,-17),(2,3)]:add(f'boundary-{b}-{op}',op,(1<<b)-1,y,it=2000)
    for name,x in [('new-negative-boundary',-(1<<47)),('old-negative-boundary',-((1<<62)-1))]:
        for op,y in [(0,-17),(1,17),(2,3)]:add(name+'-'+str(op),op,x,y,it=2000)
    for sign in [1,-1]:add('common-mul-promotion-'+str(sign),2,sign*((1<<40)+1),(1<<40)+3,it=10000)
    for op in [0,1,2,3,4,8,30,31,32,20,21]:
        add('loop-'+str(op),op,17 if op not in [20,21]else 1,-1 if op in [2,32]else 1,k=4 if op in [20,21]else 0,family='loop',it=100000 if op in [20,21]else 1000000,providers=['standard','historical','gmp-reuse'])
    sizes=[1,2,4,8,16,32,64,128,256,1024,4096,16384,65536,131072] if extended else [2,64,1024,16384,131072]
    for n in sizes:
        x,y=dense(n*64,1),dense(n*64-1,2)
        for op in [0,1]:
            for family in ['public','prepared']:add(f'{family}-{op}-{n}',op,x,y,family=family,it=max(1,min(200,20000//n)))
        if extended:
            for label,op,a,b in [('carry',0,(1<<(n*64))-1,1),('borrow',1,1<<(n*64),1),('cancel',1,x,x),('unequal',0,x,dense(max(1,n*16),9))]:
                add(f'{label}-{n}',op,a,b,it=max(1,min(100,20000//n)))
    sizes=[2,4,8,16,32,48,63,64,65,128,256,512,1024,4096,16384,32768,131072] if extended else [4,32,64,1024,4096,32768,131072]
    for n in sizes:
        for family in ['public','prepared']:
            add(f'{family}-mul-{n}',2,dense(n*64,3),dense(n*64,4),family=family,it=max(1,min(100,30000//(n*n))))
    for n in ([4,8,16,32,64,128,256,1024] if extended else [8,64,256]):
        for op in [30,31]:add(f'row-{op}-{n}',op,dense(n*64,3),3,family='prepared',it=5000,providers=['standard','gmp-mpn'])
    for n,ratio in ([(64,2),(256,4),(1024,8),(4096,4),(32768,2)]if extended else[(128,4),(4096,2)]):
        for family in ['public','prepared']:add(f'{family}-mul-{n}x{ratio}',2,dense(n*64*ratio,5),dense(n*64,6),family=family,it=1)
    for n in ([1,16,128,1024,8192]if extended else[16,256,8192]):
        ratios=[(1,1),(5,4),(3,2),(2,1),(4,1),(8,1),(16,1)]if extended else[(2,1),(8,1)]
        for num,den in ratios:
            x,y=dense(n*64*num//den,7),dense(n*64,8)
            for op in ([3,4,5,10]if extended else[3,4,5]):
                add(f'div-{n}-{num}-{den}-{op}',op,x,y,it=max(1,min(20,10000//(n*n))))
                if op==5:add(f'kernel-div-{n}-{num}-{den}',op,x,y,family='prepared',it=1)
    for n in ([1,64,1024,16384]if extended else[64,1024]):
        for op in [3,4,5,10]:add(f'word-division-{n}-{op}',op,dense(n*64,19),37,it=max(1,min(100,20000//n)))
    if extended:
        for op in [3,4,5]:add('large-division-'+str(op),op,dense(131072*64,7),dense(65536*64,8),it=1)
    for bits in [128,2048,8192]:
        x,y=dense(bits,13),dense(bits,14)
        add('gcd-'+str(bits),6,x,y,it=2)
        for op in [14,15,16,17,18]:
            a,b=x,y
            if op==14:b=65537
            if op==16:
                while math.gcd(a,b)!=1:b+=1
            add(f'math-{op}-{bits}',op,a,b,dense(bits,31)|1,k=3,it=2,providers=['standard','gmp-fresh','gmp-reuse']if op!=14 else None)
        add('power-'+str(bits),7,x,17,it=2)
        add('native-modular-power-'+str(bits),14,x,65537,dense(bits,31)|1,family='runtime',it=2)
    for n in [500,2000,6000]:add('gcd-fibonacci-'+str(n),6,fib(n+1),fib(n),it=1)
    for k in [100,1000]:
        add('factorial-'+str(k),11,1,k=k,it=2)
        add('fibonacci-'+str(k),12,1,k=k,it=2)
    for bits in ([64,256,8192,65536,1048576,2097152]if extended else[256,8192,1048576]):
        x=dense(bits,15)
        for op in [0,1,2,3,16,17]:add(f'text-{op}-{bits}',op,x,family='text',it=max(1,min(20,50000//bits)),providers=['standard','gmp-fresh','gmp-reuse']if op in [3,17]else None)
        for op in [0,1]:add(f'u16-{op}-{bits}',op,x,family='serialized',it=max(1,min(100,50000//bits)),providers=None if op==0 else['standard','historical','gmp-reuse'])
        add('bit-'+str(bits),0,x,k=bits//2,family='bits',it=10000,providers=['standard','historical','gmp-reuse'])
        add('word-bits-'+str(bits),64,x,k=bits//2,family='bits',it=10000,providers=['standard','gmp-reuse'])
    for n in ([1,16,64,512,16384]if extended else[16,512,16384]):
        radices=([10**19,2**32,0]+([10,10**9,10**18,3,3**40,36,36**12,2**64-59]if n in [16,512]else[]))if extended else[10**19,0]
        for radix in radices:
            for op in [0,1]:add(f'radix-{op}-{n}-{radix}',op,dense(n*64,25),k=radix,family='radix',it=1 if n>512 else 10,providers=['standard'])
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--std-root',type=Path,required=True);p.add_argument('--old-root',type=Path,required=True)
    p.add_argument('--std-version',default='1.5.3',help='Exact expected version of the primary AldorStd compiler')
    p.add_argument('--std-peer',action='append',default=[],metavar='VERSION=ROOT',help='Additional explicitly selected AldorStd compiler; same clients and interleaved rounds')
    p.add_argument('--gmp',type=Path,default=Path('/opt/homebrew/opt/gmp'))
    p.add_argument('--cc',default='/opt/local/bin/gcc-mp-15');p.add_argument('--output',type=Path,required=True)
    p.add_argument('--native-optimization',type=int,choices=range(4),default=3)
    p.add_argument('--no-aldorlib',action='store_true',help='Use the historical AxlLib adapter only; do not build an additional libaldor treatment')
    p.add_argument('--phase',choices=['build','check','measure','summarize'],default='check');p.add_argument('--extended',action='store_true')
    p.add_argument('--samples',type=int,default=5);p.add_argument('--budget',type=int,default=4);p.add_argument('--filter',default='')
    p.add_argument('--max-load',type=float,default=6.0,help='Do not begin timings above this one-minute load average')
    p.add_argument('--providers',default='',help='Comma-separated provider subset')
    p.add_argument('--counted-archive',type=Path,help='Diagnostic native archive decoded/instrumented from the same installed AO; never principal timings')
    p.add_argument('--resume',action='store_true',help='Keep completed, source-matched quiet rounds; retain superseded attempts')
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);commands=[]
    roots={'standard':a.std_root.resolve(),'historical':a.old_root.resolve(),'aldorlib':a.old_root.resolve()};gmp=a.gmp.resolve()
    if a.no_aldorlib:del roots['aldorlib']
    expectedVersions={'standard':a.std_version,'historical':'1.5.1','aldorlib':'1.5.1'}
    if a.std_peer and a.counted_archive:p.error('Counted archives must be measured separately for each compiler')
    for spec in a.std_peer:
        version,separator,path=spec.partition('=')
        if not separator or not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+(?:alpha)?',version):p.error('--std-peer requires VERSION=ROOT')
        label='standard-'+version
        if label in roots:p.error('Duplicate compiler label: '+label)
        roots[label]=Path(path).resolve();expectedVersions[label]=version
    def run(w,label,args,env,timeout=240):
        args=list(map(str,args));r=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=timeout)
        (w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr)
        commands.append(dict(cwd=str(w),argv=args,exit=r.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        if r.returncode:raise RuntimeError(label+': '+r.stdout+r.stderr)
        return r
    if a.phase=='build':
        metadata={}
        for name,rt in roots.items():
            w=out/name;w.mkdir(exist_ok=True);(w/'tmp').mkdir(exist_ok=True)
            env=dict(os.environ,ALDORROOT=str(rt),ALDORARGS='',PATH=str(rt/'bin')+':/opt/local/bin:'+os.environ['PATH'],TMPDIR=str(w/'tmp'),ALDORTMP=str(w/'tmp'),PYTHONDONTWRITEBYTECODE='1')
            version=run(w,'version',[rt/'bin/aldor','-v'],env).stdout
            expectedVersion=expectedVersions[name]
            if not re.search(r'Aldor version '+re.escape(expectedVersion)+r'\b',version):raise RuntimeError('Unexpected compiler version for '+name+': '+version)
            template=(HERE/'competitive-public.as.in').read_text()
            substitutions={'INCLUDE':'#include "aldorstd"'if name.startswith('standard')else'#include "axllib"\nimport {formatBInt:(BInt$Machine)->String;} from Foreign;',
                'PARSE':'scan(s)$Integer'if name.startswith('standard')else'integer(s pretend Literal)$Integer',
                'FORMAT':'format(x,10)$Integer'if name.startswith('standard')else'formatBInt(x pretend BInt$Machine)',
                'FORMATBASE':'format(x,b)$Integer'if name.startswith('standard')else'formatBInt(x pretend BInt$Machine)',
                'SMALL':'coerce(n pretend SInt)$Integer'if name.startswith('standard')else'coerce(n)$Integer',
                'MATH':'''else if op=14 then a:=powMod(x,y,z);
 else if op=15 then (a,b,c):=extendedGcd(x,y);
 else if op=16 then a:=invMod(x,y);
 else if op=17 then a:=sqrt x;
 else if op=18 then {(exact?:Boolean,q:Integer):=nthRoot(x,k pretend SNat);a:=q;}'''if name.startswith('standard')else''}
            if name=='aldorlib':
                substitutions.update(INCLUDE='#unassert GMP\n#include "aldor"\nmacro SingleInteger==MachineInteger;',FORMAT='error "No AldorLib text benchmark adapter"',FORMATBASE='error "No AldorLib text benchmark adapter"',MATH='''else if op=17 then {(exact?:Boolean,q:Integer):=nthRoot(x,2@Integer);a:=q;}
 else if op=18 then {(exact?:Boolean,q:Integer):=nthRoot(x,cSmall(k));a:=q;}''')
            for key,s in substitutions.items():template=template.replace('@'+key+'@',s)
            if name=='aldorlib':template=template.replace('a:=x^y;','a:=x^machine(y);')
            (w/'public.as').write_text(template)
            if name.startswith('standard'):shutil.copyfile(HERE/'competitive-kernels.as',w/'kernels.as')
            profile=dict(line.split('=',1) for line in (rt/'.aldor-build-profile').read_text().splitlines() if '=' in line) if (rt/'.aldor-build-profile').is_file() else {}
            native=[a.cc,'-std=c99','-fno-builtin','-O'+str(a.native_optimization),*(['-DFOAM_BOX_REP='+profile['boxing']] if 'boxing' in profile else []),'-I'+str(rt/'include'),'-I'+str(gmp/'include'),'-I'+str(HERE),'-I'+str(w)]
            if a.counted_archive and name.startswith('standard'):native+=['-DAS11_COUNTED','-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
            objects=[];declarations=['#include "foam_c.h"'];inits=[]
            for source in ['public']+(['kernels']if name.startswith('standard')else[]):
                run(w,source,[rt/'bin/aldor',*(['-laldorstd','-laxllib']if name.startswith('standard')else['-laldor']if name=='aldorlib'else['-laxllib']),'-Q3','-Fao','-Fc','-Ffm',source+'.as'],env)
                c=(w/(source+'.c')).read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];glob=re.search(r'extern FiClos (G_\w+);',c)[1]
                declarations.append(f'extern int {init}(void);extern FiClos {glob};');inits.append(f'{init}();fiCall0(void,{glob});')
                declarations+=['extern '+ret+' '+fn+'('+args+');'for ret,fn,args in re.findall(r'^(Fi\w+|void)\n([ck]\w+)\((.*?)\)\n\{',c,re.M|re.S)]
                run(w,source+'-native',[*native,'-c',source+'.c','-o',source+'.o'],env);objects.append(source+'.o')
            (w/'entry.h').write_text('\n'.join(declarations)+'\n');(w/'init.h').write_text('static void taskInit(void){fiInitialiseFpu();'+''.join(inits)+'}\n')
            link=['-laldorstd']if name.startswith('standard')else[]
            if a.counted_archive and name.startswith('standard'):
                counter=HERE.parent/'test/reference/storage-count.c'
                # Compile counter without redirecting its calls to itself.
                run(w,'count-native',[a.cc,'-std=c99','-O3','-I'+str(rt/'include'),'-c',counter,'-o','count.o'],env)
                link=[a.counted_archive.resolve(),'count.o']
            run(w,'link',[*native,*(['-DAS11_OLD']if not name.startswith('standard')else[]),HERE/'competitive.c',*objects,'-L'+str(rt/'lib'),*link,*(['-laldor','-lfoamlib']if name=='aldorlib'else['-laxllib']),'-lfoam','-lm','-L'+str(gmp/'lib'),'-lgmp','-Wl,-map,bench.map','-o','bench'],env)
            run(w,'assembly',['/usr/bin/otool','-tvV','bench'],env)
            symbols=run(w,'runtime-symbols',['nm','-g',rt/'lib/libfoam.a'],env)
            metadata[name]=dict(root=str(rt),version=version,hashes={str(f.relative_to(rt)):digest(f)for f in [rt/'bin/aldor',rt/'lib/libfoam.a',rt/'lib/libfoamlib.a',rt/'lib/libaxllib.a',rt/'lib/libaxllib.al',rt/'lib/libaldor.a',rt/'lib/libaldor.al',rt/'lib/libaldorstd.a',rt/'lib/libaldorstd.al',rt/'include/foam_c.h',rt/'.aldor-build-profile']if f.is_file()},clientHashes={s.name:digest(s)for s in w.glob('*.as')},portableIintSymbols=all('_'+s in symbols.stdout for s in ['iintTimes','iintPlus','iintDivide']),gmpProviderSymbols='___gmpz_'in symbols.stdout)
        standardSources=[c['clientHashes']for name,c in metadata.items()if name.startswith('standard')]
        if any(s!=standardSources[0]for s in standardSources):raise RuntimeError('AldorStd compiler comparison requires identical mathematical client source')
        harnessHashes={s.name:digest(s)for s in [HERE/'competitive.py',HERE/'competitive.c',HERE/'competitive-public.as.in',HERE/'competitive-kernels.as',HERE/'historical-abi.h']}
        header=(gmp/'include/gmp.h').read_text();gmpConfig={k:re.search(r'^#define '+k+r'\s+(.+)',header,re.M)[1]for k in ['GMP_LIMB_BITS','GMP_NAIL_BITS','__GMP_CC','__GMP_CFLAGS']}
        (out/'environment.json').write_text(json.dumps(dict(installations=metadata,cc=a.cc,gmp=str(gmp),gmpConfiguration=gmpConfig,gmpHashes={str(s.relative_to(gmp)):digest(s)for s in [gmp/'include/gmp.h',gmp/'lib/libgmp.dylib']},harnessHashes=harnessHashes,countedArchive=str(a.counted_archive.resolve())if a.counted_archive else None,flags='Aldor -Q3; native C99 -fno-builtin -O'+str(a.native_optimization)+'; installed boxing profile; separate client objects; no LTO'),indent=2)+'\n')
        print('PASS built separate installed-runtime benchmark clients');return
    if a.phase=='summarize':summarize(out);return
    built=json.loads((out/'environment.json').read_text())
    for name,cohort in built['installations'].items():
        for rel,sha in cohort['hashes'].items():
            if digest(roots[name]/rel)!=sha:raise RuntimeError('Installation changed; establish a new baseline before timing: '+name+'/'+rel)
    for name,sha in built['harnessHashes'].items():
        if digest(HERE/name)!=sha:raise RuntimeError('Benchmark source changed; rebuild first: '+name)
    if a.phase=='measure'and os.getloadavg()[0]>a.max_load:
        raise SystemExit('Timing deferred: one-minute load '+str(os.getloadavg()[0])+' exceeds quiet-machine limit '+str(a.max_load))
    runs=out/('extended'if a.extended else'quick');runs.mkdir(exist_ok=True)
    binaryHashes={name:digest(out/name/'bench')for name in roots}
    for c in cases(a.extended):
        if a.filter and not re.search(a.filter,c['name']):continue
        w=runs/c['name'];w.mkdir(exist_ok=True);x,y,z,k=(c[t]for t in ['x','y','z','k']);op=c['op'];family=c['family'];it=1 if a.phase=='check'else c['iterations']
        if family=='loop':
            e=x
            for _ in range(k if op in [20,21]else it):e=e+y if op in [0,30]else e-y if op in [1,31]else e*y if op in [2,32]else abs(e)//abs(y)*(-1 if(e<0)!=(y<0)else 1)if op==3 else e-(abs(e)//abs(y)*(-1 if(e<0)!=(y<0)else 1))*y if op==4 else -e if op==8 else e*e+e+1
            if op>=30:e=4*e+(6*(y**it)if op==32 else 6)
            expected=(e,0,0)
        elif family in ['text','serialized','bits','radix','compare']:expected=(x,0,0)
        elif family=='prepared'and op==31:expected=((x*3)% (1<<(64*((x.bit_length()+63)//64))),0,0)
        elif family=='prepared'and op==30:expected=(0,0,0)
        else:expected=oracle(op,x,y,z,k)
        data=w/'input.txt';data.write_text('\n'.join(format(v,'x')for v in [x,y,z,*expected])+'\n')
        providers=c['providers']or(['standard','historical','gmp-mpn']if family=='prepared'else['standard','historical','gmp-fresh','gmp-reuse'])
        # Historical source interface lacks these mathematical exports. Do not
        # manufacture a different algorithm and call it an equivalent export.
        if family=='public'and op in [14,15,16,17,18]:providers=[s for s in providers if s!='historical']
        if family=='public'and op in [17,18]and 'aldorlib'in roots:providers.append('aldorlib')
        if 'standard'in providers:providers += [label for label in roots if label.startswith('standard-')]
        if a.providers:providers=[s for s in providers if s in a.providers.split(',')]
        if not providers:continue
        # Python integer oracles are outside clocks. Rotate provider order per
        # case; per-provider samples include one separate untimed warm-up.
        providers=providers[len(c['name'])%len(providers):]+providers[:len(c['name'])%len(providers)]
        schedule=[(r,provider)for r in range(a.samples if a.phase=='measure'else 1)for provider in providers[r%len(providers):]+providers[:r%len(providers)]]
        for repetition,provider in schedule:
            load=os.getloadavg()
            if a.phase=='measure'and load[0]>a.max_load:
                summarize(out);raise SystemExit('Timing paused as machine load rose: '+str(load))
            cohort=provider if provider in roots else 'standard';exe=out/cohort/'bench';mode='own'if provider in roots else provider
            env=dict(os.environ,ALDORROOT=str(roots[cohort]))
            args=[str(exe),family,mode,str(op),str(k),'1',str(it),str(a.budget),str(data)]
            stem=provider+('-check'if a.phase=='check'else'-r'+str(repetition));recordPath=w/(stem+'.json')
            if a.resume and recordPath.exists():
                previous=json.loads(recordPath.read_text())
                if previous.get('executableSha256')==binaryHashes[cohort]and previous.get('inputSha256')==digest(data)and previous.get('argv')==args and previous.get('exit')in [0,124]and previous.get('timingQualified'):
                    print('RETAIN',c['name'],provider,repetition,flush=True);continue
            if recordPath.exists()and a.phase=='measure':
                archive=w/'superseded';archive.mkdir(exist_ok=True);suffix=str(time.time_ns())
                for ext in ['json','out','err']:
                    old=w/(stem+'.'+ext)
                    if old.exists():shutil.move(old,archive/(stem+'-'+suffix+'.'+ext))
            start=time.time()
            try:r=subprocess.run(args,env=env,text=True,capture_output=True,timeout=max(60,a.budget*(a.samples+3)))
            except subprocess.TimeoutExpired as exc:
                # A preparation/oracle timeout is not an arithmetic lower bound.
                stdout=exc.stdout or '';stderr=exc.stderr or ''
                if isinstance(stdout,bytes):stdout=stdout.decode(errors='replace')
                if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
                r=subprocess.CompletedProcess(args,125,stdout,stderr+'\nTIMEOUT whole process (setup/validation included)\n')
            (w/(stem+'.out')).write_text(r.stdout);(w/(stem+'.err')).write_text(r.stderr)
            after=os.getloadavg()
            record={t:c[t]for t in c if t not in ['x','y','z']};record.update(provider=provider,repetition=repetition,loadBefore=load,loadAfter=after,timingQualified=a.phase=='measure'and max(load[0],after[0])<=a.max_load,executableSha256=binaryHashes[cohort],argv=args,inputSha256=digest(data),bits=x.bit_length(),yBits=y.bit_length(),native64Digits=(x.bit_length()+63)//64,old16Digits=(x.bit_length()+15)//16,quotientDigitBound=max(0,(x.bit_length()+63)//64-(y.bit_length()+63)//64+1)if op in [3,4,5,10]else None,actualQuotientBits=reference_division(x,y)[0].bit_length()if op in [3,4,5,10]else None,exit=r.returncode,startUnix=start,elapsedWall=time.time()-start)
            (w/(stem+'.json')).write_text(json.dumps(record,indent=2)+'\n')
            if r.returncode not in [0,124,125]:raise RuntimeError(c['name']+' '+provider+': '+r.stdout+r.stderr)
            print(('TIMEOUT'if r.returncode in [124,125]else'PASS'),c['name'],provider,flush=True)
    summarize(out)

def summarize(out):
    groups={}
    for p in sorted(out.glob('*/*/*.json')):
        if p.stem.endswith('-check')or p.name in ['commands.json']:continue
        d=json.loads(p.read_text());samples=[]
        for l in p.with_suffix('.out').read_text().splitlines():
            if l.startswith('SAMPLE '):
                _,s,it,ns,alloc,gc,gcount,gbytes,rss,nw,objects=l.split();samples.append(dict(ns=int(ns)/int(it),batch=int(it),allocatedBytes=int(alloc)/int(it),collections=int(gc),gmpAllocations=int(gcount)/int(it),gmpBytes=int(gbytes)/int(it),peakRSS=int(rss),workspaceDigits=int(nw),objectAllocations=int(objects)/int(it)if int(objects)>=0 else None))
        key=(p.parent.parent.name,d['name'],d['provider'])
        if key not in groups:groups[key]=dict(d,samples=[],runs=[])
        if d.get('timingQualified'):groups[key]['samples'].extend(samples)
        groups[key]['runs'].append(dict(artifact=str(p.relative_to(out)),exit=d['exit'],timingQualified=d.get('timingQualified',False),loadBefore=d['loadBefore'],loadAfter=d['loadAfter']))
    rows=list(groups.values())
    for d in rows:
        if d['samples']:
            times=sorted(s['ns']for s in d['samples']);d.update(median_ns=statistics.median(times),min_ns=min(times),max_ns=max(times),p90_ns=times[math.ceil(.9*len(times))-1])
    (out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('Recorded',len(rows),'provider/case rows')
if __name__=='__main__':main()
