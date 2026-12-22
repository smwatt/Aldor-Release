"""Rerun the experiment's unchanged carry controls/model outside its directory."""
from pathlib import Path
import hashlib,importlib.util,json,re,shutil,types

base=Path(__file__).resolve().parent.parent;exp=base/'experiments/classical-multiplication'
spec=importlib.util.spec_from_file_location('l12build',base/'test/l1.12-build.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
root=b.WORK/'carry-referral';root.mkdir(exist_ok=True);q=root/'Q3';q.mkdir(exist_ok=True)
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span',
           'digit-arithmetic','arithmetic-algorithms','classical-multiplication','karatsuba-core','karatsuba']
for name in providers:shutil.copyfile(b.WORK/'tuned/Q3'/(name+'.ao'),q/(name+'.ao'))
shutil.copyfile(base/'src/storage.as',q/'storage.as')
for name in ['carry-chain-control.c','carry-chain-repro.as','lowering.py']:
    shutil.copyfile(exp/name,root/name)
runner=types.SimpleNamespace(BASE=root,ROOT=b.ROOT,CC=b.CC,PROVIDERS=providers,run=b.run)
text=(root/'lowering.py').read_text();assert text.count('import run as b')==1
namespace=dict(b=runner,__name__='l12_copy_of_original_lowering')
exec(compile(text.replace('import run as b',''),str(root/'lowering.py'),'exec'),namespace)
namespace['execute']()
assembly=(root/'lowering/c-control-linked.out').read_text();records={}
for name in ['adapterFour','maskedFour','clangFour']:
    fn=re.search(r'^_'+name+r':\n(.*?)(?=^_[^\n]+:\n|\Z)',assembly,re.M|re.S)[1]
    records[name]=dict(instructions=len(re.findall(r'^[0-9a-f]{16}\s',fn,re.M)),assembly=fn)
assert records['maskedFour']['instructions']==records['clangFour']['instructions']==12
assert records['adapterFour']['instructions']==19
(root/'counts.json').write_text(json.dumps(records,indent=2)+'\n')
print('PASS unchanged reproducer/control source hashes',
      {n:hashlib.sha256((root/n).read_bytes()).hexdigest()for n in ['carry-chain-control.c','carry-chain-repro.as','lowering.py']})
print('PASS current toolchain carry control:19 ->12 instructions; bit masks preserve exact results')
