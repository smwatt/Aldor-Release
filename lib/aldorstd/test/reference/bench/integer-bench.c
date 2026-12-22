/* Timing excludes data construction and validation; public timings include all
 * allocations actually performed by multiplication. Independent C school product. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "bigint-client.c"
EXTRA_DECLARATIONS
extern void kConfigure(FiWord);
extern FiWord kArray(FiWord),kPut(FiWord,FiWord,FiWord),kGet(FiWord,FiWord),kRO(FiWord,FiWord,FiWord),kRW(FiWord,FiWord,FiWord),kSize(FiWord,FiWord,FiWord),kProduct(FiWord,FiWord,FiWord,FiWord,FiWord);
extern FiWord bigMode(FiWord,FiWord,FiWord);
extern void storageReset(void);
extern unsigned long storageCounts[32],stoBytesAlloc;
#define W(n) ((FiWord)(uintptr_t)(n))
static uint64_t state=150015;
static uint64_t random64(void){state^=state<<13;state^=state>>7;state^=state<<17;return state;}
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static char *hex(const uint64_t *a,unsigned n){char *s=malloc(16*n+8);char *p=s;p+=sprintf(p,"16r");for(unsigned i=n;i--;)p+=sprintf(p,"%016" PRIX64,a[i]);*p=0;return s;}
static unsigned long count(void){unsigned long n=0;for(int i=0;i<32;++i)n+=storageCounts[i];return n;}
static void measure(int stage,unsigned nx,unsigned ny,int pattern,const unsigned *cuts,unsigned nc,int publicToo){
 unsigned nr=nx+ny;uint64_t *x=calloc(nx,sizeof(uint64_t)),*y=calloc(ny,sizeof(uint64_t)),*expected=calloc(nr,sizeof(uint64_t));
 for(unsigned i=0;i<nx;++i)x[i]=pattern==1?UINT64_MAX:pattern==2?(i%3?random64():0):random64();
 for(unsigned i=0;i<ny;++i)y[i]=pattern==1?UINT64_MAX:pattern==2?(i%5?random64():1):random64();
 x[nx-1]|=UINT64_C(0x8000000000000000);y[ny-1]|=UINT64_C(0x8000000000000000);
 for(unsigned i=0;i<nx;++i){uint64_t carry=0;for(unsigned j=0;j<ny;++j){__uint128_t z=(__uint128_t)x[i]*y[j]+expected[i+j]+carry;expected[i+j]=(uint64_t)z;carry=z>>64;}expected[i+ny]=carry;}
 FiWord ax=kArray(W(nx)),ay=kArray(W(ny)),ar=kArray(W(nr));
 for(unsigned i=0;i<nx;++i)kPut(ax,W(i),W(x[i]));for(unsigned i=0;i<ny;++i)kPut(ay,W(i),W(y[i]));
 FiWord xs=kRO(ax,W(0),W(nx)),ys=kRO(ay,W(0),W(ny)),rs=kRW(ar,W(0),W(nr));
 char *sx=hex(x,nx),*sy=hex(y,ny),*se=hex(expected,nr);FiWord bx=bigParse(W(sx)),by=bigParse(W(sy)),be=bigParse(W(se));
 uint64_t units=(uint64_t)nx*ny;unsigned it=4000000/units;if(it<1)it=1;if(it>100000)it=100000;
 for(unsigned sample=0;sample<5;++sample)for(unsigned ci=0;ci<nc;++ci){
  unsigned cut=cuts[sample%2?nc-1-ci:ci];kConfigure(W(cut));unsigned nw=(uintptr_t)kSize(W(nx),W(ny),W(0));FiWord aw=kArray(W(nw)),ws=kRW(aw,W(0),W(nw));
  (void)kProduct(rs,xs,ys,ws,W(0));storageReset();unsigned long before=stoBytesAlloc;(void)kProduct(rs,xs,ys,ws,W(0));unsigned long ac=count(),ab=stoBytesAlloc-before;
  if(ac||ab){fprintf(stderr,"kernel allocation %u %lu %lu\n",cut,ac,ab);exit(8);}
  uint64_t t=now();for(unsigned i=0;i<it;++i)(void)kProduct(rs,xs,ys,ws,W(0));t=now()-t;
  for(unsigned i=0;i<nr;++i)if((uint64_t)(uintptr_t)kGet(ar,W(i))!=expected[i]){fprintf(stderr,"kernel result\n");exit(9);}
  printf("%d %u %u %u %d %u kernel %u %" PRIu64 " %lu %lu\n",stage,nx,ny,cut,pattern,sample,it,t,ac,ab);
  if(publicToo){
   unsigned mode=cut?2:1;FiWord result=bigMode(bx,by,W(mode));if((intptr_t)bigCmp(result,be)){fprintf(stderr,"public result warm\n");exit(10);}
   fiStoForceGC();storageReset();before=stoBytesAlloc;result=bigMode(bx,by,W(mode));ac=count();ab=stoBytesAlloc-before;
   t=now();for(unsigned i=0;i<it;++i)result=bigMode(bx,by,W(mode));t=now()-t;
   if((intptr_t)bigCmp(result,be)){fprintf(stderr,"public result\n");exit(11);}
   printf("%d %u %u %u %d %u public %u %" PRIu64 " %lu %lu\n",stage,nx,ny,cut,pattern,sample,it,t,ac,ab);
   if(cut==0){
    (void)bigMul(bx,by);fiStoForceGC();storageReset();before=stoBytesAlloc;result=bigMul(bx,by);ac=count();ab=stoBytesAlloc-before;
    t=now();for(unsigned i=0;i<it;++i)result=bigMul(bx,by);t=now()-t;
    if((intptr_t)bigCmp(result,be))exit(12);
    printf("%d %u %u %u %d %u auto %u %" PRIu64 " %lu %lu\n",stage,nx,ny,cut,pattern,sample,it,t,ac,ab);
   }

  }
 }
 free(sx);free(sy);free(se);free(x);free(y);free(expected);
}

extern FiWord miniMatches(FiWord,FiWord);
extern FiWord miniSigned(FiWord),miniAdd(FiWord,FiWord),miniMul(FiWord,FiWord),miniImmediate(FiWord,FiWord);
static volatile FiWord observable;
struct microCase {const char *name,*x,*y,*expected;unsigned op;};
static const struct microCase microCases[]={MICRO_CASES};
static void micro(void){
 for(unsigned ci=0;ci<sizeof microCases/sizeof *microCases;++ci){
  const struct microCase *c=microCases+ci;FiWord x=bigParse(W(c->x)),y=bigParse(W(c->y)),expected=bigParse(W(c->expected));
  FiWord (*fn)(FiWord,FiWord)=c->op==0?bigAdd:c->op==1?bigSub:c->op==2?bigMul:bigQ;
  FiWord yy=c->op==3?W(UINT64_C(0xffffffffffffffc5)):y;
  unsigned it=2000;for(unsigned sample=0;sample<5;++sample){
   (void)fn(x,yy);fiStoForceGC();storageReset();unsigned long before=stoBytesAlloc;FiWord r=fn(x,yy);unsigned long ac=count(),ab=stoBytesAlloc-before;
   uint64_t t=now();for(unsigned i=0;i<it;++i)r=fn(x,yy);t=now()-t;observable=r;
   if((intptr_t)bigCmp(r,expected))exit(20);
   printf("MICRO %s new %u %u %" PRIu64 " %lu %lu\n",c->name,sample,it,t,ac,ab);
  }
  if(!strncmp(c->name,"small",5)||!strncmp(c->name,"promote",7)){
   int64_t xv=strtoll(c->x,0,10),yv=strtoll(c->y,0,10);if(c->op==1)yv=-yv;
   FiWord mx=miniSigned(W(xv)),my=miniSigned(W(yv));FiWord (*mf)(FiWord,FiWord)=c->op==2?miniMul:miniAdd;
   for(unsigned sample=0;sample<5;++sample){
    (void)mf(mx,my);fiStoForceGC();storageReset();unsigned long before=stoBytesAlloc;FiWord r=mf(mx,my);unsigned long ac=count(),ab=stoBytesAlloc-before;
    uint64_t t=now();for(unsigned i=0;i<it;++i)r=mf(mx,my);t=now()-t;observable=r;
    if(!miniMatches(r,expected))exit(21);
    printf("MICRO %s Mini %u %u %" PRIu64 " %lu %lu\n",c->name,sample,it,t,ac,ab);
   }
  }
 }
 for(unsigned n=0;n<2;++n){
  FiWord x=bigParse(W(n?"1208925819614629174706183":"1"));unsigned loops=n?7:3;
  FiWord expected=bigPoly(x,W(loops));unsigned it=n?10:10000;
  for(unsigned sample=0;sample<5;++sample){
   fiStoForceGC();storageReset();unsigned long before=stoBytesAlloc;FiWord r=bigPoly(x,W(loops));unsigned long ac=count(),ab=stoBytesAlloc-before;
   uint64_t t=now();for(unsigned i=0;i<it;++i)r=bigPoly(x,W(loops));t=now()-t;observable=r;
   if((intptr_t)bigCmp(r,expected))exit(22);
   printf("MICRO poly-%s new %u %u %" PRIu64 " %lu %lu\n",n?"general":"small",sample,it,t,ac,ab);
  }
 }
 for(unsigned provider=0;provider<2;++provider)for(unsigned sample=0;sample<5;++sample){
  FiWord (*fn)(FiWord,FiWord)=provider?miniImmediate:bigImmediate;
  (void)fn(W(17),W(100));storageReset();unsigned long before=stoBytesAlloc;FiWord r=fn(W(17),W(10000));unsigned long ac=count(),ab=stoBytesAlloc-before;
  uint64_t t=now();r=fn(W(17),W(1000000));t=now()-t;observable=r;
  if((intptr_t)bigToSigned(r)!=17)exit(23);
  printf("MICRO inline-immediate %s %u %u %" PRIu64 " %lu %lu\n",provider?"Mini":"new",sample,1000000,t,ac,ab);
 }
 for(unsigned radix=10;radix<=16;radix+=6)for(unsigned ni=0;ni<3;++ni){
  unsigned lengths[]={64,512,4096};unsigned len=lengths[ni];char *text=malloc(len+6);char *p=text;if(radix==16)p+=sprintf(p,"16r");for(unsigned i=0;i<len;++i)*p++=radix==10?'7':'D';*p=0;
  FiWord x=bigParse(W(text));unsigned it=radix==10?5:100;FiWord textOut=bigFormat(x,W(radix));if(strcmp((char*)textOut,text))exit(24);
  for(unsigned op=0;op<2;++op)for(unsigned sample=0;sample<5;++sample){
   fiStoForceGC();storageReset();unsigned long before=stoBytesAlloc;FiWord r=op?bigFormat(x,W(radix)):bigParse(W(text));unsigned long ac=count(),ab=stoBytesAlloc-before;
   uint64_t t=now();for(unsigned i=0;i<it;++i)r=op?bigFormat(x,W(radix)):bigParse(W(text));t=now()-t;observable=r;
   if(op?strcmp((char*)r,text):(intptr_t)bigCmp(r,x))exit(25);
   printf("MICRO %s-%u-%u new %u %u %" PRIu64 " %lu %lu\n",op?"format":"scan",radix,len,sample,it,t,ac,ab);
  }
  free(text);
 }
}

/* End-to-end measurements have no prepared kernel arrays/workspace alive.
 * Each operand shape runs in a fresh process; initialization is untimed. */
static void publicPair(unsigned nx,unsigned ny,int pattern,unsigned selected){
 unsigned nr=nx+ny;uint64_t *x=calloc(nx,8),*y=calloc(ny,8),*expected=calloc(nr,8);
 for(unsigned i=0;i<nx;++i)x[i]=pattern==1?UINT64_MAX:pattern==2?(i%3?random64():0):random64();
 for(unsigned i=0;i<ny;++i)y[i]=pattern==1?UINT64_MAX:pattern==2?(i%5?random64():1):random64();
 x[nx-1]|=UINT64_C(0x8000000000000000);y[ny-1]|=UINT64_C(0x8000000000000000);
 for(unsigned i=0;i<nx;++i){uint64_t c=0;for(unsigned j=0;j<ny;++j){__uint128_t z=(__uint128_t)x[i]*y[j]+expected[i+j]+c;expected[i+j]=z;c=z>>64;}expected[i+ny]=c;}
 char *sx=hex(x,nx),*sy=hex(y,ny),*se=hex(expected,nr);FiWord bx=bigParse(W(sx)),by=bigParse(W(sy)),be=bigParse(W(se));
 for(unsigned m=1;m<=2;++m){FiWord r=bigMode(bx,by,W(m));if((intptr_t)bigCmp(r,be))exit(26);} (void)bigMul(bx,by);
 kConfigure(W(selected));unsigned nw=(uintptr_t)kSize(W(nx),W(ny),W(0));(void)kArray(W(nr+1));
 fiStoForceGC();uint64_t units=(uint64_t)nx*ny;unsigned it=200000/units;if(it<1)it=1;if(it>2000)it=2000;
 for(unsigned sample=0;sample<5;++sample)for(unsigned order=0;order<3;++order){
  unsigned mode=order==2?0:1+(order+sample)%2;
  storageReset();unsigned long before=stoBytesAlloc;FiWord r=mode?bigMode(bx,by,W(mode)):bigMul(bx,by);unsigned long ac=count(),ab=stoBytesAlloc-before;
  uint64_t t=now();for(unsigned i=0;i<it;++i)r=mode?bigMode(bx,by,W(mode)):bigMul(bx,by);t=now()-t;observable=r;
  if((intptr_t)bigCmp(r,be))exit(27);
  printf("4 %u %u %u %d %u %s %u %" PRIu64 " %lu %lu\n",nx,ny,mode==2?selected:0,pattern,sample,mode?"public":"auto",it,t,ac,ab);
  if(mode && getenv("L1_ALLOC_CONTROL")){
   t=now();
   for(unsigned i=0;i<it;++i){FiWord storage=kArray(W(nr+1));memset((uint64_t*)storage+1,0,8*(nr+1));observable=storage;if(mode==2){storage=kArray(W(nw));memset((uint64_t*)storage+1,0,8*nw);observable=storage;}}
   t=now()-t;
   printf("4 %u %u %u %d %u alloc %u %" PRIu64 " 0 0\n",nx,ny,mode==2?selected:0,pattern,sample,it,t);
  }

 }
 free(sx);free(sy);free(se);free(x);free(y);free(expected);
}
int main(int argc,char **argv){
 setvbuf(stdout,NULL,_IOLBF,0);fiInitialiseFpu();TASK_INIT();TASK_INITIALIZE;EXTRA_INITIALIZE
 if(argc>2 && !strcmp(argv[2],"micro")){micro();return 0;}
 unsigned selected=argc>1?strtoul(argv[1],0,10):32;
 if(argc>5 && !strcmp(argv[2],"pair")){publicPair(strtoul(argv[3],0,10),strtoul(argv[4],0,10),atoi(argv[5]),selected);return 0;}
 if(argc>2 && !strcmp(argv[2],"recursive")){
  const unsigned cuts[]={8,16,24,32,48,64,96,128};unsigned sizes[]={128,256,512,1024};unsigned ratios[]={1,2,4,8,16};
  for(unsigned n=0;n<4;++n)for(unsigned r=0;r<5;++r)for(int p=0;p<3;++p)measure(0,sizes[n],sizes[n]*ratios[r],p,cuts,8,0);
 }else if(argc>2 && !strcmp(argv[2],"refine")){
  const unsigned cuts[]={24,28,32,36,40,44,48,56};unsigned sizes[]={191,383,769,1537};unsigned ratios[]={1,2,4,8,16};
  for(unsigned n=0;n<4;++n)for(unsigned r=0;r<5;++r)for(int p=0;p<3;++p)measure(2,sizes[n],sizes[n]*ratios[r],p,cuts,8,0);
 }else if(argc>2 && (!strcmp(argv[2],"crossover")||!strcmp(argv[2],"holdout"))){
  const unsigned cuts[]={0,selected};unsigned fine[]={33,35,36,38,40,42,44,46,48,50,56,60,64};unsigned hold[]={47,49,73,111,219,517};unsigned ratios[]={1,2,4,8,16};
  unsigned *sizes=!strcmp(argv[2],"holdout")?hold:fine;unsigned ns=!strcmp(argv[2],"holdout")?6:13;
  for(unsigned n=0;n<ns;++n)for(unsigned r=0;r<5;++r)for(int p=0;p<3;++p)measure(3,sizes[n],sizes[n]*ratios[r],p,cuts,2,1);
 }else{
  const unsigned cuts[]={0,selected};unsigned sizes[]={8,16,24,32,48,64,80,96,128,160,192,256,384,512,768,1024};unsigned ratios[]={1,2,4,8,16};
  for(unsigned n=0;n<16;++n)for(unsigned r=0;r<5;++r)for(int p=0;p<3;++p)measure(1,sizes[n],sizes[n]*ratios[r],p,cuts,2,0);
 }
 return 0;
}
