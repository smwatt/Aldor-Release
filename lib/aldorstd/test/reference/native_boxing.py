"""Read this client's immediate width from its selected native header."""
from pathlib import Path
import hashlib,json,os,subprocess

def idata_bounds(base):
    root=Path(os.environ.get('ALDOR_ROOT',os.environ.get('ALDORROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent')))
    profile=dict(line.split('=',1)for line in(root/'.aldor-build-profile').read_text().splitlines()if'='in line)
    work=base/'build/native-boxing-profile';work.mkdir(parents=True,exist_ok=True)
    source=work/'profile.c';source.write_text('#include "foam_c.h"\n#include <stdio.h>\nint main(void){printf("%u\\n",(unsigned)fiSFixBits());return 0;}\n')
    argv=[os.environ.get('HOST_CC',profile['cc']),'-std=c99','-O2','-DFOAM_BOX_REP='+profile['boxing'],'-I'+str(root/'include'),str(source),'-o',str(work/'profile')]
    compiled=subprocess.run(argv,text=True,capture_output=True,timeout=30)
    if compiled.returncode:raise RuntimeError('native boxing profile: '+compiled.stderr)
    result=subprocess.run([work/'profile'],text=True,capture_output=True,check=True,timeout=30)
    bits=int(result.stdout.strip());assert 2<=bits<=63 and not result.stderr
    (work/'results.json').write_text(json.dumps(dict(sfixBits=bits,boxing=profile['boxing'],argv=argv,headerSHA256=hashlib.sha256((root/'include/foam_box.h').read_bytes()).hexdigest(),executableSHA256=hashlib.sha256((work/'profile').read_bytes()).hexdigest()),indent=2)+'\n')
    return -(1<<(bits-1)),1<<(bits-1)
