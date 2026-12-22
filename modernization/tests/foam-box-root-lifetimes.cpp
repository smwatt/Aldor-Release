/* Test-only root-map adapter: actual public GC/mark/sweep, but no incidental
 * stack/register/global alias can retain the objects under examination. */
#include "axlgen.h"
#include "opsys.h"
static struct osMemMap **controlledMemMap(int);
#define osMemMap(mask) controlledMemMap(mask)
#include "store.cpp"
#undef osMemMap
#include "foam_c.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <initializer_list>

static bool controlled;
static struct osMemMap regions[2];
static struct osMemMap *regionMap[]={regions,regions+1};
static struct osMemMap **controlledMemMap(int mask)
{
        return controlled ? regionMap : osMemMap(mask);
}
static unsigned passed;
#define CHECK(x) do { if (!(x)) { \
        fprintf(stderr,"FAIL %s at %d\n",#x,__LINE__); exit(1); } ++passed; } while(0)
static uintptr_t globals[64];
static unsigned weakOne,weakDone;
static void weakCollected(void **) {++weakOne;}
static void weakCompleted(void) {++weakDone;}
static void roots(void *base,size_t bytes,unsigned use=OSMEM_IDATA)
{
        static void *registeredBase, *registeredLimit;
        if (registeredBase) stoRemoveRootRegion(registeredBase,registeredLimit);
        registeredBase=registeredLimit=nullptr;
        if (use!=OSMEM_STACK) {
                registeredBase=base;registeredLimit=(char *)base+bytes;
                stoRootRegion(registeredBase,registeredLimit);
        }
        regions[0].use=use;regions[0].lo=base;
        regions[0].hi=(char *)base+bytes;regions[1].use=OSMEM_END;
        controlled=true;
}
static uintptr_t *node(unsigned code=30)
{
        auto p=(uintptr_t *)__stoAlloc(code,64);
        memset(p,0,64);p[7]=0x13579bdf;return p;
}
static uintptr_t boxed(void *p,unsigned tag)
{
        FoamBoxWord value;
        CHECK(foamBoxOfPointer((uintptr_t)p,tag,5,&value)==FOAM_BOX_OK);
        return value;
}
static void contents(uintptr_t *p)
{
        CHECK(stoPointerToPcStart(p)==p);
        CHECK(p[7]==0x13579bdf);
        ++p[6];CHECK(p[6]!=0);
}
static void released(void *p)
{
        static unsigned retirement;
        ++retirement;
        stoGc();
        if (stoPointerToPcStart(p)!=NULL)
                fprintf(stderr,"retirement %u retained %p\n",retirement,p);
        CHECK(stoPointerToPcStart(p)==NULL);
}

/* Actual three-word generic entry: consume the transient spill before GC,
 * then publish a result for immediate capture by its caller. */
static FiWord genericEntry(FiEnv,FiWord extra,FiWord,FiWord)
{
        FiWord stable=extra ? (*fiMustTailExtraBufferRef())[100]
                            : fiThreadState.argBuffer[3];
        if(extra) (*fiMustTailExtraBufferRef())[100]=0;
        else fiThreadState.argBuffer[3]=0;
        roots(&stable,sizeof(stable),OSMEM_STACK);
        stoGc();
        uintptr_t referent;
        CHECK(foamBoxGcReferent(stable,&referent));
        contents((uintptr_t *)(uintptr_t)referent);
        fiThreadState.argBuffer[1]=stable;
        return stable;
}

int main(void)
{
#if defined(ENV_CYGWIN)
        /* Check the real map before substituting the controlled roots. */
        int marker;
        uintptr_t address = (uintptr_t) &marker;
        struct osMemMap **mm = osMemMap(OSMEM_STACK);
        bool found = false;

        if (mm)
                for (; (*mm)->use != OSMEM_END; ++mm)
                        if ((*mm)->use == OSMEM_STACK &&
                            (uintptr_t) (*mm)->lo <= address &&
                            address < (uintptr_t) (*mm)->hi)
                                found = true;
        CHECK(found);
#endif
        stoCtl(StoCtl_GcLevel,StoCtl_GcLevel_Demand);
        stoRegister(30,true);stoRegister(31,false);
        /* Every case proves both survival with the sole intended root and
         * collection once it is removed. Saved raw addresses are deliberately
         * NOT roots in this test, regardless of compiler register allocation. */
        for(unsigned tag : {FOAM_BOX_MLEAF,FOAM_BOX_MNODE}) {
                for(unsigned position : {0u,1u,15u,16u,31u,47u,63u}) {
                        uintptr_t *p=node();globals[position]=boxed(p,tag);
                        roots(globals,sizeof(globals));
                        for(unsigned round=0;round<4;++round) {stoGc();contents(p);}
                        globals[position]=0;released(p);
                }
                uintptr_t *p=node();uintptr_t stackBox=boxed(p,tag);
                roots(&stackBox,sizeof(stackBox),OSMEM_STACK);
                stoGc();contents(p);stackBox=0;released(p);

                p=node();fiThreadState.argBuffer[99]=boxed(p,tag);
                roots(fiThreadState.argBuffer,sizeof(fiThreadState.argBuffer));
                stoGc();contents(p);fiThreadState.argBuffer[99]=0;released(p);

                p=node();fiMustTailPrepareExtraBuffer(101);
                (*fiMustTailExtraBufferRef())[100]=boxed(p,tag);
                roots((*fiMustTailExtraBufferRef())+100,sizeof(FiWord));
                stoGc();contents(p);(*fiMustTailExtraBufferRef())[100]=0;released(p);
        }
        /* A canonical temporary is two words of storage, even when its value
         * is one raw reference or tagged Box. Only the cell is a root. */
        for(unsigned mode : {0u,1u,2u}) {
                uintptr_t *p=node();
                FiWord value=mode ? boxed(p,mode==1?FOAM_BOX_MLEAF:FOAM_BOX_MNODE) : (FiWord)p;
                FiRepCell stable=fiRepCellFromBits64(value);
                roots(&stable,sizeof(stable),OSMEM_STACK);
                stoGc();contents(p);
                CHECK(stable.fiBits128.lo==value && stable.fiBits128.hi==0);
                stable=fiRepCellFromWord(0);released(p);
        }

        /* Closure and environment values are references, not inline copies
         * of their larger objects. Follow the sole closure root to its level. */
        {
                static struct _FiProg prog={NULL,NULL,0,0};
                uintptr_t *p=node();
                FiWord *level=(FiWord *)fi0Alloc(sizeof(FiWord),CENSUS_EnvLevel);
                *level=(FiWord)p;
                FiEnv env=fiEnvPush(level,NULL);
                FiClos clos=fiClosMakeFun(env,&prog);
                globals[0]=(uintptr_t)clos;roots(globals,sizeof(globals));
                stoGc();contents(p);
                CHECK(clos->env==env && env->level==level && *level==(FiWord)p);
                globals[0]=0;released(clos);
                CHECK(stoPointerToPcStart(env)==NULL);
                CHECK(stoPointerToPcStart(level)==NULL);
                CHECK(stoPointerToPcStart(p)==NULL);
        }

        /* Heap-field-only Box child: the OS root map contains only the
         * encoded parent, never the child or its raw/decoded address. */
        uintptr_t *parent=node(),*child=node();
        parent[0]=boxed(child,FOAM_BOX_MNODE);
        globals[0]=boxed(parent,FOAM_BOX_MNODE);roots(globals,sizeof(globals));
        for(unsigned round=0;round<12;++round) {stoGc();contents(parent);contents(child);}
        globals[0]=0;released(parent);CHECK(stoPointerToPcStart(child)==NULL);

        /* M5 typed Box-array storage is pointer-bearing. Only the array is
         * an OS root; neither raw child addresses nor decoded payload cells
         * can make a missed heap-field scan pass. Prove reclamation too. */
        FiBox *boxArray=fiArrNew_Box(3);
        uintptr_t *first=node(),*second=node();
        FiBits128 arrayBits={UINT64_C(0x1023456789abcdef),UINT64_C(0xfedcba9876543210)};
        boxArray[0]=boxed(first,FOAM_BOX_MNODE);
        boxArray[1]=boxed(second,FOAM_BOX_MLEAF);
        boxArray[2]=FI_BOX_FN_BOX(Bits128)(arrayBits);
        uintptr_t arrayCell;
        CHECK(foamBoxGcReferent(boxArray[2],&arrayCell));
        globals[0]=(uintptr_t)boxArray;roots(globals,sizeof(globals));
        for(unsigned round=0;round<12;++round) {
                stoGc();contents(first);contents(second);
                CHECK(stoPointerToPcStart(boxArray)==boxArray);
                FiBits128 value=FI_BOX_FN_UNBOX(Bits128)(boxArray[2]);
                CHECK(value.lo==arrayBits.lo && value.hi==arrayBits.hi);
        }
        globals[0]=0;released(boxArray);
        CHECK(stoPointerToPcStart(first)==NULL);
        CHECK(stoPointerToPcStart(second)==NULL);
        CHECK(stoPointerToPcStart((void *)arrayCell)==NULL);

        /* Allocation metadata, rather than Box tag, decides whether fields
         * are traced. A pointer-free parent cannot retain a hidden child. */
        parent=node(31);child=node();parent[0]=boxed(child,FOAM_BOX_MNODE);
        globals[0]=boxed(parent,FOAM_BOX_MLEAF);roots(globals,sizeof(globals));
        stoGc();contents(parent);CHECK(stoPointerToPcStart(child)==NULL);
        globals[0]=0;released(parent);

        /* Ordinary interior pointers use the same authoritative validation. */
        child=node();globals[17]=(uintptr_t)child+39;roots(globals,sizeof(globals),OSMEM_STACK);
        stoGc();contents(child);globals[17]=0;released(child);

        /* Preserve existing top-level weak exclusions and wrap-up actions. */
        child=node();globals[31]=boxed(child,FOAM_BOX_MNODE);
        MemRegion *savedWeak=weakRegions;
        stoWeakRegion(globals+31,globals+32,weakCollected,weakCompleted);
        roots(globals,sizeof(globals));stoGc();
        CHECK(stoPointerToPcStart(child)==NULL);
        CHECK(globals[31]==0 && weakOne==1 && weakDone==1);
        weakRegions=savedWeak;

        /* Explicit registered roots remain roots even outside the OS map. */
        child=node();uintptr_t registered=boxed(child,FOAM_BOX_MNODE);
        stoRootRegion(&registered,&registered+1);
        roots(globals,sizeof(globals));stoGc();contents(child);
        stoRemoveRootRegion(&registered,&registered+1);released(child);

        /* Real managed scalar payload cell, with no incidental decoded root. */
        FiBits128 wide={UINT64_C(0x123456789abcdef0),UINT64_C(0xfedcba9876543210)};
        FiBox scalar=FI_BOX_FN_BOX(Bits128)(wide);
        uintptr_t cell;
        CHECK(foamBoxGcReferent(scalar,&cell));
        globals[47]=scalar;roots(globals,sizeof(globals));
        for(unsigned round=0;round<12;++round) {
                stoGc();CHECK(stoPointerToPcStart((void *)cell)!=NULL);
                FiBits128 value=FI_BOX_FN_UNBOX(Bits128)(globals[47]);
                CHECK(value.lo==wide.lo && value.hi==wide.hi);
        }
        globals[47]=0;released((void *)cell);

        /* Copy-out/copy-in around the existing fixed and extra transport. */
        for(FiWord extra : {0UL,1UL}) {
                child=node();FiWord value=boxed(child,FOAM_BOX_MNODE);
                if(extra) {fiMustTailPrepareExtraBuffer(101);(*fiMustTailExtraBufferRef())[100]=value;}
                else fiThreadState.argBuffer[3]=value;
                FiGenericEntry entry=genericEntry;
                FiWord result=entry(NULL,extra,0,0),second=fiThreadState.argBuffer[1];
                fiThreadState.argBuffer[1]=0;
                CHECK(result==value && second==value);
                roots(&result,sizeof(result),OSMEM_STACK);stoGc();contents(child);
                result=0;released(child);
        }
        controlled=false;
        printf("BOX ROOT LIFETIMES PASS %u\n",passed);
}
