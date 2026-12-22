/* Included only in a private observed Store copy, after MemRegion declarations.
 * The parent collector never uses shadow marks. Analysis runs after real marking
 * in a fork child: its inventory/bitmaps cannot mutate the parent's heap or leave
 * new object-address aliases in the parent's native stack or malloc storage.
 * No user tracer is reexecuted. Its actual reported edges are recorded instead.
 */
#define PGC1_ROOT_LIMIT 65536
#define PGC1_EDGE_LIMIT 65536
struct Pgc1Root { uintptr_t word; unsigned char native, bases; };
struct Pgc1Edge { uintptr_t owner, target; };
struct Pgc1Private {
    Pgc1Stats stats;
    Pgc1Root roots[PGC1_ROOT_LIMIT];
    Pgc1Edge edges[PGC1_EDGE_LIMIT];
    size_t rootCount, edgeCount;
    uintptr_t tracer;
    uintptr_t registerBase, registerEnd;
    ULong allocatedStart;
    bool native, overflow;
    clock_t started, rootDone, markDone, sweepDone;
};
static Pgc1Private pgc1;

void pgc1StatsReset(void)
{
    memset(&pgc1.stats, 0, sizeof(pgc1.stats));
    pgc1.allocatedStart = stoBytesAlloc;
}
void pgc1StatsGet(Pgc1Stats *out)
{
    *out = pgc1.stats;
    out->allocatedBytes = stoBytesAlloc - pgc1.allocatedStart;
}
static double pgc1Seconds(clock_t a, clock_t z)
{ return (double)(z-a)/CLOCKS_PER_SEC; }

/* Independently written encoding arithmetic; no production recognition or
 * mark-state helper is called by the private oracle. */
static bool pgc1Decoded(uintptr_t w, uintptr_t *p)
{
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
    if ((w & 6) != 6) return false;
    uintptr_t sign = UINT64_C(1)<<57;
    *p = (((w>>6)^sign)-sign)<<3;
#else
    if ((w>>49) != UINT64_C(0x3fff)) return false;
    uintptr_t bits = w & UINT64_C(0x0000fffffffffff8);
    uintptr_t sign = UINT64_C(1)<<47;
    *p = (bits^sign)-sign;
#endif
    return true;
}
static void pgc1Capture(void **lo, void **hi, bool bases)
{
#ifdef ALDOR_PGC_SHADOW
    uintptr_t heap = (uintptr_t)heapStart, span = (uintptr_t)heapEnd-heap;
    for (uintptr_t a=(uintptr_t)lo,z=(uintptr_t)hi;
         a<z && z-a>=sizeof(void *);a+=cportAlignof(void *)) {
        uintptr_t w;
        memcpy(&w,(void *)a,sizeof(w));
        bool registers=pgc1.native && a>=pgc1.registerBase && a<pgc1.registerEnd;
        bool stack=pgc1.native && !registers;
        if (registers) ++pgc1.stats.registerWords;
        else if (stack) ++pgc1.stats.nativeWords;
        else ++pgc1.stats.persistentWords;
        /* Copy original words, without materializing decoded object addresses
         * in the parent. This is only an unsigned encoding-image prefilter;
         * all allocation validation occurs independently in the fork child. */
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        bool possibleBox=(w&6)==6;
        if ((heap>>61)==((uintptr_t)heapEnd>>61))
            possibleBox=possibleBox && w-(heap<<3)<(span<<3);
#else
        bool possibleBox=(w>>49)==UINT64_C(0x3fff);
#endif
        if (w-heap>span && !possibleBox) continue;
        if (pgc1.rootCount==PGC1_ROOT_LIMIT) {pgc1.overflow=true;continue;}
        pgc1.roots[pgc1.rootCount++]={w,(unsigned char)stack,(unsigned char)bases};
    }
#endif
}
static void pgc1Edge(uintptr_t target)
{
#ifdef ALDOR_PGC_SHADOW
    if (!pgc1.tracer) return;
    if (pgc1.edgeCount==PGC1_EDGE_LIMIT) {pgc1.overflow=true;return;}
    pgc1.edges[pgc1.edgeCount++]={pgc1.tracer,target};
#endif
}
static void pgc1Begin(void *registers,size_t bytes)
{
    pgc1.rootCount=pgc1.edgeCount=0;
    pgc1.native=pgc1.overflow=false;pgc1.tracer=0;
    pgc1.registerBase=(uintptr_t)registers;
    pgc1.registerEnd=pgc1.registerBase+bytes;
    ++pgc1.stats.collections;
    ULong used=stoBytesAlloc-stoBytesFree-stoBytesGc;
    if (used>pgc1.stats.sampledPeakManaged) pgc1.stats.sampledPeakManaged=used;
    pgc1.started=clock();
}
struct Pgc1Object {
    uintptr_t base,end;
    size_t accounted;
    unsigned char scalar,special,actual,marks,seeds;
};
static size_t pgc1Inventory(Pgc1Object *objects)
{
    size_t count=0;
    for (Length page=0;page<pgMapSize;) {
        if (pgMap[page]!=PgBusyFirst) {++page;continue;}
        Section *s=sectAt(page);
        for (Length q=0;q<s->qmCount;) {
            QmInfo info=s->info[q];
            uintptr_t first=(uintptr_t)s->data+q*s->qmSize;
            size_t bytes=s->qmSize,step=1;
            if (!s->isFixed) {
                MxMem *pc=(MxMem *)first;
                bytes=pc->nbytesThis;
                step=bytes/s->qmSize;
                if (!step || step>s->qmCount-q) _exit(82);
            }
            if (QmInfoKind(info)==QmBusyFirst) {
                unsigned char special=0;
#if STO_USER_CAN_TRACE
                special=!!(QmAldorTraced(info)||QmCTraced(info));
#endif
                if (objects) objects[count]={first+(s->isFixed?0:MxMemHeadSize),
                    first+bytes,bytes,(unsigned char)QmIsPtrFree(info),
                    special,
                    (unsigned char)!!QmInfoMark(info),0,0};
                ++count;
            }
            q+=step;
        }
        page+=s->pgCount;
    }
    return count;
}
static size_t pgc1Upper(Pgc1Object *o,size_t n,uintptr_t p)
{
    size_t a=0,z=n;
    while(a<z) {size_t m=a+(z-a)/2;if(o[m].base<=p)a=m+1;else z=m;}
    return a;
}
static size_t pgc1Base(Pgc1Object *o,size_t n,uintptr_t p)
{
    size_t i=pgc1Upper(o,n,p);
    return i && o[i-1].base==p ? i-1 : n;
}
static void pgc1Reach(Pgc1Object *o,size_t i,unsigned bit,size_t *queue,size_t *used)
{
    if(o[i].marks&bit)return;
    o[i].marks|=bit;queue[(*used)++]=i;
}
static void pgc1Word(Pgc1Object *o,size_t n,uintptr_t w,bool bases,
                    unsigned bit,size_t *queue,size_t *used,bool native)
{
    size_t raw[2],nr=0;
    if(bases) {size_t i=pgc1Base(o,n,w);if(i<n)raw[nr++]=i;}
    else {
        size_t upper=pgc1Upper(o,n,w);
        if(upper && w<=o[upper-1].end)raw[nr++]=upper-1;
        if(upper>1 && o[upper-1].base==w && o[upper-2].end==w)
            raw[nr++]=upper-2;
    }
    uintptr_t decoded=0;bool tagged=pgc1Decoded(w,&decoded);
    size_t boxed=tagged?pgc1Base(o,n,decoded):n;
    for(size_t k=0;k<nr;++k) {
        size_t i=raw[k];pgc1Reach(o,i,bit,queue,used);
        if(native) {
            if(w==o[i].base)++pgc1.stats.ordinaryBase;
            else if(w==o[i].end)++pgc1.stats.ordinaryEndpoint;
            else ++pgc1.stats.ordinaryInterior;
            o[i].seeds|=1;
        }
    }
    if(boxed<n) {
        pgc1Reach(o,boxed,bit,queue,used);
        if(native) {++pgc1.stats.boxBase;o[boxed].seeds|=1;}
    }
    if(native && tagged && nr)++pgc1.stats.taggedOrdinary;
    if(native && boxed<n && nr) {
        ++pgc1.stats.bothValid;
        if(raw[0]!=boxed || (nr>1 && raw[1]!=boxed))++pgc1.stats.bothDistinct;
    }
}
static Pgc1Stats pgc1ShadowCompute(void)
{
    clock_t start=clock();
    size_t count=pgc1Inventory(NULL);
    if(count>2000000 || pgc1.overflow)_exit(83);
    auto *o=(Pgc1Object *)calloc(count?count:1,sizeof(Pgc1Object));
    auto *queue=(size_t *)malloc((count?count:1)*sizeof(size_t));
    if(!o || !queue)_exit(84);
    if(pgc1Inventory(o)!=count)_exit(85);
    Pgc1Stats result={};
    for(unsigned bit=1;bit<=2;bit*=2) {
        size_t used=0;
        for(size_t r=0;r<pgc1.rootCount;++r) {
            Pgc1Root root=pgc1.roots[r];
            bool bases=root.bases || (root.native && bit==2);
            pgc1Word(o,count,root.word,bases,bit,queue,&used,root.native && bit==1);
        }
        for(size_t q=0;q<used;++q) {
            size_t i=queue[q];
            if(o[i].scalar)continue;
            if(o[i].special) {
                for(size_t e=0;e<pgc1.edgeCount;++e)if(pgc1.edges[e].owner==o[i].base)
                    pgc1Word(o,count,pgc1.edges[e].target,true,bit,queue,&used,false);
            }
            else for(uintptr_t p=o[i].base;o[i].end-p>=sizeof(void *);p+=cportAlignof(void *)) {
                uintptr_t word;memcpy(&word,(void *)p,sizeof(word));
                pgc1Word(o,count,word,true,bit,queue,&used,false);
            }
        }
    }
    for(size_t i=0;i<count;++i) {
        size_t bytes=o[i].end-o[i].base;
        if(!!(o[i].marks&1)!=!!o[i].actual)++result.shadowMismatches;
        if(o[i].marks&1){++result.live1Objects;result.live1Bytes+=bytes;}
        if(o[i].marks&2){++result.live2Objects;result.live2Bytes+=bytes;}
        if(o[i].marks==1) {
            ++result.exclusiveObjects;result.exclusiveBytes+=bytes;
            result.exclusiveAccountedBytes+=o[i].accounted;
            if(o[i].seeds){++result.exclusiveDirectObjects;result.exclusiveDirectBytes+=bytes;}
            else {++result.exclusiveTransitiveObjects;result.exclusiveTransitiveBytes+=bytes;}
        }
    }
    result.ordinaryBase=pgc1.stats.ordinaryBase;
    result.ordinaryInterior=pgc1.stats.ordinaryInterior;
    result.ordinaryEndpoint=pgc1.stats.ordinaryEndpoint;
    result.boxBase=pgc1.stats.boxBase;
    result.taggedOrdinary=pgc1.stats.taggedOrdinary;
    result.bothValid=pgc1.stats.bothValid;
    result.bothDistinct=pgc1.stats.bothDistinct;
    result.shadowChildCpu=pgc1Seconds(start,clock());
    return result;
}
static void pgc1Shadow(void)
{
#ifdef ALDOR_PGC_SHADOW
    clock_t start=clock();
    int descriptors[2];
    if(pipe(descriptors)){++pgc1.stats.shadowFailures;return;}
    pid_t child=fork();
    if(child==0) {
        close(descriptors[0]);
        /* Recognition totals are private per-collection observations. */
        pgc1.stats.ordinaryBase=pgc1.stats.ordinaryInterior=pgc1.stats.ordinaryEndpoint=0;
        pgc1.stats.boxBase=pgc1.stats.taggedOrdinary=pgc1.stats.bothValid=pgc1.stats.bothDistinct=0;
        Pgc1Stats result=pgc1ShadowCompute();
        const unsigned char *p=(const unsigned char *)&result;
        size_t left=sizeof(result);
        while(left){ssize_t n=write(descriptors[1],p,left);if(n<=0)_exit(86);p+=n;left-=n;}
        _exit(0);
    }
    close(descriptors[1]);
    Pgc1Stats result={};unsigned char *p=(unsigned char *)&result;size_t left=sizeof(result);
    while(left){ssize_t n=read(descriptors[0],p,left);if(n<=0)break;p+=n;left-=n;}
    close(descriptors[0]);int status=0;
    if(child>0)while(waitpid(child,&status,0)<0 && errno==EINTR){}
    if(child<0 || left || !WIFEXITED(status) || WEXITSTATUS(status))++pgc1.stats.shadowFailures;
    else {
        ++pgc1.stats.shadowCollections;
#define PGC1_ADD(field) pgc1.stats.field+=result.field
        PGC1_ADD(shadowMismatches);PGC1_ADD(shadowChildCpu);
        PGC1_ADD(ordinaryBase);PGC1_ADD(ordinaryInterior);PGC1_ADD(ordinaryEndpoint);
        PGC1_ADD(boxBase);PGC1_ADD(taggedOrdinary);PGC1_ADD(bothValid);PGC1_ADD(bothDistinct);
        PGC1_ADD(live1Objects);PGC1_ADD(live1Bytes);PGC1_ADD(live2Objects);PGC1_ADD(live2Bytes);
        PGC1_ADD(exclusiveObjects);PGC1_ADD(exclusiveBytes);PGC1_ADD(exclusiveAccountedBytes);
        PGC1_ADD(exclusiveDirectObjects);PGC1_ADD(exclusiveDirectBytes);
        PGC1_ADD(exclusiveTransitiveObjects);PGC1_ADD(exclusiveTransitiveBytes);
#undef PGC1_ADD
        if(result.exclusiveBytes>pgc1.stats.peakExclusiveBytes)
            pgc1.stats.peakExclusiveBytes=result.exclusiveBytes;
    }
    pgc1.stats.shadowParentCpu+=pgc1Seconds(start,clock());
#endif
}
