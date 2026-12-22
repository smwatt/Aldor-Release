/* Deterministic collector checks: only explicit ranges are roots. Keeping a
 * pointer in the test harness cannot make a missed Box interpretation pass. */
#if defined(__APPLE__)
# define _DARWIN_C_SOURCE 1
#endif
#include "store.cpp"
#include "foam_box.h"
#include <stdio.h>
#include <string.h>
#include <initializer_list>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>
#if defined(__APPLE__)
#include <mach/mach.h>
#include <mach/mach_vm.h>
#endif

static unsigned passed, failed;
#define CHECK(name, expression) do { \
        if (expression) ++passed; \
        else { ++failed; fprintf(stderr, "FAIL %s\n", name); } \
} while (0)

/* Keep fixture preconditions active when testing the production NDEBUG mode. */
#define REQUIRE(expression) do { if (!(expression)) { \
        fprintf(stderr,"required: %s at %s:%d\n",#expression,__FILE__,__LINE__); \
        abort(); } } while (0)
static void *objects[64];
static unsigned objectCount;
static void *object(unsigned code, unsigned bytes)
{
        void *p = __stoAlloc(code, bytes);
        memset(p, 0, bytes);
        objects[objectCount++] = p;
        return p;
}
static void clearMarks(void)
{
        for (unsigned i=0; i<objectCount; ++i) {
                Section *s=sectFor(objects[i]);
                unsigned q=qmNo(objects[i], s);
                if (!s->isFixed)
                        while (QmInfoKind(s->info[q])==QmFollow) --q;
                unsigned count=s->isFixed ? 1 :
                        ((MxMem *)ptrOff((char *)s->data,q*s->qmSize))->nbytesThis/s->qmSize;
                for(unsigned j=0; j<count; ++j) QmInfoClearMark(s->info[q+j]);
        }
}
static bool marked(void *p)
{
        Section *s=sectFor(p);
        return QmInfoMark(s->info[qmNo(p,s)])!=0;
}
static int scan(uintptr_t word)
{
        void *candidate=(void *)word;
        stoGcWorkBegin();
        int n=stoGcMarkRange(&candidate, &candidate+1, 0);
        n+=stoGcWorkDrain();
        stoGcWorkActive=false;
        return n;
}
static uintptr_t box(void *p, unsigned tag, unsigned code)
{
        FoamBoxWord value=0;
        CHECK("encoding supported",foamBoxOfPointer((uintptr_t)p,tag,code,&value)==FOAM_BOX_OK);
        return (uintptr_t)value;
}
/* The normal host heap need not contain address pairs separated by the LoBox
 * shift. A white-box heap with two safely reserved VM pages makes both
 * interpretations pass the unchanged real page/quantum checks deterministically.
 * It never changes the production allocator or scans incidental process roots.
 */
static void ambiguity(void)
{
#if defined(__APPLE__) && FOAM_BOX_REP == FOAM_BOX_LOBOX
        mach_vm_address_t first = 0;
        kern_return_t kr = KERN_NO_SPACE;
#if defined(__x86_64__)
        /* Intel macOS can reserve the whole low probe window and
         * continue past 8 GiB. Start above those reservations. */
        const uint64_t base = UINT64_C(0x240000000);
#else
        const uint64_t base = UINT64_C(0x110000000);
#endif
        /* On macOS the shared-cache reservation occupies many power-of-two
         * addresses. Search a bounded set of low gaps; FIXED never overwrites
         * an existing mapping (VM_FLAGS_OVERWRITE is deliberately absent). */
        for (unsigned i = 0; i < 16 && kr != KERN_SUCCESS; ++i) {
                first = base + (uint64_t)i * UINT64_C(0x1000000);
                kr = mach_vm_allocate(mach_task_self(), &first, 16384, VM_FLAGS_FIXED);
        }
        CHECK("reserve first ambiguity page", kr == KERN_SUCCESS);
        if (kr != KERN_SUCCESS) return;
        Section *a = sectPrepare((Page *)(uintptr_t)first, 1, 64, 1);
        uintptr_t decoded = (uintptr_t)a->data;
        FoamBoxWord word;
        REQUIRE(foamBoxOfPointer(decoded, FOAM_BOX_MNODE, 5, &word) == FOAM_BOX_OK);
        mach_vm_address_t second = (mach_vm_address_t)(word & ~(uintptr_t)(PgSize-1));
        mach_vm_address_t secondMapping = second & ~UINT64_C(16383);
        mach_vm_address_t wantedMapping = secondMapping;
        kr = mach_vm_allocate(mach_task_self(), &secondMapping, 16384, VM_FLAGS_FIXED);
        if (kr != KERN_SUCCESS) {
                /* New macOS shared-region reservations cover otherwise empty
                 * address pairs. This isolated fixture may replace an absent
                 * mapping or a no-access reservation, never readable data. */
                mach_vm_address_t region = wantedMapping;
                mach_vm_size_t size = 0;
                vm_region_basic_info_data_64_t info;
                mach_msg_type_number_t count = VM_REGION_BASIC_INFO_COUNT_64;
                mach_port_t name;
                kern_return_t query = mach_vm_region(mach_task_self(), &region,
                        &size, VM_REGION_BASIC_INFO_64, (vm_region_info_t)&info,
                        &count, &name);
                bool empty = query == KERN_SUCCESS &&
                        (region >= wantedMapping + 16384 ||
                         (region <= wantedMapping &&
                          region + size >= wantedMapping + 16384 &&
                          info.protection == VM_PROT_NONE));
                CHECK("ambiguity reservation contains no readable data", empty);
                if (empty) {
                        secondMapping = wantedMapping;
                        kr = mach_vm_allocate(mach_task_self(), &secondMapping,
                                16384, VM_FLAGS_FIXED | VM_FLAGS_OVERWRITE);
                }
        }
        CHECK("reserve second ambiguity page", kr == KERN_SUCCESS && secondMapping == wantedMapping);
        if (kr != KERN_SUCCESS) {
                fprintf(stderr, "Ambiguity mapping first=%llx decoded=%llx raw=%llx second=%llx result=%d\n",
                        (unsigned long long)first, (unsigned long long)decoded,
                        (unsigned long long)word, (unsigned long long)wantedMapping, kr);
                mach_vm_deallocate(mach_task_self(), first, 16384);
                return;
        }
        Section *b = sectPrepare((Page *)(uintptr_t)second, 1, 64, 1);
        unsigned ai = 0;
        for (; ai < a->qmCount; ++ai) {
                decoded = (uintptr_t)a->data + ai * 64;
                REQUIRE(foamBoxOfPointer(decoded, FOAM_BOX_MNODE, 5, &word) == FOAM_BOX_OK);
                if ((word & ~(uintptr_t)(PgSize-1)) == second &&
                    word >= (uintptr_t)b->data && word + 64 < second + PgSize) break;
        }
        CHECK("both interpretations lie in allocated data", ai < a->qmCount);
        if (ai < a->qmCount) {
                unsigned bi = (unsigned)((word - (uintptr_t)b->data) / 64);
                unsigned ac = ai ? 0 : 1, bc = bi ? 0 : 1;
                for (unsigned i : {ai, ac}) a->info[i] = QmInfoMake(QmBusyFirst, 30);
                for (unsigned i : {bi, bc}) b->info[i] = QmInfoMake(QmBusyFirst, 30);
                uintptr_t *pa = (uintptr_t *)decoded;
                uintptr_t *pb = (uintptr_t *)((char *)b->data + bi * 64);
                uintptr_t *ca = (uintptr_t *)((char *)a->data + ac * 64);
                uintptr_t *cb = (uintptr_t *)((char *)b->data + bc * 64);
                pa[0] = (uintptr_t)ca;
                FoamBoxWord childBox;
                REQUIRE(foamBoxOfPointer((uintptr_t)cb, FOAM_BOX_MNODE, 5, &childBox) == FOAM_BOX_OK);
                pb[0] = (uintptr_t)childBox;
                char *savedStart = heapStart, *savedEnd = heapEnd;
                PgInfo *savedMap = pgMap;
                Length savedSize = pgMapSize;
                heapStart = (char *)(uintptr_t)first;
                heapEnd = (char *)(uintptr_t)(second + PgSize);
                pgMapSize = ((uintptr_t)heapEnd - (uintptr_t)heapStart) >> LgPgSize;
                pgMap = (PgInfo *)calloc(pgMapSize, sizeof(PgInfo));
                REQUIRE(pgMap);
                pgMap[pgNo(a)] = PgBusyFirst;
                pgMap[pgNo(b)] = PgBusyFirst;
                int n = scan((uintptr_t)word);
                CHECK("ambiguous raw interpretation marked", marked(pb));
                CHECK("ambiguous decoded interpretation marked", marked(pa));
                CHECK("ambiguous raw descendants traced", marked(cb));
                CHECK("ambiguous decoded descendants traced", marked(ca));
                CHECK("each ambiguous reachable object counted once", n == 4);
#ifdef ALDOR_PGC_SHADOW
                pgc1StatsReset();pgc1Begin(NULL,0);pgc1.native=true;
                pgc1Capture((void **)&word,(void **)(&word+1),false);
                pgc1.native=false;pgc1Shadow();
                Pgc1Stats shadow;pgc1StatsGet(&shadow);
                CHECK("ambiguous shadow agrees with actual marks",!shadow.shadowMismatches && !shadow.shadowFailures && shadow.shadowCollections==1);
                CHECK("ambiguous shadow preserves decoded graph",shadow.live2Objects==2);
                CHECK("ambiguous raw interpretation has transitive retention",shadow.exclusiveObjects==2 && shadow.exclusiveBytes==128 && shadow.exclusiveDirectObjects==1 && shadow.exclusiveTransitiveObjects==1);
                CHECK("ambiguous root classifications are independent",shadow.bothValid==1 && shadow.bothDistinct==1 && shadow.boxBase==1 && shadow.ordinaryInterior==1);
                printf("SHADOW AMBIGUITY live1=%llu live2=%llu exclusive=%llu bytes=%llu\n",
                    (unsigned long long)shadow.live1Objects,(unsigned long long)shadow.live2Objects,
                    (unsigned long long)shadow.exclusiveObjects,(unsigned long long)shadow.exclusiveBytes);
#endif
                for(unsigned position=0;position<47;++position) {
                        for(unsigned i : {ai,ac}) a->info[i]=QmInfoMake(QmBusyFirst,30);
                        for(unsigned i : {bi,bc}) b->info[i]=QmInfoMake(QmBusyFirst,30);
                        uintptr_t roots[47]={};roots[position]=word;
                        stoGcWorkBegin();
                        n=stoGcMarkRange((void **)roots,(void **)(roots+47),0);
                        n+=stoGcWorkDrain();stoGcWorkActive=false;
                        CHECK("batch retains both ambiguous interpretations",
                              marked(pa) && marked(pb));
                        CHECK("batch traces both ambiguous descendant graphs",
                              marked(ca) && marked(cb));
                        CHECK("batch counts each ambiguous object once",n==4);
                }
                // PGC1 contract witness: one word is both a raw interior and
                // an encoding of a different object's non-base address.
                FoamBoxWord conflictWord;
                REQUIRE(foamBoxOfPointer(decoded + 8, FOAM_BOX_MNODE, 5,
                                         &conflictWord) == FOAM_BOX_OK);
                uintptr_t conflictBase = (uintptr_t)conflictWord & ~(uintptr_t)63;
                bool conflictInPage = conflictBase >= (uintptr_t)b->data &&
                        conflictBase + 64 <= (uintptr_t)second + PgSize;
                CHECK("PGC1 collision falls in same fixed section", conflictInPage);
                if (conflictInPage) {
                        unsigned qi = (unsigned)((conflictBase-(uintptr_t)b->data)/64);
                        b->info[qi] = QmInfoMake(QmBusyFirst, 30);
                        for (unsigned i=0;i<a->qmCount;++i) QmInfoClearMark(a->info[i]);
                        for (unsigned i=0;i<b->qmCount;++i) QmInfoClearMark(b->info[i]);
                        memset((void *)conflictBase, 0, 64);
                        uintptr_t recovered = 0;
                        REQUIRE(foamBoxGcReferent(conflictWord, &recovered));
                        REQUIRE(recovered == decoded + 8);
                        REQUIRE((uintptr_t)conflictWord == conflictBase + 47);
                        int marks = scan((uintptr_t)conflictWord);
                        printf("PGC1_COLLISION word=%llx raw_base=%llx raw_offset=%llu "
                               "decoded=%llx decoded_base=%llx decoded_offset=8 "
                               "raw_marked=%d decoded_owner_marked=%d mark_count=%d\n",
                               (unsigned long long)conflictWord,
                               (unsigned long long)conflictBase,
                               (unsigned long long)((uintptr_t)conflictWord-conflictBase),
                               (unsigned long long)recovered,
                               (unsigned long long)decoded,
                               marked((void *)conflictBase), marked((void *)decoded), marks);
                        CHECK("union retains raw collision despite rejected Box",marked((void *)conflictBase));
                        CHECK("decoded interior owner is not retained",!marked((void *)decoded));
#ifdef ALDOR_PGC_SHADOW
                        pgc1StatsReset();pgc1Begin(NULL,0);pgc1.native=true;
                        pgc1Capture((void **)&conflictWord,(void **)(&conflictWord+1),false);
                        pgc1.native=false;pgc1Shadow();pgc1StatsGet(&shadow);
                        CHECK("invalid decoded interpretation shadow agrees",!shadow.shadowMismatches && !shadow.shadowFailures && shadow.shadowCollections==1);
                        CHECK("invalid decoded interpretation retains ordinary object alone",shadow.live1Objects==1 && shadow.live2Objects==0 && shadow.exclusiveObjects==1 && shadow.exclusiveBytes==64);
                        CHECK("invalid tagged interpretation is distinguished from both-valid",shadow.taggedOrdinary==1 && !shadow.bothValid && !shadow.boxBase);
#endif
                }
                free(pgMap);
                heapStart = savedStart; heapEnd = savedEnd;
                pgMap = savedMap; pgMapSize = savedSize;
        }
        mach_vm_deallocate(mach_task_self(), first, 16384);
        mach_vm_deallocate(mach_task_self(), secondMapping, 16384);
#elif FOAM_BOX_REP == FOAM_BOX_NANBOX
        FoamBoxWord word;
        REQUIRE(foamBoxOfPointer((uintptr_t)objects[0], FOAM_BOX_MNODE, 5, &word) == FOAM_BOX_OK);
        CHECK("NanBox tag cannot itself be a supported ordinary address", !foamBoxPointerFits((uintptr_t)(word & ~UINT64_C(7))));
#endif
}

/* Pure range classification must remain conservative even at unsigned
 * encoding-wrap boundaries. No memory from these hypothetical ranges is read. */
static void classificationRanges(void)
{
        char *savedStart=heapStart, *savedEnd=heapEnd;
        const uintptr_t ranges[][2] = {
                {UINT64_C(0x1000),UINT64_C(0x2000)},
                {UINT64_C(0x100000000),UINT64_C(0x100100000)},
                {UINT64_C(0x100000000),UINT64_C(0x2000000000000000)},
                {UINT64_C(0x1000),UINT64_C(0x2000000000000001)},
                {UINT64_C(0x1ffffffffffff000),UINT64_C(0x2000000000000000)},
                {UINT64_C(0xe000000000001000),UINT64_C(0xe000000000002000)},
                {UINT64_C(0xffff000000001000),UINT64_C(0xffff000000002000)},
                {UINT64_C(0x100000000),UINT64_C(0x8000000000000000)}
        };
        for (const auto &range : ranges) {
                uintptr_t base=range[0], limit=range[1];
                heapStart=(char *)base;heapEnd=(char *)limit;
                stoGcCandidateRanges();
                CHECK("ordinary lower bound is conservative",stoGcCandidateBase<=base);
                const uintptr_t pointers[]={base,base+8,base+(limit-base)/2,limit-8};
                for (uintptr_t pointer : pointers) {
                        pointer &= ~(uintptr_t)7;
                        for (unsigned tag : {FOAM_BOX_MLEAF,FOAM_BOX_MNODE}) {
                                FoamBoxWord word;
                                if (foamBoxOfPointer(pointer,tag,7,&word)!=FOAM_BOX_OK) continue;
                                CHECK("Box lower bound is conservative",(uintptr_t)word>=stoGcCandidateBase);
                                if ((uintptr_t)word-base<limit-base)
                                        CHECK("overlapping image selects general scan",!stoGcRangesDisjoint);
                        }
                }
        }
        heapStart=savedStart;heapEnd=savedEnd;
        stoGcCandidateRanges();
}

/* Exact root bounds, every sixteen-word tail, and an independent reachability
 * oracle. Process-stack/global copies of graph pointers are never scanned. */
static void batchedBoundaries(uintptr_t *mixed)
{
        constexpr unsigned count=17;
        uintptr_t *graph[count];
        bool pointerBearing[count];
        int edges[count][8];
        memset(edges, -1, sizeof(edges));
        for(unsigned i=0;i<count-1;++i) {
                pointerBearing[i]=(i%4)!=0;
                graph[i]=(uintptr_t *)object(pointerBearing[i]?30:31,64);
        }
        graph[count-1]=mixed;pointerBearing[count-1]=true;
        uintptr_t saved=mixed[777];
        memset(mixed,0,8192);
        for(unsigned i=0;i<count-1;++i) {
                graph[i][7]=0x12345678;
                for(unsigned j=0;j<4;++j) {
                        if ((i+j)%5==0) continue;
                        unsigned target=(i*5+j*3+1)%count;
                        edges[i][j]=(int)target;
                        if ((i+j)%3==0) {
                                unsigned offset=8*((i+j)%8);
                                graph[i][j]=(uintptr_t)graph[target]+offset;
                                if (offset) edges[i][j]=-1; // Recursive references must be bases.
                        }
                        else {
                                FoamBoxWord value;
                                REQUIRE(foamBoxOfPointer((uintptr_t)graph[target],
                                        (i+j)%2?FOAM_BOX_MLEAF:FOAM_BOX_MNODE,
                                        (i+j)%8,&value)==FOAM_BOX_OK);
                                graph[i][j]=value;
                        }
                }
        }
        edges[count-1][0]=1;
        FoamBoxWord nested;
        REQUIRE(foamBoxOfPointer((uintptr_t)graph[1],FOAM_BOX_MNODE,5,&nested)==FOAM_BOX_OK);
        mixed[777]=nested;
        unsigned long long digest=1469598103934665603ULL;
        long page=sysconf(_SC_PAGESIZE);REQUIRE(page>0);
        void *mapping=mmap(NULL,2*(size_t)page,PROT_READ|PROT_WRITE,
                           MAP_PRIVATE|MAP_ANON,-1,0);
        REQUIRE(mapping!=MAP_FAILED);
        REQUIRE(mprotect((char *)mapping+page,(size_t)page,PROT_NONE)==0);
        for(unsigned pattern=0;pattern<3;++pattern) for(unsigned length=0;length<48;++length) {
                uintptr_t *roots=(uintptr_t *)((char *)mapping+page-length*sizeof(uintptr_t));
                unsigned expected=0;
                for(unsigned i=0;i<length;++i) {
                        unsigned target=(i*7+length+pattern)%count;
                        if ((i+pattern)%5==0) roots[i]=0;
                        else if ((i+pattern)%5==4) roots[i]=UINT64_C(0xfedcba9876543210)^i;
                        else {
                                expected|=1u<<target;
                                if ((i+pattern)%5==1) roots[i]=(uintptr_t)graph[target]+1+8*(i%8);
                                else {
                                        FoamBoxWord value;
                                        REQUIRE(foamBoxOfPointer((uintptr_t)graph[target],
                                                (i+pattern)%5==2?FOAM_BOX_MLEAF:FOAM_BOX_MNODE,
                                                (i+pattern)%8,&value)==FOAM_BOX_OK);
                                        roots[i]=value;
                                }
                        }
                }
                unsigned previous;
                do {
                        previous=expected;
                        for(unsigned i=0;i<count;++i) if((expected&(1u<<i)) && pointerBearing[i])
                                for(int edge:edges[i]) if(edge>=0) expected|=1u<<edge;
                } while(expected!=previous);
                clearMarks();stoGcWorkBegin();
                int n=stoGcMarkRange((void **)roots,(void **)(roots+length),0);
                n+=stoGcWorkDrain();stoGcWorkActive=false;
                unsigned actual=0;
                for(unsigned i=0;i<count;++i) if(marked(graph[i]))actual|=1u<<i;
                CHECK("batched/scalar reachability equals independent graph oracle",actual==expected);
                CHECK("batched/scalar mark count equals reachable object count",n==__builtin_popcount(expected));
                for(unsigned i=0;i<count-1;++i)
                        CHECK("tracing preserves graph payload contents",graph[i][7]==0x12345678);
                digest^=((unsigned long long)actual<<32) ^ (unsigned)n ^ ((unsigned long long)length<<16) ^ pattern;
                digest*=1099511628211ULL;
        }
        /* Weak exclusions split an input at and across batch boundaries. */
        uintptr_t *weakTarget=(uintptr_t *)object(31,64);
        uintptr_t *ignoredTail=(uintptr_t *)object(31,64);
        /* An incomplete trailing word is not a root. Also exercise scalar
         * entries with one/two complete words plus one through seven bytes. */
        for(unsigned length : {1u,2u,8u,15u,16u,17u,31u})
                for(unsigned bytes=0;bytes<sizeof(uintptr_t);++bytes) {
                        uintptr_t *roots=(uintptr_t *)((char *)mapping+page-
                                                       (length+1)*sizeof(uintptr_t));
                        memset(roots,0,(length+1)*sizeof(uintptr_t));
                        FoamBoxWord keep,ignore;
                        REQUIRE(foamBoxOfPointer((uintptr_t)weakTarget,FOAM_BOX_MLEAF,4,&keep)==FOAM_BOX_OK);
                        REQUIRE(foamBoxOfPointer((uintptr_t)ignoredTail,FOAM_BOX_MLEAF,4,&ignore)==FOAM_BOX_OK);
                        roots[0]=keep;roots[length]=ignore;
                        clearMarks();stoGcWorkBegin();
                        int n=stoGcMarkRange((void **)roots,
                                (void **)((char *)roots+length*sizeof(uintptr_t)+bytes),0);
                        n+=stoGcWorkDrain();stoGcWorkActive=false;
                        CHECK("partial byte tail preserves complete-word roots",marked(weakTarget) && n==1);
                        CHECK("partial byte tail is never read as a root",!marked(ignoredTail));
                }
        for(unsigned position : {0u,1u,15u,16u,17u,31u,46u}) {
                uintptr_t roots[47]={};FoamBoxWord value;
                REQUIRE(foamBoxOfPointer((uintptr_t)weakTarget,FOAM_BOX_MLEAF,4,&value)==FOAM_BOX_OK);
                roots[position]=value;
                MemRegion *savedWeak=weakRegions;
                stoWeakRegion(roots+position,roots+position+1,NULL,NULL);
                clearMarks();stoGcWorkBegin();
                int n=stoGcMarkRangeOuter((void **)roots,(void **)(roots+47),0);
                n+=stoGcWorkDrain();stoGcWorkActive=false;
                CHECK("weak-only Box word excluded across batch boundaries",!marked(weakTarget) && n==0);
                weakRegions=savedWeak;
        }
        REQUIRE(munmap(mapping,2*(size_t)page)==0);
        memset(mixed,0,8192);mixed[777]=saved;
        printf("BATCH GRAPH DIGEST %016llx\n",digest);
}

/* Guarded prefixes may discard only a proven noncandidate. In particular,
 * a Box before an ordinary pointer must retain BOTH destinations. */
static void guardedPrefixes(void)
{
        uintptr_t *a=(uintptr_t *)object(30,64);
        uintptr_t *b=(uintptr_t *)object(30,64);
        uintptr_t ba=box(a,FOAM_BOX_MNODE,5);
        for(unsigned length : {2u,3u,15u,16u,17u,31u,32u,47u}) {
                unsigned positions[3]={0,length/2,length-2};
                for(unsigned j=0;j<3;++j) {
                        unsigned at=positions[j];
                        if(at+1>=length || (j && at==positions[0]) ||
                           (j==2 && at==positions[1])) continue;
                        for(unsigned mode=0;mode<6;++mode) {
                                uintptr_t roots[47]={};
                                roots[at]=mode==1 || mode==4 ? ba : 17;
                                roots[at+1]=mode==1 ? (uintptr_t)b+1 :
                                        mode==2 ? ba : mode==3 ? (uintptr_t)a+1 :
                                        mode==5 ? (uintptr_t)sectFor(a) : (uintptr_t)a+1;
                                clearMarks();stoGcWorkBegin();
                                int n=stoGcMarkRange((void **)roots,(void **)(roots+length),0);
                                n+=stoGcWorkDrain();stoGcWorkActive=false;
                                CHECK("prefix preserves first Box and subsequent raw/interior root",marked(a)==(mode!=5));
                                CHECK("prefix preserves separate second destination",marked(b)==(mode==1));
                                CHECK("prefix mark count distinguishes skipped and duplicate roots",n==(mode==5?0:mode==1?2:1));
                        }
                }
        }
}

static void scannerContracts(void)
{
        uintptr_t *owner=(uintptr_t *)object(30,64);
        uintptr_t *parent=(uintptr_t *)object(30,64);
        uintptr_t *large=(uintptr_t *)object(30,8192);
        for (unsigned offset=0;offset<=64;++offset) {
                clearMarks();scan((uintptr_t)owner+offset);
                CHECK("native ordinary base/interior/endpoint",marked(owner));
                clearMarks();parent[0]=(uintptr_t)owner+offset;scan(box(parent,FOAM_BOX_MNODE,0));
                CHECK("recursive ordinary base only",marked(owner)==(offset==0));
        }
        for(unsigned tag : {FOAM_BOX_MLEAF,FOAM_BOX_MNODE})
                for(unsigned offset : {0u,8u,64u}) {
                        clearMarks();scan(box((char *)owner+offset,tag,0));
                        CHECK("native decoded Box base only",marked(owner)==(offset==0));
                        clearMarks();parent[0]=box((char *)owner+offset,tag,0);scan(box(parent,FOAM_BOX_MNODE,0));
                        CHECK("recursive decoded Box base only",marked(owner)==(offset==0));
                }
        clearMarks();scan((uintptr_t)owner-1);
        CHECK("preceding address does not mark following allocation",!marked(owner));
        clearMarks();scan((uintptr_t)large+__stoSize(large));
        CHECK("mixed allocated application endpoint",marked(large));
        clearMarks();scan((uintptr_t)large-MxMemHeadSize);
        CHECK("mixed allocator header excluded",!marked(large));
        clearMarks();scan(box(large,FOAM_BOX_MNODE,0));
        CHECK("mixed direct application base",marked(large));
        uintptr_t *pair[8];
        for(unsigned i=0;i<8;++i)pair[i]=(uintptr_t *)object(31,64);
        bool adjacent=false;
        for(unsigned i=0;i<8;++i)for(unsigned j=0;j<8;++j)
                if((uintptr_t)pair[i]+64==(uintptr_t)pair[j]) {
                        adjacent=true;clearMarks();scan((uintptr_t)pair[j]);
                        CHECK("adjacent ordinary endpoint and base both retained",marked(pair[i])&&marked(pair[j]));
                }
        CHECK("adjacency fixture found",adjacent);
        uintptr_t *freed=(uintptr_t *)object(31,64);--objectCount;
        __stoFree(freed);clearMarks();scan((uintptr_t)freed);
        CHECK("freed allocation never marked",!marked(freed));
        clearMarks();scan(box(freed,FOAM_BOX_MNODE,0));
        CHECK("freed encoded base never marked",!marked(freed));
        parent[0]=0;
}

int main(void)
{
        classificationRanges();
        stoCtl(StoCtl_GcLevel, StoCtl_GcLevel_Demand);
        stoRegister(30, true);
        stoRegister(31, false);
        uintptr_t *node=(uintptr_t *)object(30,64);
        uintptr_t *child=(uintptr_t *)object(30,64);
        uintptr_t *leaf=(uintptr_t *)object(31,64);
        uintptr_t *mixed=(uintptr_t *)object(30,8192);
        for (unsigned offset=0;offset<64;++offset) {
                clearMarks();scan((uintptr_t)node+offset);
                CHECK("ordinary interior retained",marked(node));
                CHECK("unreached allocation unmarked",!marked(child));
        }
        for(unsigned tag=FOAM_BOX_MLEAF;tag<=FOAM_BOX_MNODE;++tag)
                for(unsigned code=0;code<8;++code) {
                        clearMarks();scan(box(node,tag,code));
                        CHECK("managed tag/code target retained",marked(node));
                        CHECK("unrelated target not retained",!marked(child));
                }
        node[0]=box(child,FOAM_BOX_MNODE,5);
        clearMarks();scan((uintptr_t)node);
        CHECK("ordinary parent retained",marked(node));
        CHECK("heap-field-only Box child retained",marked(child));
        node[0]=0;
        node[1]=box(child,FOAM_BOX_MLEAF,4);
        clearMarks();scan(box(node,FOAM_BOX_MNODE,5));
        CHECK("Box parent retained",marked(node));
        CHECK("nested Box target retained",marked(child));
        node[1]=0;
        leaf[0]=box(child,FOAM_BOX_MNODE,5);
        clearMarks();scan(box(leaf,FOAM_BOX_MLEAF,2));
        CHECK("pointer-free target retained",marked(leaf));
        CHECK("pointer-free payload not traced",!marked(child));
        mixed[777]=box(child,FOAM_BOX_MNODE,5);
        clearMarks();scan(box(mixed+512,FOAM_BOX_MNODE,5));
        CHECK("decoded mixed interior rejected",!marked(mixed));
        CHECK("rejected decoded interior does not trace contents",!marked(child));
        clearMarks();scan(box(mixed,FOAM_BOX_MNODE,5));
        CHECK("mixed application base retained",marked(mixed));
        CHECK("mixed application contents traced",marked(child));
        clearMarks();scan((uintptr_t)sectFor(node));
        CHECK("section header rejected",!marked(node));
        clearMarks();scan(box((void *)0x1000,FOAM_BOX_MNODE,0));
        CHECK("out of heap decoded address rejected",!marked(node)&&!marked(child));
        clearMarks();scan(box(node,FOAM_BOX_RPTR,0));
        CHECK("RPtr not decoded as managed",!marked(node));
        clearMarks();CHECK("first duplicate marked",scan(box(node,FOAM_BOX_MNODE,5))==1);
        CHECK("already marked target not traced again",scan(box(node,FOAM_BOX_MNODE,5))==0);
        batchedBoundaries(mixed);
        guardedPrefixes();
        ambiguity();
        scannerContracts();
        printf("BOX SCANNER PASS %u FAIL %u\n",passed,failed);
        return failed!=0;
}
