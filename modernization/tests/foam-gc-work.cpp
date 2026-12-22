/* B41.7b: actual mark/sweep with only explicit roots. A chain with a second
 * pointer in every node requires two pending words per level of DFS. */
#include "axlgen.h"
#include "opsys.h"
#ifdef ENV_CYGWIN
#include <windows.h>
#else
#include <sys/mman.h>
#endif
#include <errno.h>
#include <time.h>
#include <sys/resource.h>
static struct osMemMap **workMemMap(int);
#define osMemMap(mask) workMemMap(mask)
#ifdef ENV_CYGWIN
static void *workMap(void *,size_t,DWORD,DWORD);
#define VirtualAlloc(a,n,t,p) workMap(a,n,t,p)
#else
static void *workMap(void *,size_t,int,int,int,off_t);
#define mmap(a,n,p,f,d,o) workMap(a,n,p,f,d,o)
#endif
#include "store.cpp"
#ifdef ENV_CYGWIN
#undef VirtualAlloc
#else
#undef mmap
#endif
#undef osMemMap
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned passed,failed;
static bool failWorkspace;
static size_t denied;
static bool failOnce;
static size_t mapsAllowed;
static unsigned weakOne,weakDone;
static void weakCollected(void **) {++weakOne;}
static void weakCompleted(void) {++weakDone;}
static uintptr_t roots[2];
static struct osMemMap regions[2];
static struct osMemMap *maps[]={regions,regions+1};
static struct osMemMap **workMemMap(int)
{
        regions[0].use=OSMEM_IDATA;regions[0].lo=roots;
        regions[0].hi=roots+2;regions[1].use=OSMEM_END;
        return maps;
}
#ifdef ENV_CYGWIN
static void *workMap(void *a,size_t n,DWORD t,DWORD p)
#else
static void *workMap(void *a,size_t n,int p,int f,int d,off_t o)
#endif
{
        if(failWorkspace && !mapsAllowed) {
                ++denied;if(failOnce)failWorkspace=false;
#ifdef ENV_CYGWIN
                SetLastError(ERROR_NOT_ENOUGH_MEMORY);
                return NULL;
#else
                errno=ENOMEM;return MAP_FAILED;
#endif
        }
        if(failWorkspace && mapsAllowed)--mapsAllowed;
#ifdef ENV_CYGWIN
        return VirtualAlloc(a,n,t,p);
#else
        return mmap(a,n,p,f,d,o);
#endif
}

#define CHECK(name,expression) do {if(expression) ++passed;else {++failed;fprintf(stderr,"FAIL %s\n",name);}}while(0)

#ifdef GC_WORK_TEST_SEGMENTS
static void atomicBoundary(void)
{
        uintptr_t *orphan=(uintptr_t *)__stoAlloc(31,sizeof(uintptr_t));
        *orphan=0x517a;
        alignas(8) uintptr_t empty=0;
        stoGcWorkBegin();
        stoGcWorkArea[StoGcWorkWordCount-1]=(uintptr_t)orphan;
        int n=stoGcMarkRangeOuter((void **)stoGcWorkArea,
                (void **)(stoGcWorkArea+StoGcWorkWordCount),1);
        Section *section=sectFor(orphan);
        CHECK("unused fast workspace is not a root",n==0 &&
                !QmInfoMark(section->info[qmNo(orphan,section)]));
        bool okay=true;
        for(size_t i=0;i<StoGcWorkWordCount-1;++i)
                okay=stoGcWorkPushObject(NULL) && okay;
        CHECK("one free word before range",okay && stoGcWorkTop==StoGcWorkWordCount-1);
        errno=E2BIG;
        CHECK("two-word push spills atomically",stoGcWorkPushRange(&empty,&empty+1) && stoGcWorkTop==2);
        CHECK("successful VM growth preserves errno",errno==E2BIG);
        CHECK("one segment for boundary push",stoGcWorkStats.segmentAllocations==1);
        auto segment=stoGcWorkAllocated;
        segment->words[StoGcWorkWordCount-1]=(uintptr_t)orphan;
        n=stoGcMarkRangeOuter((void **)segment,
                (void **)((char *)segment+segment->mappedBytes),1);
        section=sectFor(orphan);
        CHECK("active workspace is not a root",n==0 && !QmInfoMark(section->info[qmNo(orphan,section)]));
        // Consume the known empty front item, then stop at the restore boundary.
        stoGcWorkTop-=2;++stoGcWorkStats.rangePops;
        CHECK("restore complete item suffix",stoGcWorkRestore());
        CHECK("refill leaves headroom",stoGcWorkTop<=StoGcWorkWordCount/2+1);
        CHECK("partial segment remains pending",stoGcWorkSegments==segment &&
                segment->used+stoGcWorkTop==StoGcWorkWordCount-1);
        while(stoGcWorkSegments) {
                // All remaining entries in this fixture are null OBJECTs.
                stoGcWorkStats.objectPops+=stoGcWorkTop;stoGcWorkTop=0;
                CHECK("restore next complete suffix",stoGcWorkRestore());
        }
        CHECK("empty segment cached within collection",stoGcWorkSpare==segment);
        n+=stoGcMarkRangeOuter((void **)segment,
                (void **)((char *)segment+segment->mappedBytes),1);
        CHECK("idle workspace is not a root",n==0 && !QmInfoMark(section->info[qmNo(orphan,section)]));
        n+=stoGcWorkDrain();stoGcWorkActive=false;
        CHECK("both item tags drain exactly",n==0 && stoGcWorkStats.objectPushes==stoGcWorkStats.objectPops &&
                stoGcWorkStats.rangePushes==stoGcWorkStats.rangePops);
        CHECK("exact peak across partial segment",stoGcWorkStats.peakWords==StoGcWorkWordCount+1);
        CHECK("all mappings released",!stoGcWorkAllocated && !stoGcWorkSpare &&
                !stoGcWorkSegments && !stoGcWorkStats.liveSegmentBytes);
        stoGc();CHECK("stale workspace cannot retain orphan",stoPointerToPcStart(orphan)==NULL);

        stoGcWorkBegin();
        okay=true;
        for(size_t i=0;i<StoGcWorkWordCount/3;++i) {
                okay=stoGcWorkPushRange(&empty,&empty+1) && okay;
                okay=stoGcWorkPushObject(NULL) && okay;
        }
        CHECK("mixed item pattern fits",okay);
        while(stoGcWorkTop<StoGcWorkWordCount)stoGcWorkPushObject(NULL);
        CHECK("object push spills full area",stoGcWorkPushObject(NULL) && stoGcWorkTop==1);
        --stoGcWorkTop;++stoGcWorkStats.objectPops;
        CHECK("mixed suffix restored",stoGcWorkRestore());
        CHECK("two-word item never split at half",stoGcWorkTop>=StoGcWorkWordCount/2 &&
                stoGcWorkTop<=StoGcWorkWordCount/2+1);
        errno=E2BIG;n=stoGcWorkDrain();stoGcWorkActive=false;
        CHECK("VM release preserves errno",errno==E2BIG);
        CHECK("mixed suffix drains without loss",n==0 &&
                stoGcWorkStats.objectPushes==stoGcWorkStats.objectPops &&
                stoGcWorkStats.rangePushes==stoGcWorkStats.rangePops);

        uintptr_t *child=(uintptr_t *)__stoAlloc(31,sizeof(uintptr_t));*child=0x12ab;
        uintptr_t *parent=(uintptr_t *)__stoAlloc(30,2*sizeof(uintptr_t));
        parent[0]=(uintptr_t)child;parent[1]=0;
        section=sectFor(parent);QmInfoSetMark(section->info[qmNo(parent,section)]);
        stoGcWorkBegin();
        for(size_t i=0;i<StoGcWorkWordCount;++i)stoGcWorkPushObject(NULL);
        CHECK("real marked object spills",stoGcWorkPushObject(parent));
        n=stoGcWorkDrain();stoGcWorkActive=false;
        section=sectFor(child);
        CHECK("restored OBJECT traces its child",n==1 && QmInfoMark(section->info[qmNo(child,section)]) && *child==0x12ab);
        stoGc();stoGc();
        CHECK("manually traced child eventually reclaimed",stoPointerToPcStart(child)==NULL);

        stoGcWorkBegin();
        for(size_t i=0;i<StoGcWorkWordCount;++i)stoGcWorkPushObject(NULL);
        failWorkspace=true;errno=E2BIG;
#ifdef ENV_CYGWIN
        SetLastError(ERROR_INVALID_PARAMETER);
#endif
        CHECK("failed growth preserves pending area",!stoGcWorkPushObject(NULL) && stoGcWorkTop==StoGcWorkWordCount);
#ifdef ENV_CYGWIN
        CHECK("failed VM growth preserves last error",GetLastError()==ERROR_INVALID_PARAMETER);
#endif
        CHECK("failed VM growth preserves errno",errno==E2BIG);
        failWorkspace=false;stoGcWorkDrain();stoGcWorkActive=false;
}
#endif

int main(int argc,char **argv)
{
        size_t depth=argc>1?strtoul(argv[1],NULL,10):1024;
        const char *mode=argc>2?argv[2]:"raw";
        bool oom=!strcmp(mode,"fail") || !strcmp(mode,"once") || !strcmp(mode,"late");
        failOnce=!strcmp(mode,"once");
        mapsAllowed=!strcmp(mode,"late")?1:0;
        bool reversed=!strcmp(mode,"reverse"),boxed=strstr(mode,"box")!=NULL;
        bool cyclic=!strcmp(mode,"cycle") || !strcmp(mode,"cycle-box");
        size_t rounds=argc>3?strtoul(argv[3],NULL,10):1;
        if(!rounds || rounds>10000)return 2;
        if(!depth || depth>1000000)return 2;
        stoCtl(StoCtl_GcLevel,StoCtl_GcLevel_Demand);
        stoRegister(30,true);stoRegister(31,false);
        stoRootRegion(roots,roots+2);
#ifdef GC_WORK_TEST_SEGMENTS
        if(!strcmp(mode,"atomic")) {
                atomicBoundary();printf("GC WORK PASS %u FAIL %u\n",passed,failed);return failed?1:0;
        }
#endif
        uintptr_t *leaf=(uintptr_t *)__stoAlloc(31,sizeof(uintptr_t));*leaf=0x5a17;
        const size_t branches=4096;
        uintptr_t *fringe=NULL;
        if(!strcmp(mode,"fringe")) {
                fringe=(uintptr_t *)__stoAlloc(30,branches*sizeof(uintptr_t));
                for(size_t i=0;i<branches;++i) {
                        uintptr_t *child=(uintptr_t *)__stoAlloc(30,2*sizeof(uintptr_t));
                        uintptr_t *grandchild=(uintptr_t *)__stoAlloc(30,2*sizeof(uintptr_t));
                        grandchild[0]=grandchild[1]=0;
                        child[0]=(uintptr_t)grandchild;child[1]=(uintptr_t)leaf;
                        fringe[i]=(uintptr_t)child;
                }
        }
        uintptr_t *head=fringe,*tail=NULL;
        for(size_t i=0;i<depth;++i) {
                uintptr_t *p=(uintptr_t *)__stoAlloc(30,2*sizeof(uintptr_t));
                uintptr_t child=(uintptr_t)head;
                if(boxed && head) {
                        FoamBoxWord value;
                        if(foamBoxOfPointer(child,FOAM_BOX_MNODE,5,&value)!=FOAM_BOX_OK)return 3;
                        child=value;
                }
                p[reversed?1:0]=child;p[reversed?0:1]=(uintptr_t)leaf;
                if(!tail)tail=p;
                head=p;
        }
        if(cyclic) {
                uintptr_t child=(uintptr_t)head;
                if(boxed) {
                        FoamBoxWord value;
                        if(foamBoxOfPointer(child,FOAM_BOX_MNODE,5,&value)!=FOAM_BOX_OK)return 3;
                        child=value;
                }
                tail[0]=child;
        }
        FoamBoxWord rootBox;
        if(foamBoxOfPointer((uintptr_t)head,FOAM_BOX_MNODE,5,&rootBox)!=FOAM_BOX_OK)return 3;
        roots[0]=(uintptr_t)rootBox; // Persistent storage retains a base reference.
        roots[1]=(uintptr_t)head;
        stoWeakRegion(roots+1,roots+2,weakCollected,weakCompleted);
        if(!strcmp(mode,"auto")) {
                stoCtl(StoCtl_GcLevel,StoCtl_GcLevel_Automatic);
                for(size_t i=0;i<depth;++i)(void)__stoAlloc(31,256);
        }
        if(!strcmp(mode,"never")) {
                stoCtl(StoCtl_GcLevel,StoCtl_GcLevel_Never);stoGc();
                CHECK("disabled collection preserves object",head && head[1]==(uintptr_t)leaf);
                CHECK("disabled collection allocates no workspace",denied==0 && stoGcWorkStats.rangePushes==0);
                printf("GC WORK PASS %u FAIL %u\n",passed,failed);return failed?1:0;
        }
        size_t maps=0,bytes=0,peak=0;
        struct rusage cpuStart,cpuEnd;
        getrusage(RUSAGE_SELF,&cpuStart);
        clock_t start=clock();
        for(size_t i=0;i<rounds;++i) {
                failWorkspace=oom;stoGc();failWorkspace=false;

        }
        double seconds=(double)(clock()-start)/CLOCKS_PER_SEC;
        getrusage(RUSAGE_SELF,&cpuEnd);
        double userSeconds=(cpuEnd.ru_utime.tv_sec-cpuStart.ru_utime.tv_sec)+
                (cpuEnd.ru_utime.tv_usec-cpuStart.ru_utime.tv_usec)*1e-6;
        double systemSeconds=(cpuEnd.ru_stime.tv_sec-cpuStart.ru_stime.tv_sec)+
                (cpuEnd.ru_stime.tv_usec-cpuStart.ru_stime.tv_usec)*1e-6;
#ifdef GC_WORK_TEST_SEGMENTS
        maps=stoGcWorkStats.segmentAllocations;bytes=stoGcWorkStats.segmentBytes;
        peak=stoGcWorkStats.peakSegmentBytes;
#endif
        size_t count=0;
        uintptr_t *cursor=head;
        for(;cursor && count<depth;) {
                uintptr_t *p=cursor;
                if(stoPointerToPcStart(p)!=p || p[reversed?0:1]!=(uintptr_t)leaf)break;
                uintptr_t next=p[reversed?1:0];
                if(boxed && next) {
                        uintptr_t raw;if(!foamBoxGcReferent(next,&raw))break;next=raw;
                }
                ++count;cursor=(uintptr_t *)next;
        }
        CHECK("complete graph survives",count==depth);
        CHECK("graph termination preserved",cursor==(cyclic?head:fringe));
        CHECK("leaf survives",stoPointerToPcStart(leaf)==leaf && *leaf==0x5a17);
        if(fringe) {
                // Mixed allocations normalize to their quantum/header, not payload.
                bool intact=stoPointerToPcStart(fringe)!=NULL;
                for(size_t i=0;i<branches;++i) {
                        uintptr_t *child=(uintptr_t *)fringe[i];
                        uintptr_t *grandchild=(uintptr_t *)child[0];
                        intact=intact && stoPointerToPcStart(child)==child &&
                                stoPointerToPcStart(grandchild)==grandchild &&
                                child[1]==(uintptr_t)leaf && !grandchild[0] && !grandchild[1];
                }
                CHECK("near-capacity fringe survives",intact);
        }
        CHECK("work drains completely",stoGcWorkTop==0);
        CHECK("balanced ranges",stoGcWorkStats.rangePushes==stoGcWorkStats.rangePops);
#ifdef GC_WORK_TEST_SEGMENTS
        CHECK("VM storage fully released",!stoGcWorkSegments && !stoGcWorkAllocated &&
                !stoGcWorkSpare && !stoGcWorkStats.liveSegmentBytes);
        CHECK("VM allocations bounded by peak demand",stoGcWorkStats.segmentAllocations <=
                stoGcWorkStats.peakWords/(StoGcWorkWordCount-1)+1);
        CHECK("refills amortized by processed work",stoGcWorkStats.segmentRestores <=
                4*(stoGcWorkStats.objectPops+2*stoGcWorkStats.rangePops)/StoGcWorkWordCount+2);
#endif
        if(!oom) CHECK("available workspace avoids full rescans",stoGcWorkStats.restartPasses==0);
        else {
                CHECK("failure exercised",denied>0);
                CHECK("failed workspace retains rescan backstop",stoGcWorkStats.restartPasses>0);
        }
        printf("WORK capacity=%zu depth=%zu peak=%zu restart=%zu rescanned=%zu denied=%zu\n",
                (size_t)StoGcWorkBytes,depth,stoGcWorkStats.peakWords,stoGcWorkStats.restartPasses,
                stoGcWorkStats.restartObjects,denied);
        printf("WORKCPU rounds=%zu seconds=%.9f maps_last=%zu bytes_last=%zu workspace_peak_last=%zu\n",rounds,seconds,maps,bytes,peak);
        printf("WORKRUSAGE user=%.9f system=%.9f total=%.9f\n",
                userSeconds,systemSeconds,userSeconds+systemSeconds);
        roots[0]=0;stoGc();
        CHECK("weak finalization retained",roots[1]==0 && weakOne==1 && weakDone>=2);
        CHECK("stale work never roots a dead graph",stoPointerToPcStart(head)==NULL);
        CHECK("dead leaf reclaimed",stoPointerToPcStart(leaf)==NULL);
        if(fringe) CHECK("dead fringe reclaimed",stoPointerToPcStart(fringe)==NULL);
        printf("GC WORK PASS %u FAIL %u\n",passed,failed);return failed?1:0;
}
