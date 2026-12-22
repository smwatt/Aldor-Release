"""Native/hosted historical contracts, kept separate from timing experiments."""
from pathlib import Path
import importlib.util,json,sys
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('bint_build',base/'bench/bint-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
w=base/'build/L1.10-bint';cc=[b.CC,'-std=c99','-O3','-I'+str(w),'-I'+str(b.ROOT/'include'),'-I'+str(base.parent/'distro/aldor/src')]
args=[*cc,base/'test/bint-semantics.c',*[w/(s+'.o')for s in b.PROVIDERS+['bint-new-entry'] ],w/'count.o','-L'+str(b.ROOT/'lib'),'-laxllib','-lfoam','-lm','-o',w/'semantics']
b.run(w,'semantic-link',args);p=b.run(w,'semantics',[w/'semantics']);print(p.stdout,flush=True)
errors=[]
for i in range(9):
 p=b.run(w,'semantic-error-'+str(i),[w/'semantics',i],required=False);errors.append(dict(case=i,exit=p.returncode,stdout=p.stdout,stderr=p.stderr));print('error',i,p.returncode,p.stdout[-150:],flush=True)
(w/'semantics.json').write_text(json.dumps(dict(stdout=(w/'semantics.out').read_text(),errors=errors),indent=2)+'\n')
