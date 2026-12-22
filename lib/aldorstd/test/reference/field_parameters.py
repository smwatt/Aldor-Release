"""Independent exact certificates for the precomputed NTT fields."""

def verified_fields():
    fields=[]
    for bits,p,q,k in [(32,40961,13,5),(32,3221225473,30,3),(64,15564440312192434177,59,27),
                   (32,2013265921,27,15),(64,4179340454199820289,57,29),
                   (32,3892314113,27,29)]:
        assert p-1==k*(1<<q)
        factors=[2];v=k;f=3
        while f*f<=v:
            if v%f==0:
                factors.append(f)
                while v%f==0:v//=f
            f+=2
        if v>1:factors.append(v)
        a=2
        # Lucas primality certificate with completely factored p-1: an element
        # of order p-1 forces phi(p)>=p-1, hence p prime.
        while not(pow(a,p-1,p)==1 and all(pow(a,(p-1)//f,p)!=1 for f in factors)):a+=1
        g=pow(a,k,p)
        assert pow(g,1<<q,p)==1 and pow(g,1<<(q-1),p)==p-1
        fields.append(dict(bits=bits,p=p,q=q,k=k,g=g,witness=a,factors=factors,
                           negativeInverse=(-pow(p,-1,1<<bits))% (1<<bits),
                           rSquared=pow(2,2*bits,p),mu=(1<<128)//p))
    return fields


def unsigned_constant(value):
    """A proven native64 constant, without invoking the Nat literal scanner."""
    if value < 1 << 63:
        return f'({value}@SingleInteger pretend Nat)'
    delta=(1<<64)-1-value
    return '(NatW__Sub(NatW__MaxVal(), '+str(delta)+'@SingleInteger pretend NatW$MachineNew) pretend Nat)'


def field_source(field, method):
    modes=['false,false','true,false','false,true']
    if field.get('prime_count')==2:
        p1,p2=field['p1'],field['p2']
        return '''#include "axllib"
#include "storage.as"
#library Mod "modular.ao"
import from Mod,SingleInteger;
import {NatW__MaxVal:()->NatW$MachineNew;
        NatW__Sub:(NatW$MachineNew,NatW$MachineNew)->NatW$MachineNew;} from Builtin;
#include "modular-body.as"
#include "crt-residues.as"
CRTPrime1:ModularArithmetic==ModBody('''+modes[method]+','+unsigned_constant(p1)+''',(32@SingleInteger pretend Nat));
CRTPrime2:ModularArithmetic==ModBody('''+modes[method]+','+unsigned_constant(p2)+''',(32@SingleInteger pretend Nat));
FFTPrime:ModularArithmetic==PackedCRTBody(CRTPrime1,CRTPrime2,'''+unsigned_constant(p1)+','+unsigned_constant(p2)+''');
'''
    return '''-- Static configuration of the shared generic modular formulas.
#include "axllib"
#include "storage.as"
#library Mod "modular.ao"
import from Mod,SingleInteger;
import {NatW__MaxVal:()->NatW$MachineNew;
        NatW__Sub:(NatW$MachineNew,NatW$MachineNew)->NatW$MachineNew;} from Builtin;
#include "modular-body.as"
FFTPrime:ModularArithmetic==ModBody('''+modes[method]+','+unsigned_constant(field['p'])+','+unsigned_constant(field['bits'])+''');
'''


def ntt_fields():
    fields=verified_fields()
    a,b=fields[1],fields[5]
    p1,p2=a['p'],b['p'];q=min(a['q'],b['q']);P=p1*p2
    r1=pow(a['g'],1<<(a['q']-q),p1);r2=pow(b['g'],1<<(b['q']-q),p2)
    root=r1+p1*((r2-r1)*pow(p1,-1,p2)%p2)
    assert root%p1==r1 and root%p2==r2 and pow(root,1<<q,P)==1 and pow(root,1<<(q-1),P)==P-1
    fields.append(dict(bits=64,p=P,p1=p1,p2=p2,q=q,g=root,prime_count=2,
                       crtInverse=pow(p1,-1,p2),g1=r1,g2=r2))
    return fields
