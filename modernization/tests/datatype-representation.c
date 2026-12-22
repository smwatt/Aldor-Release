/* Representation facts belong to the selected target compiler, not the host
 * running the Python gate. No by-value aggregate DataType support is implied. */
#include "foam_c.h"
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

static unsigned checks;
struct AlignedCell { char prefix; FiEnvCell value; };
#define CHECK(x) do { ++checks; if (!(x)) { \
    fprintf(stderr,"representation: %s at %d\n",#x,__LINE__); return 1; } } while (0)
#define FACT(name,type) do { \
    struct Aligned { char prefix; type value; }; \
    size_t bytes=sizeof(type), alignment=offsetof(struct Aligned,value); \
    size_t words=(bytes+sizeof(FiWord)-1)/sizeof(FiWord); \
    CHECK(bytes>0 && alignment>0 && sizeof(FiEnvCell)>=bytes); \
    CHECK(offsetof(struct AlignedCell,value)>=alignment); \
    CHECK(words>=1 && words*sizeof(FiWord)>=bytes); \
    printf("%s size=%lu align=%lu words=%lu\n",name,(unsigned long)bytes, \
           (unsigned long)alignment,(unsigned long)words); \
} while (0)
#define IDENTITY(name,type) static type name(type value) {return value;}
IDENTITY(word,FiWord)
IDENTITY(single,FiSFlo)
IDENTITY(doubled,FiDFlo)
IDENTITY(wide,FiBits128)
IDENTITY(box,FiBox)
IDENTITY(pointer,FiPtr)
IDENTITY(record,FiRec)
IDENTITY(array,FiArr)
IDENTITY(heterogeneous,FiRRec)
IDENTITY(trailing,FiTR)
IDENTITY(closure,FiClos)
IDENTITY(environment,FiEnv)
IDENTITY(program,FiProg)
IDENTITY(integer,FiBInt)

int main(void)
{
    FiWord payload[16]={42};
    struct _FiEnv env={payload,NULL,0};
    struct _FiProg prog={NULL,NULL,0,0};
    struct _FiClos clos={&env,&prog};
    FiBits128 bits={UINT64_C(0x123456789abcdef0),UINT64_C(0xfedcba9876543210)}, got;
    FiBox boxed, immediate; uintptr_t referent;
    FiDFlo (*volatile df)(FiDFlo)=doubled;
    FiPtr (*volatile pf)(FiPtr)=pointer;
    FiBox (*volatile bf)(FiBox)=box;
    FACT("Word",FiWord); FACT("Bool",FiBool); FACT("Char",FiChar);
    FACT("Byte",FiByte); FACT("HInt",FiHInt); FACT("SInt",FiSInt); FACT("Arb",FiArb);
    FACT("SFlo",FiSFlo); FACT("DFlo",FiDFlo);
    FACT("Bits1",FiBits1); FACT("Bits2",FiBits2); FACT("Bits4",FiBits4);
    FACT("Bits8",FiBits8); FACT("Bits16",FiBits16); FACT("Bits32",FiBits32);
    FACT("Bits64",FiBits64); FACT("Bits128",FiBits128); FACT("Box",FiBox);
    FACT("Ptr",FiPtr); FACT("Nil",FiNil); FACT("Rec",FiRec); FACT("Arr",FiArr);
    FACT("Het",FiRRec); FACT("Gar",FiTR); FACT("Clos",FiClos); FACT("Env",FiEnv);
    FACT("Prog",FiProg); FACT("BInt",FiBInt);
    CHECK(sizeof(FiRec)==sizeof(void *) && sizeof(payload)>sizeof(FiRec));
    CHECK(sizeof(FiClos)==sizeof(void *) && sizeof(clos)>sizeof(FiClos));
    CHECK(sizeof(FiEnv)==sizeof(void *) && sizeof(env)>sizeof(FiEnv));
    CHECK(sizeof(FiBox)==sizeof(FiWord) && sizeof(FiBox)==sizeof(FiBits64));
    CHECK(word(42)==42 && single(1.25f)==1.25f && df(1.25)==1.25);
    got=wide(bits); CHECK(got.lo==bits.lo && got.hi==bits.hi);
    CHECK(pf(payload)==payload && record(payload)==payload && array(payload)==payload);
    CHECK(heterogeneous(payload)==payload && trailing(payload)==payload);
    CHECK(closure(&clos)==&clos && environment(&env)==&env && program(&prog)==&prog);
    CHECK(integer(payload)==payload); /* Reference transport only, no BInt reinterpretation. */
    CHECK(foamBoxOfMNode((uintptr_t)payload,5,&boxed)==FOAM_BOX_OK);
    CHECK(bf(boxed)==boxed && foamBoxGcReferent(boxed,&referent));
    CHECK(referent==(uintptr_t)payload);
    CHECK(foamBoxOfIData(42,&immediate)==FOAM_BOX_OK);
    CHECK(bf(immediate)==immediate && !foamBoxGcReferent(immediate,&referent));
    CHECK(foamBoxOfPointer((uintptr_t)payload,FOAM_BOX_RPTR,5,&boxed)==FOAM_BOX_OK);
    CHECK(!foamBoxGcReferent(boxed,&referent));
    printf("REPRESENTATION PASS %u\n",checks);
    return 0;
}
