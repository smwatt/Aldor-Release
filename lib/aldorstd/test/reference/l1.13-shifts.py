"""Private general adapter patch and independent boundary/semantic controls."""
from pathlib import Path
import argparse,difflib,hashlib,json,os,random,shutil,subprocess

base=Path(__file__).resolve().parent.parent;w=base/'build/L1.13-compiler'
p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');a=p.parse_args()
baseline=w/'baseline';source=w/'experimental/native-shifts';original=w/'installations/staging-gcc-nanbox';root=w/'installations/native-shifts'
if a.prepare:
    if not source.exists():shutil.copytree(baseline,source,symlinks=True)
    if not root.exists():shutil.copytree(original,root,symlinks=True)
    n='distro/aldor/src/foamc_adapter.h';old=(baseline/n).read_text();new=old
    mask='(UINT64_MAX >> (64-(W)))'
    replacements=[
      ('return (T)foamc_bits_shl_count(foamc_make((uint64_t)a,0),s,W).lo;',f'return s>=(W)?(T)0:(T)((((uint64_t)a & {mask})<<s) & {mask});'),
      ('return (T)foamc_bits_shr_count(foamc_make((uint64_t)a,0),s,W).lo;',f'return s>=(W)?(T)0:(T)(((uint64_t)a & {mask})>>s);')]
    for before,after in replacements:assert new.count(before)==1;new=new.replace(before,after)
    (source/n).write_text(new);(root/'include/foamc_adapter.h').write_text(new)
    patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+n,tofile='b/'+n))
    (w/'evidence/native-shifts.patch').write_text(patch)
    (w/'evidence/native-shifts.json').write_text(json.dumps(dict(baseline='031ed2a2b886d80e7b3eaf3717091c2157896252',
        source=n,kind='General C99 primitive adapter lowering; compiler binary and runtime objects unchanged',
        originalSHA256=hashlib.sha256(old.encode()).hexdigest(),experimentalSHA256=hashlib.sha256(new.encode()).hexdigest()),indent=2)+'\n')
out=w/'evidence/shifts';out.mkdir(exist_ok=True)
env=dict(os.environ,TMPDIR=str(w/'tmp'),PYTHONDONTWRITEBYTECODE='1')
cc='/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang'
cases=[];rng=random.Random(131364)
for width in [1,2,4,8,16,32,64]:
    counts=sorted({0,1,width-1,width,width+1,31,32,33,63,64,65,127,128,129,2**32,2**64-1})
    values=list(range(256))if width<=8 else[0,1,(1<<width)-1,(1<<(width-1)),2**64-1]+[rng.getrandbits(64)for _ in range(512)]
    for v in values:
        for count in counts:cases.append((width,v,count))
    cases.extend((width,rng.getrandbits(64),rng.getrandbits(64))for _ in range(1000))
data=''.join(f'{w} {v} {s}\n'for w,v,s in cases);(out/'cases.txt').write_text(data)
commands=[];results=[]
for tag,r in [('baseline',original),('native-shifts',root)]:
    for mode in ['c99','cxx20','ubsan']:
        flags=['-x','c++','-std=c++20']if mode=='cxx20'else['-std=c99']
        if mode=='ubsan':flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
        exe=out/(tag+'-'+mode)
        args=[cc,*flags,'-O3','-I'+str(r/'include'),base/'bench/l1.13-shift-control.c',
              '-L'+str(r/'lib'),'-lfoam','-lm','-o',exe]
        run=subprocess.run(list(map(str,args)),env=env,capture_output=True,text=True);commands.append(dict(argv=list(map(str,args)),exit=run.returncode))
        (out/(tag+'-'+mode+'-build.err')).write_text(run.stderr);assert run.returncode==0,run.stderr
        run=subprocess.run([exe],input=data,env=env,capture_output=True,text=True);(out/(tag+'-'+mode+'.out')).write_text(run.stdout)
        (out/(tag+'-'+mode+'.err')).write_text(run.stderr);assert run.returncode==0 and not run.stderr,(tag,mode,run.returncode,run.stderr)
        rows=run.stdout.splitlines();assert len(rows)==len(cases)
        for row,(width,v,count)in zip(rows,cases):
            mask=(1<<width)-1;v&=mask
            expected=(0,0)if count>=width else((v<<count)&mask,v>>count)
            assert tuple(map(int,row.split()))==expected,(width,v,count,row,expected)
        results.append(dict(tag=tag,mode=mode,cases=len(cases),checks=2*len(cases)));print('PASS shifts',results[-1],flush=True)
(out/'results.json').write_text(json.dumps(dict(results=results,commands=commands),indent=2)+'\n')
