"""Mathematical radix oracle, exact workspace/guards and diagnostic assertions."""
from pathlib import Path
import json,os,random,re,shutil,subprocess,sys
base=Path(__file__).resolve().parent.parent
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1')
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','radix-parameters','radix-conversion']
recursive='--recursive' in sys.argv or '--configured' in sys.argv
configured='--configured' in sys.argv
leaf=int(next((a.split('=')[1] for a in sys.argv if a.startswith('--leaf=')),'4'))
if recursive:providers+=['arithmetic-algorithms','classical-multiplication','karatsuba-core','karatsuba','division-core','classical-division']
if configured:providers+=['modular','ntt-field','ntt','hybrid-multiplication','recip-core','reciprocal-division','hybrid-division']
if recursive:providers+=['recursive-radix']
commands=[];results=[];rng=random.Random(180064);B=1<<64;mask=B-1;G=0xfedcba9876543210

def grouping(b,w):
    assert 2<=b<(1<<w)
    d=1;k=0
    while d*b<=1<<w:d*=b;k+=1
    return k,d

# Hypothetical-width mathematics, independent of executing an Aldor target.
model_checks=0
for w in [16,32,64,128]:
    bases=list(range(2,80))+[1<<(w-1),(1<<w)-1]+[1<<s for s in range(1,w)]
    for b in bases:
        k,d=grouping(b,w);assert d<=1<<w<d*b and k>0
        if b&(b-1)==0:assert k==w//(b.bit_length()-1)
        ell=d.bit_length()-1
        for h in [1,w-1,w,w+1,2*w-1,2*w,5*w+3]:
            cap=(h+ell-1)//ell;assert (1<<h)<=d**cap
            x=(1<<h)-1;q=x;j=0
            while q:
                q,rem=divmod(q,d);j+=1
                assert (q.bit_length()+w-1)//w+j<=cap
            model_checks+=1
for b,k32,k64 in [(2,32,64),(3,20,40),(8,10,21),(10,9,19),(16,8,16),(36,6,12),(1<<16,2,4)]:
    assert grouping(b,32)[0]==k32 and grouping(b,64)[0]==k64;model_checks+=1
assert grouping(1<<32,64)[0]==2
for w in [16,32,64,128]:
    beta=1<<w
    for encoded in [0,*range(2,80),*[1<<s for s in range(1,w)],beta-1]:
        d=encoded or beta;ell=d.bit_length()-1;upper=(d-1).bit_length();binary=d&(d-1)==0
        for t in [0,1,2,3,w-1,w,w+1,2*w+3]:
            x=d**t-1;p=(t*upper+w-1)//w
            capacity=p if binary or p==t else p+1
            assert (x.bit_length()+w-1)//w<=capacity<=t
            if x:
                g=(x.bit_length()+ell-1)//ell;q=x;j=0
                assert t<=g and x<d**g
                while q:
                    q,r=divmod(q,d);j+=1
                    assert (q.bit_length()+w-1)//w+j<=g
            model_checks+=1
print('PASS grouping/capacity models (hypothetical widths, not target execution):',model_checks,flush=True)

# Keep physical division extents balanced despite loose floor-log bounds.
# This condition is independent of the supplied multiplication/division policy.
split_checks=0
for w in [16,32,64,128]:
    for d in [3,5,7,9,15,17,36,(1<<w)-1]:
        ell=d.bit_length()-1;upper=(d-1).bit_length()
        for nx in [2,3,4,7,8,31,32,63,64,65,127,128,129,257,8193,32769]:
            t=(nx*w+ell-1)//ell;h=1
            while h<=(t//2)//2:h*=2
            limit=nx-(nx+2)//3
            while h>1 and (h*upper+w-1)//w>limit:h//=2
            assert 0<h<t and (h*upper+w-1)//w<=limit
            split_checks+=1
print('PASS physical output-split models:',split_checks,flush=True)
leaf_checks=0
for width in [16,32,64,128]:
    maximum=(1<<width)-1
    for upper in range(1,width+1):
        for initial in [2,32,maximum//2,maximum]:
            model_leaf=initial;density=upper;factor=1
            while density<=width//4:
                model_leaf=min(maximum,model_leaf*2);density*=4;factor*=2
            assert model_leaf==min(maximum,initial*factor) and density>width//4
            leaf_checks+=1
print('PASS density-leaf width/saturation models:',leaf_checks,flush=True)
if '--models-only' in sys.argv:raise SystemExit(0)

cases=[]
def append(into,digitRadix,data,pad=0):
    d=digitRadix or B
    x=sum(a*pow(d,i) for i,a in enumerate(data)) if into else sum(a<<(64*i) for i,a in enumerate(data))
    if into:target=[(x>>(64*i))&mask for i in range((x.bit_length()+63)//64)]
    else:
        target=[];q=x
        while q:q,a=divmod(q,d);target.append(a)
    a=[rng.getrandbits(64) for _ in range(len(data)+7)];a[2:2+len(data)]=data
    cases.append((into,len(data),0 if into else x.bit_length(),pad,digitRadix,a,target))
radices=[0,*range(2,37),255,256,257,65535,65536,65537,(1<<32)-1,1<<32,(1<<32)+1,1<<63,(1<<63)+1,B-2,B-1]
radices=sorted(set(radices)|{grouping(b,64)[1]%B for b in range(2,37)})
for radix in radices:
    d=radix or B
    vals=[0,1,d-1,d,d+1,d*d-1,d*d,d*d+1,(1<<64)-1,1<<64,(1<<129)-1,rng.getrandbits(731)]
    for j,x in enumerate(vals):
        words=[(x>>(64*i))&mask for i in range((x.bit_length()+63)//64)]+[0]*(j%3)
        append(0,radix,words,j%3)
        groups=[];q=x
        while q:q,a=divmod(q,d);groups.append(a)
        groups.extend([0]*(j%2));append(1,radix,groups,j%3)
for width in range(1,65):append(1,1<<width if width<64 else 0,[rng.randrange(1<<width) for _ in range(67)],1)
for exponent in range(1,64):append(0,1<<exponent,[mask,0xaaaaaaaaaaaaaaaa,1<<(exponent%64)],1)
for j in range(120):
    d=rng.randrange(2,B)
    if j%2:append(1,d,[rng.randrange(d) for _ in range(rng.randrange(0,41))],j%2)
    else:append(0,d,[rng.getrandbits(64) for _ in range(rng.randrange(0,41))],j%3)
if recursive:
    for b in [3,10,36,B-1]:
        k,grouped=grouping(b,64)
        for d in sorted({b,grouped}):
            for t in [33,65,129,257]:
                append(1,d,[rng.randrange(d) for _ in range(t)]+[0],2)
                x=rng.getrandbits(64*t);append(0,d,[(x>>(64*i))&mask for i in range(t)]+[0,0],2)
            for exponent in [32,64,128]:
                for change in [-1,0,1]:
                    x=d**exponent+change
                    append(0,d,[(x>>(64*i))&mask for i in range((x.bit_length()+63)//64)],1)

def run(w,label,args,required=True,**kw):
    args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=180,**kw)
    commands.append(dict(cwd=str(w),argv=args,exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
    if required and (p.returncode or p.stderr):raise RuntimeError(label+': '+(p.stdout+p.stderr)[-3000:])
    return p

for q in ([3,0] if '--all' in sys.argv else [3]):
    w=base/'build'/(f'radix-recursive-{leaf}{"-configured" if configured else ""}-Q{q}' if recursive else f'radix-Q{q}');w.mkdir(exist_ok=True)
    for s in providers+['storage','span-rep']+(['modular-body','ntt-kernel'] if configured else []):shutil.copyfile(base/'src'/(s+'.as'),w/(s+'.as'))
    for s in providers:run(w,s,[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm',s+'.as'])
    code=(base/'test/radix-code.as').read_text()
    if recursive:
        code='#library Recursive \"recursive-radix.ao\"\n#library CM \"classical-multiplication.ao\"\n#library CD \"classical-division.ao\"\nimport from Recursive,CM,CD;\n'+code
        code=code.replace('RadixTest(ClassicalRadixConversion)',f'RadixTest(RecursiveRadixConversion(ClassicalMultiplication,ClassicalDivision(ClassicalMultiplication),{leaf}@SingleInteger pretend Nat,{leaf}@SingleInteger pretend Nat))')
        if configured:
            code='#library HybridM \"hybrid-multiplication.ao\"\n#library HybridD \"hybrid-division.ao\"\nimport from HybridM,HybridD;\n'+code
            m='HybridMultiplication(8@SingleInteger pretend Nat,16@SingleInteger pretend Nat,32@SingleInteger pretend Nat)'
            code=code.replace('ClassicalDivision(ClassicalMultiplication)',f'HybridDivision({m},4@SingleInteger pretend Nat,4@SingleInteger pretend Nat)').replace('RecursiveRadixConversion(ClassicalMultiplication,',f'RecursiveRadixConversion({m},')
    (w/'radix-code.as').write_text(code)
    run(w,'code',[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm','radix-code.as'])
    code=(w/'radix-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1];glob=re.search(r'extern FiClos (G_\w+);',code)[1]
    driver=(base/'test/radix-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)');(w/'driver.c').write_text(driver)
    cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
    for s in providers:run(w,s+'-c',[*cc,*inst,'-c',s+'.c','-o',s+'.o'])
    shutil.copyfile(base/'test/storage-count.c',w/'storage-count.c');run(w,'count',[*cc,'-c','storage-count.c','-o','count.o'])
    run(w,'link',[*cc,*inst,'driver.c',*[s+'.o' for s in providers],'count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','check'])
    chosen=cases if q==3 else cases[::7]
    data=str(len(chosen))+'\n'+''.join(' '.join(map(str,[*c[:5],*c[5]]))+'\n' for c in chosen);(w/'cases.txt').write_text(data)
    out=run(w,'oracle',[w/'check'],input=data);lines=out.stdout.splitlines();assert len(lines)==len(chosen),(len(lines),len(chosen),out.stdout[-1000:])
    checks=0;maxbytes=0
    for i,(line,c) in enumerate(zip(lines,chosen)):
        nr,nw,used,ac,ab,rb,*got=map(int,line.split());into,nx,h,pad,b,a,target=c
        assert used==len(target),('used',i,c[:5],used,len(target))
        expected=a+[G]*4+target+[0]*(nr-used)+[G]*5+[G]*11
        assert got==expected,('values',i,c[:5],got,expected)
        assert nw>=0 if recursive else nw==0
        if q==3:assert ac==ab==rb==0,('allocation',i,ac,ab,rb)
        maxbytes=max(maxbytes,ab);checks+=len(got)+4
    # Direct radix zero is beta, radix one is invalid; no power parameter exists.
    errors=[([kind,1,0],'Invalid radix base') for kind in [1,2,3]]
    errors.extend([([0,b,0],'Invalid radix base') for b in [0,1]]) # TEXT grouping only
    errors.extend([([4,d,0,d],'Invalid radix digit') for d in [2,3,10**19,(1<<63)+1,mask]])
    errors.extend([([5,mask,1],'Radix conversion size overflow'),([6,mask,2],'Radix conversion size overflow'),([7,0,0],'Radix conversion size overflow'),([8,mask,0],'Radix conversion size overflow')])
    for i,(args,msg) in enumerate(errors):
        p0=run(w,'error-'+str(i),[w/'check',*args],required=False)
        assert p0.returncode==0 and p0.stdout.splitlines()==[msg] and not p0.stderr,(args,p0.stdout,p0.stderr)
    for b,power in [(2,64),(16,16),(1<<16,4),(1<<32,2),(1<<63,1)]:
        out=run(w,'grouping-'+str(b),[w/'check',0,b,0]);k,d,f=map(int,out.stdout.split());expected=grouping(b,64)
        assert (k,d,f)==(expected[0],expected[1]%B,int(expected[1]==B));checks+=1
    for d in [0,2,3,10,10**19,1<<32,1<<63,mask]:
        out=run(w,'info-'+str(d),[w/'check',1,d,0]);f,bits,ell,upper=map(int,out.stdout.split());value=d or B
        assert (f,ell,upper)==(int(d==0),value.bit_length()-1,(value-1).bit_length())
        assert bits==(ell if value&(value-1)==0 else 0);checks+=1
    results.append(dict(q=q,contracts=len(chosen),checks=checks,negativeTests=len(errors),maxAllocatedBytes=maxbytes));print('PASS radix',results[-1],flush=True)
    run(w,'assembly',['/usr/bin/otool','-tvV','check'])
(base/('build/radix-recursive-'+str(leaf)+('-configured' if configured else '')+'-results.json' if recursive else 'build/radix-results.json')).write_text(json.dumps(dict(models=model_checks,splitModels=split_checks,results=results,commands=commands),indent=2)+'\n')
