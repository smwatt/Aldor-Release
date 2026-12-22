"""Focused fixtures from the unchanged supplied C++ reference; no stress sweep."""
from pathlib import Path
import json, subprocess
base=Path(__file__).resolve().parent.parent
w=base/'build/ntt-reference';w.mkdir(exist_ok=True)
reference=base/'bench/ntt_constexpr_zmod.cpp'
source='''// The supplied bigint_t queries FftPrime with its residue type rather than
// the underlying UInt. Bridge that unused vector-base constant without editing
// the reference's modular arithmetic, transform code, fixtures or source file.
template<class U,U P> class zmod_t;
template<class U> struct FftPrime;
template<class U,U P> struct FftPrime<zmod_t<U,P>> : FftPrime<U> {};
#define main supplied_reference_main
#include REFERENCE
#undef main
static_assert(FftPrime<uint16_t>::p == 40961);
static_assert(FftPrime<uint32_t>::p == 3221225473U);
static_assert(FftPrime<uint64_t>::p == 15564440312192434177ULL);
int main(){checkUtils();checkFFT<uint16_t>();checkFFT<uint32_t>();checkFFT<uint64_t>();}
'''.replace('REFERENCE',json.dumps(str(reference)))
(w/'reference.cpp').write_text(source)
commands=[]
for label,args in [('compile',['/usr/bin/clang++','-std=c++20','-O3','reference.cpp','-o','reference']),('fixtures',[w/'reference'])]:
    args=list(map(str,args));p=subprocess.run(args,cwd=w,text=True,capture_output=True,timeout=120)
    (w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr);commands.append(dict(argv=args,exit=p.returncode))
    assert p.returncode==0,(label,p.stdout,p.stderr)
    if label=='fixtures':assert p.stdout.count('OK!')==6 and 'Not OK' not in p.stdout and 'Error:' not in p.stdout
(w/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
print('PASS supplied C++ reference: three compile-time primes and six transform/convolution fixtures')
