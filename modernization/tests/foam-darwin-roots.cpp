/* Strict roots: no incidental register/stack/global alias is in the OS map.
 * The collector, page map, marking, pending work, sweep and weak code are real. */
#include "axlgen.h"
#include "opsys.h"
static struct osMemMap **controlledMemMap(int);
#ifdef NONCONTIGUOUS
static void *testAlloc(ULong*);
#define osAlloc(p) testAlloc(p)
#endif
#define osMemMap(mask) controlledMemMap(mask)
#include "store.cpp"
#undef osMemMap
#ifdef NONCONTIGUOUS
#undef osAlloc
#endif
#include "foam_c.h"
#include <sys/mman.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <initializer_list>
#include <map>
#include <unordered_map>
#include <setjmp.h>
#include <dlfcn.h>
static struct osMemMap regions[512];
static struct osMemMap *maps[512];
static unsigned nr,passed;
#ifdef NONCONTIGUOUS
static void *pieces[200];static size_t pieceBytes[200];static unsigned npieces;
static uintptr_t *interleaved;
static void *testAlloc(ULong *n) {
    static char *arena;static size_t used;
    size_t host=(size_t)sysconf(_SC_PAGESIZE);
    if(!arena) {arena=(char*)mmap(NULL,256UL<<20,PROT_NONE,MAP_PRIVATE|MAP_ANON,-1,0);if(arena==MAP_FAILED)abort();}
    size_t bytes=(*n+host-1)&~(host-1);
    if(used+bytes+host*2>(256UL<<20)||npieces+2>=200)abort();
    char *p=arena+used;
    if(mprotect(p,bytes+host,PROT_READ|PROT_WRITE))abort();
    pieces[npieces]=p;pieceBytes[npieces++]=bytes;
    pieces[npieces]=p+bytes;pieceBytes[npieces++]=host;
    interleaved=(uintptr_t*)(p+bytes);used+=bytes+2*host;*n=bytes;
    return p;
}
#endif

static bool realMapper;
static struct osMemMap **controlledMemMap(int mask) { return realMapper ? osMemMap(mask) : maps; }
#define CHECK(x) do { if (!(x)) {fprintf(stderr,"FAIL %s at %d (checks=%u)\n",#x,__LINE__,passed);exit(1);} ++passed; } while(0)
static uintptr_t globalRoot;
static thread_local uintptr_t tlsRoot;
static unsigned weakCalls,weakEnd;
static void weakGone(void **) {++weakCalls;}
static void weakDone() {++weakEnd;}
static void begin() {nr=0;regions[0].use=OSMEM_END;maps[0]=regions;}
static void region(void *base,size_t bytes,unsigned use) {
    regions[nr]={use,base,(char*)base+bytes};maps[nr]=&regions[nr];++nr;
    regions[nr].use=OSMEM_END;maps[nr]=&regions[nr];
}
static void managed(void *a,void *b,bool whole) {
    #ifdef NONCONTIGUOUS
    if(whole) {for(unsigned i=0;i<npieces;++i)region(pieces[i],pieceBytes[i],OSMEM_DDATA);}
#else
    if(whole) region(heapStart,heapEnd-heapStart,OSMEM_DDATA);
#endif
    else {
        uintptr_t pa=(uintptr_t)pgOf(a),pb=(uintptr_t)pgOf(b);
        region((void*)pa,PgSize,OSMEM_DDATA);
        if(pa!=pb) region((void*)pb,PgSize,OSMEM_DDATA);
    }
}
static uintptr_t *node(unsigned code=30) {
    auto p=(uintptr_t*)__stoAlloc(code,64);memset(p,0,64);p[7]=0x13579bdf;return p;
}
static uintptr_t box(void *p,unsigned tag=FOAM_BOX_MNODE) {
    FoamBoxWord b;CHECK(foamBoxOfPointer((uintptr_t)p,tag,5,&b)==FOAM_BOX_OK);return b;
}
static void live(uintptr_t *p) {CHECK(stoPointerToPcStart(p)==p);CHECK(p[7]==0x13579bdf);}
static void dead(void *p) {CHECK(stoPointerToPcStart(p)==NULL);}
static StoReference tracedReference;
static unsigned retainedByTracer;
static int retainingTracer(void **lo, void **hi) {
    if (lo < hi) {
        tracedReference = stoExportReference(lo[0]);
        if (tracedReference) ++retainedByTracer;
    }
    return 0;
}
#ifdef ALDOR_PGC_SHADOW
static int shadowTracer(void **lo,void **hi) {return hi>lo?stoMarkObject(lo[0]):0;}
#endif
int main(int argc,char **argv) {
    begin();
    if(argc==2 && !strcmp(argv[1],"implementation-static")) {
        // IDATA belongs to the executable even when dyld loads a library first.
        // The injected library supplies data only; it intercepts no functions.
        auto image=osMemMap(OSMEM_IDATA);
        CHECK(image);
        auto contains=[image](void *address) {
            auto p=(uintptr_t)address;
            for(auto mm=image;(*mm)->use!=OSMEM_END;++mm)
                if((*mm)->use==OSMEM_IDATA &&
                   (uintptr_t)(*mm)->lo<=p && p<(uintptr_t)(*mm)->hi)
                    return true;
            return false;
        };
        CHECK(contains(&globalRoot));
        if(getenv("ALDOR_IMAGE_ROOT_TEST")) {
            void *foreign=dlsym(RTLD_DEFAULT,"aldorImageRootForeign");
            CHECK(foreign);
            CHECK(!contains(foreign));
        }
        /* Let compiler Store register its actual owned image at initialization,
         * then exclude native execution aliases from all subsequent GC. Runtime
         * clients deliberately receive no blanket registration of their image. */
        realMapper=true;stoCtl(StoCtl_GcLevel,StoCtl_GcLevel_Demand);
        stoRegister(30,true);auto p=node();realMapper=false;
        globalRoot=(uintptr_t)p;stoGc();
#ifdef FOAM_RTS
        dead(p);
#else
        live(p);globalRoot=0;stoGc();dead(p);
#endif
        printf("DARWIN ROOT REGRESSION PASS %u\n",passed);return 0;
    }
    stoCtl(StoCtl_GcLevel,StoCtl_GcLevel_Demand);stoRegister(30,true);stoRegister(31,false);
    stoRootRegion(&globalRoot, &globalRoot + 1);
    stoRootRegion(&tlsRoot, &tlsRoot + 1);
    if(argc==2 && !strcmp(argv[1],"kind-init")) {
        for (unsigned kind : {STO_INTEGER_FORMAT_CODE, STO_STRING_FORMAT_CODE, STO_SCALAR_CODE}) {
            auto parent=node(kind),child=node();parent[0]=(uintptr_t)child;
            globalRoot=(uintptr_t)parent;begin();stoGc();
            live(parent);dead(child);CHECK(stoObNoInternalPtrs[kind]);
            globalRoot=0;stoGc();dead(parent);
        }
        printf("DARWIN ROOT REGRESSION PASS %u\n",passed);return 0;
    }
#ifdef ALDOR_PGC_SHADOW
    if(argc==2 && !strcmp(argv[1],"stack-shadow")) {
        for(unsigned mode=0;mode<7;++mode) {
            auto first=node(),second=node();
            auto parent=(uintptr_t)first>(uintptr_t)second?first:second;
            auto child=parent==first?second:first;
            parent[0]=(uintptr_t)child;
            /* The offered word is deliberately integer data, never used to
             * access storage. Inspection aliases are outside the strict map. */
            if(mode==6) {
                stoRegister(29,true);stoSetTracer(29,(void *)shadowTracer);
                stoRecode(parent,29);parent[1]=(uintptr_t)node();
            }
            uintptr_t nonreference=mode==0?(uintptr_t)parent:
                mode==1?(uintptr_t)parent+9:mode==2?(uintptr_t)parent+6:
                mode==3?(uintptr_t)parent+64:mode==4?box(parent):
                mode==5?(uintptr_t)child-1:(uintptr_t)parent+9;
            begin();region(&nonreference,sizeof(nonreference),OSMEM_STACK);
            pgc1StatsReset();stoGc();
            Pgc1Stats s;pgc1StatsGet(&s);
            if(s.shadowFailures || s.shadowMismatches || s.shadowCollections!=1)
                fprintf(stderr,"SHADOW failure mode=%u samples=%llu failed=%llu mismatch=%llu live1=%llu live2=%llu edges=%zu\n",
                    mode,(unsigned long long)s.shadowCollections,(unsigned long long)s.shadowFailures,
                    (unsigned long long)s.shadowMismatches,(unsigned long long)s.live1Objects,
                    (unsigned long long)s.live2Objects,pgc1.edgeCount);
            CHECK(s.shadowCollections==1 && !s.shadowFailures && !s.shadowMismatches);
            bool extended=(mode>=1 && mode<=3)||mode==6;
            CHECK(s.exclusiveObjects==(extended?2u:0u));
            CHECK(s.exclusiveBytes==(extended?128u:0u));
            CHECK(s.exclusiveDirectObjects==(extended?1u:0u));
            CHECK(s.exclusiveTransitiveObjects==(extended?1u:0u));
            if(mode!=5){live(parent);live(child);}else{dead(parent);dead(child);}
            if(mode==6){dead((void *)parent[1]);stoSetTracer(29,NULL);}
            printf("SHADOW CONTROL mode=%u live1=%llu live2=%llu exclusive=%llu bytes=%llu "
                   "base=%llu interior=%llu endpoint=%llu box=%llu tagged=%llu both=%llu\n",
                mode,(unsigned long long)s.live1Objects,(unsigned long long)s.live2Objects,
                (unsigned long long)s.exclusiveObjects,(unsigned long long)s.exclusiveBytes,
                (unsigned long long)s.ordinaryBase,(unsigned long long)s.ordinaryInterior,
                (unsigned long long)s.ordinaryEndpoint,(unsigned long long)s.boxBase,
                (unsigned long long)s.taggedOrdinary,(unsigned long long)s.bothValid);
            nonreference=0;stoGc();dead(parent);dead(child);
        }
        printf("DARWIN ROOT REGRESSION PASS %u\n",passed);return 0;
    }
#endif
#ifdef DARWIN_ROOT_AUDIT
    if(argc==2 && !strcmp(argv[1],"real-mapper")) {
        /* The actual Mach mapper must offer owned pages: otherwise a zero
         * admission count would not distinguish the old implementation.
         * Raw aliases here are legitimate roots. Reclamation is tested below
         * with a controlled map that excludes all incidental aliases. */
        auto p=node();p[0]=(uintptr_t)p;globalRoot=(uintptr_t)p;
        realMapper=true;stoGc();live(p);
        auto mm=osMemMap(OSMEM_STACK|OSMEM_IDATA|OSMEM_DDATA);
        unsigned ownedCovered=0,foreignCovered=0;
        for(;(*mm)->use!=OSMEM_END;++mm) {
            uintptr_t a=(uintptr_t)(*mm)->lo,z=(uintptr_t)(*mm)->hi;
            if(a<(uintptr_t)heapStart)a=(uintptr_t)heapStart;
            if(z>(uintptr_t)heapEnd)z=(uintptr_t)heapEnd;
            while(a<z) {
                Length i=(a-(uintptr_t)heapStart)>>LgPgSize;
                if(pgMap[i]==PgForeign)++foreignCovered;else ++ownedCovered;
                uintptr_t next=(uintptr_t)heapStart+((uintptr_t)(i+1)<<LgPgSize);
                a=next<z?next:z;
            }
        }
        printf("DARWIN OS ROOTS owned_bytes=%lu foreign_bytes=%lu owned_pages_present=%u foreign_pages_present=%u\n",
               (unsigned long)darwinRootOwnedBytes,(unsigned long)darwinRootForeignBytes,ownedCovered,foreignCovered);
        CHECK(ownedCovered>0);CHECK(darwinRootOwnedBytes==0);CHECK(darwinRootForeignBytes>0);
        realMapper=false;globalRoot=0;begin();managed(p,p,true);stoGc();dead(p);
        printf("DARWIN ROOT REGRESSION PASS %u\n",passed);return 0;
    }
#else
    (void)argc;(void)argv;
#endif
    size_t host=(size_t)sysconf(_SC_PAGESIZE);
    auto foreign=(uintptr_t*)mmap(NULL,host*3,PROT_READ|PROT_WRITE,MAP_ANON|MAP_PRIVATE,-1,0);
    CHECK(foreign!=MAP_FAILED);CHECK(mprotect((char*)foreign+host,host,PROT_NONE)==0);
    /* Every combination proves child tracing and reclamation with no remaining
     * legitimate root, while readable managed pages are still offered as DDATA. */
    for(bool whole : {false,true}) for(unsigned loc=0;loc<6;++loc) for(unsigned encoding=0;encoding<4;++encoding) {
        if(getenv("WHOLE_ONLY")&&!whole)continue;
        auto parent=node(),child=node();parent[0]=(uintptr_t)child;child[0]=(uintptr_t)child;
        uintptr_t stackRoot=0,*slot=loc==0?&stackRoot:loc==1?&globalRoot:loc==2?&tlsRoot:loc==5?(uintptr_t*)((char*)foreign+host*2):foreign;
        *slot=encoding==0?(uintptr_t)parent:encoding==1?(uintptr_t)parent+39:box(parent,encoding==2?FOAM_BOX_MNODE:FOAM_BOX_MLEAF);
        MemRegion *saved=rootRegions;
        begin();
        if(loc>=3) stoRootRegion(slot,slot+1);
        else region(slot,sizeof(*slot),loc==0?OSMEM_STACK:loc==1?OSMEM_IDATA:OSMEM_DDATA);
        managed(parent,child,whole);
        /* A second foreign VM region beyond an inaccessible VM gap. */
        region((char*)foreign+host*2,host,OSMEM_DDATA);
        bool nativeInterior=loc==0;
        bool keep=encoding!=1 || nativeInterior;
        for(int k=0;k<3;++k) {stoGc();if(keep){live(parent);live(child);}else{dead(parent);dead(child);}}
        *slot=0;if(loc>=3)stoRemoveRootRegion(slot,slot+1);CHECK(rootRegions==saved);
        ULong collected=stoBytesGc;
        stoGc();dead(parent);dead(child);CHECK(!keep || stoBytesGc>=collected+128);
    }
    /* Language is irrelevant: unregistered persistent native memory is not
     * searched, while execution-state scanning remains unconditional. */
    for(unsigned use : {OSMEM_STACK, OSMEM_IDATA, OSMEM_DDATA}) {
        auto p=node();uintptr_t slot=(uintptr_t)p+39;
        begin();region(&slot,sizeof(slot),use);managed(p,p,true);
        stoGc();
        if(use==OSMEM_STACK) live(p);else dead(p);
        slot=0;stoGc();
    }
    for (unsigned api=0; api<5; ++api) {
        auto p=api==0 ? (uintptr_t*)__stoAlloc(30,64) :
               api==1 ? (uintptr_t*)fi0Alloc(64,30) :
               api==2 ? (uintptr_t*)fi0AllocScalar(64) :
               api==3 ? (uintptr_t*)fiArrNew_Word(8) :
                        (uintptr_t*)fiArrNew_Byte(64);
        memset(p,0,64);p[7]=0x13579bdf;
        uintptr_t slot=(uintptr_t)p;
        begin();region(&slot,sizeof(slot),OSMEM_DDATA);managed(p,p,true);
        StoReference ref=stoExportReference(p);CHECK(ref!=nullptr);
        stoGc();live(p);CHECK(stoReleaseReference(ref)==1);
        stoGc();dead(p);slot=0;
    }
    /* Deeply reached objects are independent of the passed ownership chain.
     * Duplicate registrations retain independently, including derived views. */
    {
        auto a=node(),b=node(),c=node(),d=node();
        a[0]=(uintptr_t)b;b[0]=(uintptr_t)c;c[0]=(uintptr_t)d;
        begin();
        StoReference first=stoExportReference((void*)c[0]);
        StoReference second=stoExportReference(d);
        CHECK(first && second && first!=second);
        CHECK(!stoExportReference(d+1));CHECK(!stoExportReference(d+8));
        CHECK(!stoExportReference(nullptr));
        c[0]=0;stoGc();dead(a);dead(b);dead(c);live(d);
        volatile uintptr_t *view=d+4;*view=12345;
        CHECK(stoReleaseReference(first)==1);stoGc();live(d);CHECK(*view==12345);
        CHECK(stoReleaseReference(second)==1);stoGc();dead(d);
        CHECK(!stoExportReference(d));CHECK(stoReleaseReference(nullptr)==0);
    }
    /* libc environment storage owns a copy, not an unregistered managed
     * String. Prove independence after mutation and actual reclamation. */
    {
        begin();
        auto input=(char*)__stoAlloc(STO_STRING_FORMAT_CODE,128);
        strcpy(input,"ALDOR_PGC1_OWNED_ENV=retained-copy");
        CHECK(osPutEnv(input)==0);CHECK(!osPutEnvIsKept());
        memset(input,'x',strlen(input));
        stoGc();CHECK(!stoIsPointer(input));
        CHECK(getenv("ALDOR_PGC1_OWNED_ENV") &&
              !strcmp(getenv("ALDOR_PGC1_OWNED_ENV"),"retained-copy"));
        char remove[]="ALDOR_PGC1_OWNED_ENV";CHECK(osPutEnv(remove)==0);
    }
    /* Native containers are not implicitly traversed. This deliberately
     * unregistered control is inspected through allocation metadata only. */
    {
        begin();auto p=node();std::vector<uintptr_t*> refs;refs.push_back(p);
        stoGc();dead(p); // Do not dereference the deliberately reclaimed object.
    }
    /* A registered native container owns its host-allocated backing ranges.
     * Strict roots deliberately exclude every incidental stack/global alias. */
    {
        begin();auto p=node();
        {
            StoRootVector<uintptr_t*> refs;refs.push_back(p);
            refs.reserve(300);stoGc();live(p);CHECK(refs[0]==p);
            refs.clear();refs.shrink_to_fit();
        }
        stoGc();dead(p);
    }
    /* Registration from a creator tracer occurs after root discovery. It must
     * mark the newly registered target and traverse its children this cycle. */
    {
        begin();stoRegister(29,true);auto parent=node(29),child=node(),grandchild=node();
        parent[0]=(uintptr_t)child;child[0]=(uintptr_t)grandchild;
        stoSetTracer(29,(void*)retainingTracer);
        globalRoot=(uintptr_t)parent;stoGc();
        CHECK(retainedByTracer==1 && tracedReference);live(child);live(grandchild);
        stoSetTracer(29,nullptr);parent[0]=0;globalRoot=0;stoGc();
        dead(parent);live(child);live(grandchild);
        CHECK(stoReleaseReference(tracedReference)==1);tracedReference=nullptr;
        stoGc();dead(child);dead(grandchild);
    }
    /* Associative allocators rebind to native nodes and bucket arrays. */
    {
        begin();auto p=node();
        {
            using Pair=std::pair<const int,uintptr_t*>;
            std::map<int,uintptr_t*,std::less<int>,StoRootAllocator<Pair>> tree;
            std::unordered_map<int,uintptr_t*,std::hash<int>,std::equal_to<int>,StoRootAllocator<Pair>> table;
            tree.emplace(1,p);table.emplace(2,p);table.rehash(1000);
            stoGc();live(p);CHECK(tree[1]==p && table[2]==p);
            tree.clear();stoGc();live(p);table.clear();
        }
        stoGc();dead(p);
    }
    /* Ordinary C++ exceptions retire registered native buffers by destruction. */
    {
        begin();auto p=node();
        try { StoRootVector<uintptr_t*> refs{p};stoGc();live(p);throw 42; }
        catch (int value) { CHECK(value==42); }
        stoGc();dead(p);
    }
    /* A nonlocal transfer does not implicitly release persistent retention. */
    {
        begin();auto p=node();static StoReference saved; jmp_buf escape;
        if (!setjmp(escape)) {saved=stoExportReference(p);CHECK(saved);longjmp(escape,1);}
        stoGc();live(p);CHECK(stoReleaseReference(saved)==1);saved=nullptr;
        stoGc();dead(p);
    }
    /* Region replacement establishes the new roots before retiring the old. */
    {
        begin();auto p=node();uintptr_t oldSlots[2]={(uintptr_t)p,0},newSlots[2]={box(p),0};
        stoRootRegion(oldSlots,oldSlots+2);stoRootRegion(newSlots,newSlots+2);
        stoRemoveRootRegion(oldSlots,oldSlots+2);oldSlots[0]=0;
        stoGc();live(p);stoRemoveRootRegion(newSlots,newSlots+2);
        stoGc();dead(p);
    }
    for(unsigned offset : {0u,8u,64u}) {
        auto p=node();uintptr_t slot=box(p);
        if(offset)slot=(uintptr_t)p+offset;
        MemRegion *saved=rootRegions;
        stoRootRegion(&slot,&slot+1);
        begin();region(&slot,sizeof(slot),OSMEM_IDATA);managed(p,p,true);
        stoGc();
        if(offset==0)live(p);else dead(p);
        stoRemoveRootRegion(&slot,&slot+1);CHECK(rootRegions==saved);
        slot=0;stoGc();
    }
    /* Pointer-free parent does not retain a child even when its owned page is
     * listed as writable VM root memory. */
    auto parent=node(31),child=node();parent[0]=box(child);globalRoot=(uintptr_t)parent;
    begin();region(&globalRoot,sizeof(globalRoot),OSMEM_IDATA);managed(parent,child,true);
    stoGc();live(parent);dead(child);globalRoot=0;stoGc();dead(parent);
    /* Explicit registration of an owned slot is intentionally stronger than
     * implicit discovery. A pointer-free holder cannot trace this child. */
    parent=node(31);child=node();parent[0]=(uintptr_t)child;globalRoot=(uintptr_t)parent;
    MemRegion *savedRoots=rootRegions;stoRootRegion(parent,parent+1);
    begin();region(&globalRoot,sizeof(globalRoot),OSMEM_IDATA);managed(parent,child,true);
    stoGc();live(parent);live(child);
    rootRegions=savedRoots;stoGc();live(parent);dead(child);
    globalRoot=0;stoGc();dead(parent);
    /* Weak slots stay excluded when scanning foreign writable memory. */
    child=node();foreign[0]=box(child);MemRegion *savedWeak=weakRegions;
    stoWeakRegion(foreign,foreign+1,weakGone,weakDone);
    begin();region(foreign,sizeof(*foreign),OSMEM_DDATA);managed(child,child,true);
    stoGc();dead(child);CHECK(foreign[0]==0 && weakCalls==1 && weakEnd==1);weakRegions=savedWeak;
    /* Whole scalar payloads may contain arbitrary pointer-looking bytes.
     * Only the prefix before NUL is the logical String; unused capacity is
     * deliberately adversarial. Explicit maps exclude incidental C aliases. */
    for(unsigned kind : {STO_STRING_FORMAT_CODE,STO_SCALAR_CODE}) {
        auto payload=(uintptr_t *)__stoAlloc(kind,64);child=node();
        memset(payload,0,64);memcpy(payload,"pgc1",5);
        payload[2]=(uintptr_t)child;payload[3]=box(child);
        globalRoot=(uintptr_t)payload;begin();region(&globalRoot,sizeof(globalRoot),OSMEM_IDATA);
        managed(payload,child,true);stoGc();
        CHECK(stoPointerToPcStart(payload)==payload);dead(child);
        CHECK(!strcmp((char *)payload,"pgc1"));
        globalRoot=0;stoGc();dead(payload);
    }
    {
        auto payload=(uintptr_t *)fiArrNew_Char(64);child=node();
        memcpy(payload,"pgc1",5);payload[2]=(uintptr_t)child;payload[3]=box(child);
        CHECK(stoCode(payload)==STO_SCALAR_CODE);
        globalRoot=(uintptr_t)payload;begin();region(&globalRoot,sizeof(globalRoot),OSMEM_IDATA);
        managed(payload,child,true);stoGc();
        CHECK(stoPointerToPcStart(payload)==payload);dead(child);
        CHECK(!strcmp((char *)payload,"pgc1"));
        globalRoot=0;stoGc();dead(payload);
    }
    /* Explicit scalar allocation retains zero initialization. Legacy Byte
     * calls (including previously compiled Box/Env wrappers) stay traced. */
    for (unsigned kind=0; kind<3; ++kind) {
        bool scalar=kind==0;
        auto payload=scalar ? (uintptr_t*)fiArrNewScalar(64) :
                     kind==1 ? (uintptr_t*)fiArrNew_Byte(64) :
                               (uintptr_t*)fiArrNew_Env(8);
        for (unsigned i=0; i<64; ++i) CHECK(((unsigned char*)payload)[i]==0);
        CHECK((stoCode(payload)==STO_SCALAR_CODE)==bool(scalar));
        child=node();payload[2]=(uintptr_t)child;
        globalRoot=(uintptr_t)payload;begin();region(&globalRoot,sizeof(globalRoot),OSMEM_IDATA);
        managed(payload,child,true);stoGc();
        CHECK(stoPointerToPcStart(payload)==payload);
        if (scalar) dead(child); else live(child);
        globalRoot=0;stoGc();dead(payload);dead(child);
    }
    /* M5 managed Box arrays and wide scalar cells must still trace normally. */
    FiBox *array=fiArrNew_Box(3);auto c1=node(),c2=node();
    array[0]=box(c1);array[1]=box(c2,FOAM_BOX_MLEAF);
    FiBits128 bits={0x123456789abcdef0ULL,0xfedcba9876543210ULL};
    array[2]=FI_BOX_FN_BOX(Bits128)(bits);uintptr_t cell;CHECK(foamBoxGcReferent(array[2],&cell));
    foreign[0]=(uintptr_t)array;stoRootRegion(foreign,foreign+1);
    begin();region(foreign,sizeof(*foreign),OSMEM_DDATA);managed(array,c1,true);
    for(int k=0;k<12;++k) {stoGc();live(c1);live(c2);auto v=FI_BOX_FN_UNBOX(Bits128)(array[2]);CHECK(v.lo==bits.lo&&v.hi==bits.hi);}
    foreign[0]=0;stoRemoveRootRegion(foreign,foreign+1);stoGc();dead(array);dead(c1);dead(c2);dead((void*)cell);
    /* Heap growth, many sections and wide pending work; release entire graph. */
    auto graph=(uintptr_t*)__stoAlloc(30,20000*sizeof(uintptr_t));
    for(int i=0;i<20000;++i) graph[i]=(uintptr_t)node();
    globalRoot=(uintptr_t)graph;begin();region(&globalRoot,sizeof(globalRoot),OSMEM_IDATA);managed(graph,graph,true);
    for(int k=0;k<3;++k) {stoGc();for(int i=0;i<20000;++i) live((uintptr_t*)graph[i]);}
    auto old=(uintptr_t*)graph[19999];globalRoot=0;stoGc();dead(graph);dead(old);
#ifdef NONCONTIGUOUS
    /* Foreign storage really lies inside the dense map between owned sections.
     * A PROT_NONE page follows it and is intentionally not in the VM map. */
    child=node();interleaved=nullptr;
    for(unsigned i=1;i<npieces;i+=2)
        if((uintptr_t)pieces[i]>(uintptr_t)heapStart && (uintptr_t)pieces[i]<(uintptr_t)heapEnd && pgMap[pgNo(pieces[i])]==PgForeign) {interleaved=(uintptr_t*)pieces[i];break;}
    CHECK(interleaved!=nullptr);CHECK((uintptr_t)interleaved>(uintptr_t)heapStart);
    CHECK(pgMap[pgNo(interleaved)]==PgForeign);
    *interleaved=(uintptr_t)child;begin();managed(child,child,true);
    stoGc();dead(child); // Unregistered native heap is deliberately ignored.
    child=node();*interleaved=(uintptr_t)child;
    stoRootRegion(interleaved,interleaved+1);stoGc();live(child);
    stoRemoveRootRegion(interleaved,interleaved+1);*interleaved=0;stoGc();dead(child);
    CHECK(npieces>4);
#endif
    munmap(foreign,host*3);
#ifdef DARWIN_ROOT_AUDIT
    printf("DARWIN IMPLICIT ROOTS owned_bytes=%lu foreign_bytes=%lu\n",
           (unsigned long)darwinRootOwnedBytes,(unsigned long)darwinRootForeignBytes);
    CHECK(darwinRootOwnedBytes==0);
#endif
    printf("DARWIN ROOT REGRESSION PASS %u\n",passed);
}
