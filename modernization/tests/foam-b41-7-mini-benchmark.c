/* B41.7 measurements only. The private entry calls the real generated addHeap.
 * The C reference uses the identical managed Gar layout and allocator. */
#include "foam_c.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
extern FiBox b417Make(FiBool,uint64_t,FiArr),b417Small(uint64_t),b417Add(FiBox,FiBox);
extern uint64_t b417Count(FiBox),b417Digit(FiBox,uint64_t);
extern FiBool b417Neg(FiBox);
extern FiWord b417_private_heap(FiWord,uint64_t,FiWord,uint64_t);
extern uint64_t b417_reference(uint64_t*,const uint64_t*,size_t,const uint64_t*,size_t);
extern unsigned long stoBytesAlloc;
struct G { uint64_t header; uint64_t tail[fiNARY]; };
static volatile FiBox sink;
static uint64_t state=417;
static uint64_t rnd(void){state^=state<<13;state^=state>>7;state^=state<<17;return state;}
static double cpu(void){struct timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return t.tv_sec+1e-9*t.tv_nsec;}
int main(int argc,char **argv){
    if(argc!=4)return 2;
    const char *mode=argv[1];size_t n=strtoull(argv[2],0,10),iters=strtoull(argv[3],0,10);
    if(n==0||n>65536||iters==0)return 2;
    uint64_t *a=malloc((n+1)*8),*b=malloc((n+1)*8),*out=malloc((n+1)*8);
    if(!a||!b||!out)return 2;
    for(size_t i=0;i<n;i++){a[i]=rnd();b[i]=rnd();}
    /* Even a one-digit heap control must exceed the immediate Int32 range. */
    a[n-1]=n==1?UINT64_C(0x100000000):UINT64_C(0x100);
    b[n-1]=n==1?UINT64_C(0x200000000):UINT64_C(0x200);
    fiInitialiseFpu();FiBox x=b417Make(0,n,(FiArr)a),y=b417Make(0,n,(FiArr)b);
    /* Force all domain/export initialization outside the measured interval. */
    FiBox result=b417Add(x,y);sink=result;
    b417_reference(out,a,n,b,n);
    if(b417Count(result)!=n)return 3;
    for(size_t i=0;i<n;++i)if(b417Digit(result,i)!=out[i])return 3;
    FiWord ga=0,gb=0;
    if(!strcmp(mode,"private")){
        ga=(FiWord)FI_GARBOX_FN(UnboxGar)(x);gb=(FiWord)FI_GARBOX_FN(UnboxGar)(y);
    }
    FiBox smallA=b417Small(123),smallB=b417Small((uint64_t)-19);sink=b417Add(smallA,smallB);
    unsigned long bytes=stoBytesAlloc;double t=cpu();uint64_t checksum=0;
    if(!strcmp(mode,"public"))for(size_t i=0;i<iters;i++)sink=b417Add(x,y);
    else if(!strcmp(mode,"private"))for(size_t i=0;i<iters;i++)sink=(FiBox)b417_private_heap(ga,n,gb,n);
    else if(!strcmp(mode,"immediate"))for(size_t i=0;i<iters;i++)sink=b417Add(smallA,smallB);
    else if(!strcmp(mode,"reference"))for(size_t i=0;i<iters;i++){checksum+=b417_reference(out,a,n,b,n);checksum+=out[i%n];}
    else if(!strcmp(mode,"reference-managed"))for(size_t i=0;i<iters;i++){
        struct G *g=fiNARYNew(struct G,uint64_t,n+1);g->header=0;
        b417_reference(g->tail,a,n,b,n);
        size_t count=n+1;while(count&&g->tail[count-1]==0)--count;
        g->header=2*count;sink=FI_GARBOX_FN(BoxGar)((FiWord)g);
    }
    else if(!strcmp(mode,"allocate"))for(size_t i=0;i<iters;i++){
        struct G *g=fiNARYNew(struct G,uint64_t,n+1);g->header=2*n;
        g->tail[n]=0;g->tail[n-1]=UINT64_C(0x300);sink=FI_GARBOX_FN(BoxGar)((FiWord)g);
    }
    else return 2;
    t=cpu()-t;
    if(!strcmp(mode,"public")||!strcmp(mode,"private")||!strcmp(mode,"reference-managed")){
        if(b417Count(sink)!=n)return 4;
        for(size_t i=0;i<n;++i)if(b417Digit(sink,i)!=out[i])return 4;
    }
    if(!strcmp(mode,"immediate")&&(b417Count(sink)!=1||b417Digit(sink,0)!=104||b417Neg(sink)))return 4;
    printf("{\"mode\":\"%s\",\"digits\":%zu,\"iterations\":%zu,\"cpu_seconds\":%.9f,\"ns_per_digit\":%.6f,\"allocated_rounded_bytes\":%lu,\"checksum\":%llu}\n",mode,n,iters,t,t*1e9/(n*iters),stoBytesAlloc-bytes,(unsigned long long)checksum);
    free(a);free(b);free(out);return 0;
}
