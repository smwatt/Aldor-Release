/* Separate executable per installed runtime. GMP is an external oracle and
 * separately timed reference, never the historical provider. No LTO. */
#define _DARWIN_C_SOURCE 1
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <signal.h>
#include <unistd.h>
#include <sys/resource.h>
#include <gmp.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
#endif
#include "entry.h"
#include "init.h"
#include "historical-abi.h"
/* Foreign exports use the actual generated FiWord carrier in both clients. */
typedef FiWord Value;
#define W(x) ((FiWord)(uintptr_t)(x))
#define U(x) ((uint64_t)(uintptr_t)(x))
extern unsigned long stoBytesAlloc;
#ifdef AS11_COUNTED
extern unsigned long storageCounts[32];extern void storageReset(void);
#endif
extern void stoWeakRegion(void*,void*,void(*)(void**),void(*)(void));
extern void stoRootRegion(void*,void*);
#ifndef AS11_OLD
extern void stoRemoveRootRegion(void*,void*);
#endif
/* Foreign callers retain managed values explicitly, including values carried
 * in a Box word. Slots have process lifetime, including historical runtimes
 * without root removal. Modern clients unregister after final validation. */
struct RootSlot { void *base; size_t bytes; };
#define ROOT_SLOT(value) do { if(managed){ \
 if(rootCount>=sizeof(rootSlots)/sizeof(*rootSlots))fail("root slot overflow"); \
 struct RootSlot *slot=&rootSlots[rootCount++]; \
 slot->base=&(value);slot->bytes=sizeof(value); \
 stoRootRegion(slot->base,(char*)slot->base+slot->bytes); \
} } while(0)
static void *weakSlot;static unsigned long collections;
static void collected(void){++collections;}
static volatile uint64_t sink;
static uint64_t gmCount,gmBytes;
static void *galloc(size_t n){++gmCount;gmBytes+=n;return malloc(n);}
static void *grealloc(void*p,size_t old,size_t n){(void)old;++gmCount;gmBytes+=n;return realloc(p,n);}
static void gfree(void*p,size_t n){(void)n;free(p);}
static uint64_t ticks(void){
#ifdef __APPLE__
 /* CLOCK_MONOTONIC on this macOS build is quantized to microseconds. The
  * hardware counter preserves short-batch resolution. Initialization is
  * outside the measured interval. */
 static mach_timebase_info_data_t scale;
 if(!scale.denom)mach_timebase_info(&scale);
 return(uint64_t)((__uint128_t)mach_absolute_time()*scale.numer/scale.denom);
#else
 struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return(uint64_t)t.tv_sec*1000000000+t.tv_nsec;
#endif
}
static void fail(const char*s){fprintf(stderr,"FAIL %s\n",s);exit(3);}
static void expired(int s){(void)s;(void)write(1,"TIMEOUT arithmetic batch\n",25);_exit(124);}
static char *aldorHex(mpz_srcptr z){char*s=mpz_get_str(NULL,16,z);int neg=*s=='-';char*r=malloc(strlen(s)+5);sprintf(r,"%s16r%s",neg?"-":"",s+neg);for(char*p=r+3+neg;*p;p++)if(*p>='a'&&*p<='f')*p+='A'-'a';free(s);return r;}
static char *aldorBinary(mpz_srcptr z){char*s=mpz_get_str(NULL,2,z);int neg=*s=='-';char*r=malloc(strlen(s)+4);sprintf(r,"%s2r%s",neg?"-":"",s+neg);free(s);return r;}
static void value(mpz_ptr z,Value x){
#ifdef AS11_OLD
 if(U(x)&1)mpz_set_si(z,(intptr_t)x>>1);
 else {OldBInt b=(OldBInt)x;if(b->placec>b->placea)fail("old extent");mpz_import(z,b->placec,-1,2,0,0,b->placev);if(b->isNeg)mpz_neg(z,z);}
#else
 size_t n=(U(kBitLength(x))+63)/64;uint64_t*v=calloc(n?n:1,8);
 for(size_t i=0;i<n;i++)v[i]=U(kBits(x,W(64*i),W(64)));
 mpz_import(z,n,-1,8,0,0,v);free(v);if((intptr_t)cCmp(x,cSmall(W(0)))<0)mpz_neg(z,z);
#endif
}
static void resultCheck(Value x,mpz_srcptr expected){
#ifdef AS11_OLD
 mpz_t z;mpz_init(z);value(z,x);if(mpz_cmp(z,expected))fail("public value");mpz_clear(z);
#else
 size_t n=(mpz_sizeinbase(expected,2)+63)/64,used=0;uint64_t*v=calloc(n,8);mpz_export(v,&used,-1,8,0,0,expected);
 for(size_t i=0;i<n;i++)if(U(kBits(x,W(i*64),W(64)))!=v[i])fail("public magnitude");
 if(U(kBits(x,W(n*64),W(64))))fail("public high zero");
 int c=(intptr_t)cCmp(x,cSmall(W(0)));if((c>0)-(c<0)!=mpz_sgn(expected))fail("public sign");free(v);
#endif
}
static void gmOp(unsigned op,mpz_ptr r,mpz_ptr s,mpz_ptr t,mpz_srcptr x,mpz_srcptr y,mpz_srcptr z,unsigned long k){
 switch(op){
 case 0:mpz_add(r,x,y);break;case 1:mpz_sub(r,x,y);break;case 2:mpz_mul(r,x,y);break;
 case 3:mpz_tdiv_q(r,x,y);break;case 4:mpz_tdiv_r(r,x,y);break;case 5:mpz_tdiv_qr(r,s,x,y);break;
 case 6:mpz_gcd(r,x,y);break;case 7:mpz_pow_ui(r,x,mpz_get_ui(y));break;case 8:mpz_neg(r,x);break;
 case 9:mpz_mul(r,x,y);mpz_add(r,r,z);break;case 10:mpz_mod(r,x,y);break;
 case 11:mpz_fac_ui(r,k);break;case 12:mpz_fib_ui(r,k);break;
 case 13:mpz_mul(r,x,x);mpz_add(r,r,y);mpz_mul(r,r,x);mpz_add(r,r,z);mpz_mul(r,r,x);mpz_add_ui(r,r,1);break;
 case 14:mpz_powm(r,x,y,z);break;case 15:mpz_gcdext(r,s,t,x,y);break;
 case 16:if(!mpz_invert(r,x,y))fail("inverse input");break;
 case 17:mpz_sqrt(r,x);break;case 18:mpz_root(r,x,k);break;
 default:fail("GMP op");
 }
}
static void gmLoop(unsigned op,mpz_ptr r,mpz_srcptr x,mpz_srcptr y,unsigned long n){
 mpz_t a,b,c;mpz_inits(a,b,c,NULL);mpz_set(r,x);
 if(op>=30){mpz_add_ui(a,x,1);mpz_add_ui(b,x,2);mpz_add_ui(c,x,3);}
 for(unsigned long i=0;i<n;i++){
  if(op==0||op==30){mpz_add(r,r,y);if(op==30){mpz_add(a,a,y);mpz_add(b,b,y);mpz_add(c,c,y);}}
  else if(op==1||op==31){mpz_sub(r,r,y);if(op==31){mpz_sub(a,a,y);mpz_sub(b,b,y);mpz_sub(c,c,y);}}
  else if(op==2||op==32){mpz_mul(r,r,y);if(op==32){mpz_mul(a,a,y);mpz_mul(b,b,y);mpz_mul(c,c,y);}}
  else if(op==3)mpz_tdiv_q(r,r,y);else if(op==4)mpz_tdiv_r(r,r,y);
  else if(op==8)mpz_neg(r,r);else {mpz_set(a,r);mpz_mul(r,r,r);mpz_add(r,r,a);mpz_add_ui(r,r,1);}
 }
 if(op>=30){mpz_add(r,r,a);mpz_add(r,r,b);mpz_add(r,r,c);}mpz_clears(a,b,c,NULL);
}
static OldBInt oldArray(size_t n,mpz_srcptr z){OldBInt r=bintAllocPlaces(n+2);r->placea=n;r->placec=n;r->isNeg=0;memset(r->placev,0,(n+2)*2);r->placev[n]=r->placev[n+1]=0x5a71;
 if(z){size_t used=0;mpz_export(r->placev,&used,-1,2,0,0,z);r->placec=used;}return r;}
int main(int argc,char**argv){
 /* family public/prepared/loop/text/serialized/bits; provider own/gmp-fresh/
  * gmp-reuse/gmp-mpn. All setup and validation are outside each timed batch. */
 if(argc!=9||sizeof(mp_limb_t)!=8)return 2;
 const char*family=argv[1],*provider=argv[2];unsigned op=strtoul(argv[3],0,10);unsigned long k=strtoul(argv[4],0,10),it=strtoul(argv[6],0,10);unsigned samples=atoi(argv[5]),budget=atoi(argv[7]);
 int managed=!strncmp(provider,"own",4);
 int checkGc=managed&&getenv("ALDOR_ARENA_CHECK_GC")&&atoi(getenv("ALDOR_ARENA_CHECK_GC"));
 struct RootSlot rootSlots[32]={{0}};unsigned rootCount=0,gcChecks=0;
 FILE*f=fopen(argv[8],"r");if(!f)return 2;
 mp_set_memory_functions(galloc,grealloc,gfree);mpz_t x,y,z,e,er,ec,r,s,t,check;mpz_inits(x,y,z,e,er,ec,r,s,t,check,NULL);
 if(!mpz_inp_str(x,f,16)||!mpz_inp_str(y,f,16)||!mpz_inp_str(z,f,16)||!mpz_inp_str(e,f,16)||!mpz_inp_str(er,f,16)||!mpz_inp_str(ec,f,16))return 2;fclose(f);
 signal(SIGALRM,expired);setvbuf(stdout,0,_IOLBF,0);taskInit();stoWeakRegion(&weakSlot,&weakSlot+1,0,collected);
 /* Prepare public operands directly from the common serialized magnitude.
  * Parsing a multi-million-bit hex literal is itself an expensive historical
  * operation; it must not dominate unrelated setup or evade batch budgets. */
 static Value vx,vy,vz;vx=cSmall(W(0));vy=vx;vz=vx;
 ROOT_SLOT(vx);ROOT_SLOT(vy);ROOT_SLOT(vz);
 if(!strncmp(provider,"own",4)){
  mpz_srcptr values[]={x,y,z};Value*targets[]={&vx,&vy,&vz};
  for(int j=0;j<3;j++){size_t count=(mpz_sizeinbase(values[j],2)+15)/16,used16=0;unsigned short*v=calloc(count,2);mpz_export(v,&used16,-1,2,0,0,values[j]);
#ifdef AS11_OLD
   *targets[j]=(Value)fiBIntFrPlacev(mpz_sgn(values[j])<0,used16,v);
#else
   *targets[j]=kFrom(W(mpz_sgn(values[j])<0),(FiHInt*)v,W(used16));
#endif
   free(v);
  }
  resultCheck(vx,x);resultCheck(vy,y);
 }
 static Value out,second,third;out=vx;second=vx;third=vx;
 ROOT_SLOT(out);ROOT_SLOT(second);ROOT_SLOT(third);
 size_t n=(mpz_sizeinbase(x,2)+63)/64,m=(mpz_sizeinbase(y,2)+63)/64,nr=op==2?n+m:(n>m?n:m)+1,qn=n>=m?n-m+1:1,nw=0;
 mp_limb_t*a=calloc(n+2,8),*b=calloc(m+2,8),*dest=calloc(n+m+4,8),*qq=calloc(n+m+4,8);size_t used;mpz_export(a,&used,-1,8,0,0,x);mpz_export(b,&used,-1,8,0,0,y);
 static FiWord aa=0,bb=0,rr=0,qa=0,ww=0,xs=0,ys=0,rs=0,qs=0,ws=0;
 ROOT_SLOT(aa);ROOT_SLOT(bb);ROOT_SLOT(rr);ROOT_SLOT(qa);ROOT_SLOT(ww);
 ROOT_SLOT(xs);ROOT_SLOT(ys);ROOT_SLOT(rs);ROOT_SLOT(qs);ROOT_SLOT(ws);
 static OldBInt oa=0,ob=0,orr=0,oq=0;size_t on=(mpz_sizeinbase(x,2)+15)/16,om=(mpz_sizeinbase(y,2)+15)/16;
 ROOT_SLOT(oa);ROOT_SLOT(ob);ROOT_SLOT(orr);ROOT_SLOT(oq);
 int prepared=!strcmp(family,"prepared"),loop=!strcmp(family,"loop"),text=!strcmp(family,"text"),serial=!strcmp(family,"serialized"),bits=!strcmp(family,"bits"),radix=!strcmp(family,"radix"),cmp=!strcmp(family,"compare"),own=!strcmp(provider,"own"),mpn=!strcmp(provider,"gmp-mpn"),fresh=!strcmp(provider,"gmp-fresh");
 int natural=!strcmp(family,"natural");
 if(natural&&(op>5||mpz_sgn(x)<0||mpz_sgn(y)<0||(op==1&&mpz_cmp(x,y)<0)))fail("unsupported Natural input or operation");
#if defined(ARENA_HAS_NATURAL) && !defined(AS11_OLD)
 static Value naturalX=0,naturalY=0;Value volatile naturalRoots[2]={0,0};
 ROOT_SLOT(naturalX);ROOT_SLOT(naturalY);
 if(natural&&own){naturalX=nFromInteger(vx);naturalY=nFromInteger(vy);naturalRoots[0]=naturalX;naturalRoots[1]=naturalY;out=naturalX;}
#else
 if(natural&&own)fail("Natural adapter unavailable");
#endif
 Value volatile compareValues[2]={vx,vy};mpz_srcptr volatile compareRefs[2]={x,y};
 int freshInteger=fresh&&!prepared&&!loop&&!bits&&!cmp&&!(serial&&op==1)&&!(text&&(op==1||op==3||op==17));
 static FiWord groups=0,converted=0;
 ROOT_SLOT(groups);ROOT_SLOT(converted);
#ifndef AS11_OLD
 size_t groupCount=0;
 if(radix){mpz_set(check,x);size_t count=0,h=mpz_sizeinbase(x,2),ell=k?0:64;for(uint64_t t=k;t>1;t>>=1)ell++;if(!ell)fail("invalid preparation radix");size_t cap=h/ell+(h%ell!=0);mp_limb_t*gv=calloc(cap?cap:1,8);
  unsigned base=0,power=0;
  if(k==10){base=10;power=1;}else if(k==3){base=3;power=1;}else if(k==36){base=36;power=1;}
  else if(k==UINT64_C(10000000000000000000)){base=10;power=19;}else if(k==UINT64_C(1000000000000000000)){base=10;power=18;}else if(k==1000000000){base=10;power=9;}
  else if(k==UINT64_C(12157665459056928801)){base=3;power=40;}else if(k==UINT64_C(4738381338321616896)){base=36;power=12;}
  if(base){char*digits=mpz_get_str(NULL,base,x);size_t end=strlen(digits);while(end){size_t first=end>power?end-power:0;uint64_t v=0;for(size_t i=first;i<end;i++){unsigned d=digits[i]<='9'?digits[i]-'0':digits[i]-'a'+10;v=v*base+d;}gv[count++]=v;end=first;}free(digits);}
  else while(mpz_sgn(check)){gv[count++]=k?mpz_tdiv_q_ui(check,check,k):mpz_get_ui(check);if(!k)mpz_tdiv_q_2exp(check,check,64);}
  groupCount=count;
  groups=kWords(W(count));for(size_t i=0;i<count;i++)kWordPut(groups,W(i),W(gv[i]));free(gv);
 }
#endif
 if(prepared){if(op==5)nr=m;else if(op>=30||op==0||op==1)nr=n;}
 if(prepared&&own){
#ifdef AS11_OLD
  oa=oldArray(on+1,x);ob=oldArray(om+1,y);orr=oldArray(op==5?on+1:op==2?on+om:(on>om?on:om)+1,NULL);oq=oldArray(on>=om?on-om+1:1,NULL);
#else
  nw=op==2?U(kMulSize(W(n),W(m))):op==5?U(kDivSize(W(n),W(m))):0;
  aa=kArray(W(n+4));bb=kArray(W(m+4));rr=kArray(W(nr+4));qa=kArray(W(qn+4));ww=kArray(W(nw+4));
  FiWord arrays[]={aa,bb,rr,qa,ww};size_t lengths[]={n,m,nr,qn,nw};
  for(int j=0;j<5;j++)for(size_t i=0;i<lengths[j]+4;i++)kPut(arrays[j],W(i),W(i<2||i>=lengths[j]+2?0x5a71:0));
  for(size_t i=0;i<n;i++)kPut(aa,W(i+2),W(a[i]));for(size_t i=0;i<m;i++)kPut(bb,W(i+2),W(b[i]));
  xs=kRO(aa,W(2),W(n+2));ys=kRO(bb,W(2),W(m+2));rs=kRW(rr,W(2),W(nr+2));qs=kRW(qa,W(2),W(qn+2));ws=kRW(ww,W(2),W(nw+2));
#endif
 }
 unsigned textBase=(op==2||op==3)?2:(op==16||op==17)?16:10;
 /* Text conversion is not preparation for unrelated arithmetic. In
  * particular, do not repeatedly format multi-million-bit division inputs. */
 char *input=text?mpz_get_str(NULL,textBase,x):NULL,*expectedText=text?mpz_get_str(NULL,textBase,x):NULL;static char *string=NULL;
 ROOT_SLOT(string);
 if(text&&(op==16||op==2)){free(input);input=op==16?aldorHex(x):aldorBinary(x);}
 size_t ucount=on;unsigned short*u16=calloc(ucount+4,2);mpz_export(u16,&used,-1,2,0,0,x);unsigned short*uout=calloc(ucount+4,2);static unsigned short *borrowed=NULL;
 ROOT_SLOT(borrowed);
 int immediate=-1;
 if(own){
#ifdef AS11_OLD
  immediate=(U(vx)&1)!=0;
#else
  immediate=U(kImmediate(vx));
#endif
 }
 printf("META bits=%zu ybits=%zu native64=%zu old16=%zu workspace=%zu gmp=%s limb=%d inputImmediate=%d\n",mpz_sizeinbase(x,2),mpz_sizeinbase(y,2),n,on,nw,gmp_version,(int)GMP_NUMB_BITS,immediate);
#ifndef AS11_OLD
 if(radix)printf("RADIX radix=%lu externalDigits=%zu nativeDigits=%zu\n",k,groupCount,n);
 if(own&&op==2&&((prepared&&(n<m?n:m)>=16384)||(!prepared&&!loop&&!text&&(n<m?n:m)>=32768))){FiWord width,length,ac,bc;kPlan(W(n),W(m),&width,&length,&ac,&bc);printf("PLAN coefficientBits=%lu transformLength=%lu xChunks=%lu yChunks=%lu primes=1 transforms=3\n",(unsigned long)width,(unsigned long)length,(unsigned long)ac,(unsigned long)bc);}
#endif
 for(unsigned sample=0;sample<=samples;sample++){
  unsigned long batch=(sample||loop)?it:1;
  if(prepared&&(op==30||op==32)){memset(dest,0,(n+m+4)*8);
#ifndef AS11_OLD
   if(own)for(size_t i=0;i<nr;i++)kPut(rr,W(i+2),W(0));
#endif
  }
  mpz_realloc2(r,mpz_sizeinbase(e,2)+128);mpz_realloc2(s,mpz_sizeinbase(er,2)+128);mpz_realloc2(t,mpz_sizeinbase(ec,2)+128);
  if(freshInteger){mpz_clear(r);if(op==5||op==15)mpz_clear(s);if(op==15)mpz_clear(t);}
  if(checkGc){fiStoForceGC();++gcChecks;}
#ifdef AS11_COUNTED
  storageReset();
#endif
  uint64_t gb=gmBytes,gc=gmCount;unsigned long before=stoBytesAlloc,bgc=collections;uint64_t carry=0,checksum=0;alarm(budget);uint64_t start=ticks();
  if(loop){
   if(op==20||op==21){for(unsigned long j=0;j<batch;j++){if(own)out=cLoop(W(op),vx,vy,W(k));else gmLoop(op,r,x,y,k);}}
   else if(own)out=cLoop(W(op),vx,vy,W(batch));else gmLoop(op,r,x,y,batch);
  }
#ifndef AS11_OLD
  else if(prepared&&own&&op>=30)carry=U(kRows(W(op),rs,xs,W(3),W(batch)));
#endif
#if defined(ARENA_HAS_NATURAL) && !defined(AS11_OLD)
  else if(natural&&own)for(unsigned long j=0;j<batch;j++){
   if(op==0)out=nAdd(naturalX,naturalY);else if(op==1)out=nSub(naturalX,naturalY);else if(op==2)out=nMul(naturalX,naturalY);else if(op==3)out=nQuo(naturalX,naturalY);else if(op==4)out=nRem(naturalX,naturalY);else nDivide(naturalX,naturalY,&out,&second);
  }
#endif
  else for(unsigned long j=0;j<batch;j++){
   if(own){
    if(prepared){
#ifdef AS11_OLD
     if(op==0)iintPlus(orr,oa,ob);else if(op==1)iintMinus(orr,oa,ob);else if(op==2)iintTimes(orr,oa,ob);else if(op==5)iintDivide(oq,orr,oa,ob);else fail("old kernel unavailable");
#else
     carry=U(kRun(W(op),rs,qs,xs,ys,ws,W(3)));
#endif
    }else if(cmp){carry=(intptr_t)cCmp(compareValues[j&1],compareValues[(j^1)&1]);}
#ifndef AS11_OLD
    else if(radix){if(op==0)out=kFromDigits(W(k),groups);else converted=kToDigits(vx,W(k));}
#endif
    else if(text){if(op==0||op==16||op==2)out=cParse(W(input));else string=(char*)cFormatBase(vx,W(textBase));}
    else if(serial){
#ifdef AS11_OLD
     if(op==0)out=(Value)fiBIntFrPlacev(mpz_sgn(x)<0,ucount,u16);else {int count;if(U(vx)&1)fail("borrowed U16 needs allocated value");bintToPlacevS((OldBInt)vx,&count,&borrowed);sink=(uintptr_t)borrowed;used=count;}
#else
     if(op==0)out=kFrom(W(mpz_sgn(x)<0),(FiHInt*)u16,W(ucount));else{FiWord sign,len;kWrite((FiHInt*)uout,W(ucount),vx,&sign,&len);used=U(len);}
#endif
    }else if(bits){
     size_t position=k+(j&63);
#ifdef AS11_OLD
     carry=fiBIntBit((FiBInt)vx,position);
#else
     carry=U(kBits(vx,W(position),W(op==64?64:1)));
#endif
    }
#ifdef AS11_OLD
    else if(!strcmp(family,"runtime")&&op==14)out=(Value)fiBIntPowerMod((FiBInt)vx,(FiBInt)vy,(FiBInt)vz);
#endif
    else if(op==0)out=cAdd(vx,vy);else if(op==1)out=cSub(vx,vy);else if(op==2)out=cMul(vx,vy);else if(op==3)out=cQuo(vx,vy);else if(op==4)out=cRem(vx,vy);else if(op==5)cDivide(vx,vy,&out,&second);else if(op==8)out=cNeg(vx);else if(op==13)out=cPolynomial(vx,vy,vz);else cOp(W(op),vx,vy,vz,W(k),&out,&second,&third);
   }else if(mpn){
    if(op==0){carry=mpn_add(dest,a,n,b,m);}else if(op==1)carry=mpn_sub(dest,a,n,b,m);else if(op==2)mpn_mul(dest,a,n,b,m);
    else if(op==5)mpn_tdiv_qr(qq,dest,0,a,n,b,m);else if(op==30)carry=mpn_addmul_1(dest,a,n,3);else if(op==31)carry=mpn_mul_1(dest,a,n,3);else if(op==32)carry=mpn_submul_1(dest,a,n,3);
   }else{
    if(freshInteger){mpz_init(r);if(op==5||op==15)mpz_init(s);if(op==15)mpz_init(t);}
    if(text){if(op==0||op==16||op==2)mpz_set_str(r,expectedText,textBase);else{string=mpz_get_str(NULL,textBase,x);if(j+1<batch)free(string);}}
    else if(serial){if(op==0)mpz_import(r,ucount,-1,2,0,0,u16);else mpz_export(uout,&used,-1,2,0,0,x);}
    else if(bits){size_t position=k+(j&63),offset=position%64;if(op!=64)carry=mpz_tstbit(x,position);else{carry=mpz_getlimbn(x,position/64)>>offset;if(offset)carry|=mpz_getlimbn(x,position/64+1)<<(64-offset);}}
    else if(cmp)carry=mpz_cmp(compareRefs[j&1],compareRefs[(j^1)&1]);else gmOp(op,r,s,t,x,y,z,k);
    if(freshInteger&&j+1<batch){mpz_clear(r);if(op==5||op==15)mpz_clear(s);if(op==15)mpz_clear(t);}
   }
   if(cmp){int64_t c=(int64_t)carry;checksum+=(uint64_t)((c>0)-(c<0));}else if(bits)checksum+=carry;
  }
  uint64_t elapsed=ticks()-start;sink^=checksum;alarm(0);unsigned long bytes=stoBytesAlloc-before,ngc=collections-bgc;uint64_t gcount=gmCount-gc,gbytes=gmBytes-gb,timedCarry=carry;
  long objects=-1;
#ifdef AS11_COUNTED
  objects=0;for(int i=0;i<32;i++)objects+=storageCounts[i];
  if(sample&&prepared&&objects)fail("prepared object allocation");
#endif
  if(checkGc){fiStoForceGC();++gcChecks;}
  if(loop){if(own)resultCheck(out,e);else if(mpz_cmp(r,e))fail("GMP loop");}
  else if(prepared){
   if(own){
#ifdef AS11_OLD
    mpz_import(check,(op==5?oq:orr)->placec,-1,2,0,0,(op==5?oq:orr)->placev);if(mpz_cmp(check,e))fail("old prepared");
    if(op==5){mpz_import(check,orr->placec,-1,2,0,0,orr->placev);if(mpz_cmp(check,er))fail("old remainder");}
    if(orr->placev[orr->placea]!=0x5a71||oq->placev[oq->placea]!=0x5a71||oa->placev[oa->placea]!=0x5a71||ob->placev[ob->placea]!=0x5a71)fail("old guard");
    mpz_import(check,oa->placec,-1,2,0,0,oa->placev);if(mpz_cmp(check,x))fail("old x preservation");mpz_import(check,ob->placec,-1,2,0,0,ob->placev);if(mpz_cmp(check,y))fail("old y preservation");
#else
    if(op==30||op==32){memset(dest,0,n*8);for(unsigned long j=0;j<batch;j++)carry=op==30?mpn_addmul_1(dest,a,n,3):mpn_submul_1(dest,a,n,3);if(carry!=timedCarry)fail("row carry");}
    else if(op==31){carry=mpn_mul_1(dest,a,n,3);if(carry!=timedCarry)fail("overwrite row carry");}
    else {memset(dest,0,(n+m+4)*8);mpz_export(op==5?qq:dest,&used,-1,8,0,0,e);}
    for(size_t i=0;i<nr;i++)if(U(kGet(rr,W(i+2)))!=(op==5?0:dest[i])&&op!=5)fail("prepared digits");
    if(op==0){mpz_fdiv_q_2exp(check,e,64*n);if(timedCarry!=mpz_get_ui(check))fail("addition carry");}else if(op==1&&timedCarry)fail("subtraction borrow");
    if(op==5){memset(dest,0,(n+m+4)*8);mpz_export(dest,&used,-1,8,0,0,er);for(size_t i=0;i<nr;i++)if(U(kGet(rr,W(i+2)))!=dest[i])fail("remainder");for(size_t i=0;i<qn;i++)if(U(kGet(qa,W(i+2)))!=qq[i])fail("quotient");}
    FiWord arrays[]={aa,bb,rr,qa,ww};size_t lens[]={n,m,nr,qn,nw};for(int j=0;j<5;j++)for(size_t i=0;i<2;i++)if(U(kGet(arrays[j],W(i)))!=0x5a71||U(kGet(arrays[j],W(lens[j]+i+2)))!=0x5a71)fail("guard");
#endif
    #ifndef AS11_OLD
    for(size_t i=0;i<n;i++)if(U(kGet(aa,W(i+2)))!=a[i])fail("x preservation");for(size_t i=0;i<m;i++)if(U(kGet(bb,W(i+2)))!=b[i])fail("y preservation");
#endif
    if(sample&&bytes)fail("prepared allocation");
   }else if(op==30||op==32){mp_limb_t*ref=calloc(n,8);for(unsigned long j=0;j<batch;j++)carry=op==30?mpn_addmul_1(ref,a,n,3):mpn_submul_1(ref,a,n,3);if(memcmp(ref,dest,n*8)||carry!=timedCarry)fail("mpn row");free(ref);}
   else {mpz_import(check,op==5?n-m+1:op>=30?n:op==2?n+m:n,-1,8,0,0,op==5?qq:dest);if(op==0&&timedCarry)mpz_setbit(check,64*n);if(mpz_cmp(check,e))fail("mpn result");if(op==5){mpz_import(check,m,-1,8,0,0,dest);if(mpz_cmp(check,er))fail("mpn remainder");}}
  }else if(cmp){int c=(int64_t)carry,ref=mpz_cmp(x,y);if((batch-1)&1)ref=-ref;if((c>0)-(c<0)!=(ref>0)-(ref<0))fail("compare");int original=mpz_cmp(x,y);uint64_t expected=(batch&1)?(uint64_t)((original>0)-(original<0)):0;if(checksum!=expected)fail("comparison checksum");}
#ifndef AS11_OLD
  else if(radix){if(op==0)resultCheck(out,x);else {resultCheck(kFromDigits(W(k),converted),x);sink=U(kLength(converted));}}
#endif
  else if(text){if(op==0||op==16||op==2){if(own)resultCheck(out,x);else if(mpz_cmp(r,x))fail("parse");}else{
   char*p=string;int neg=*p=='-';p+=neg;
   if(own&&textBase!=10){char prefix[8];sprintf(prefix,"%ur",textBase);if(strncmp(p,prefix,strlen(prefix)))fail("text prefix");p+=strlen(prefix);}
   const char*ref=expectedText+(*expectedText=='-');if(strlen(p)!=strlen(ref))fail("format length");
   for(size_t i=0;p[i];i++){char c=p[i];if(c>='A'&&c<='F')c+='a'-'A';if(c!=ref[i])fail("format digits");}if(neg!=(*expectedText=='-'))fail("format sign");
  }}
  else if(serial){if(op==0){if(own)resultCheck(out,x);else if(mpz_cmp(r,x))fail("U16 construction");}
#ifdef AS11_OLD
   else if(own){if(used!=ucount||memcmp(borrowed,u16,ucount*2))fail("borrowed U16 extraction");}
#else
   else if(memcmp(uout,u16,ucount*2))fail("U16 extraction");
#endif
  }else if(bits){size_t position=k+((batch-1)&63),offset=position%64;uint64_t ref=mpz_getlimbn(x,position/64)>>offset;if(offset)ref|=mpz_getlimbn(x,position/64+1)<<(64-offset);if(op!=64)ref&=1;if(carry!=ref)fail("bit extraction");
   uint64_t full=0,tail=0;for(unsigned i=0;i<64;i++){size_t p=k+i,o=p%64;uint64_t v=mpz_getlimbn(x,p/64)>>o;if(o)v|=mpz_getlimbn(x,p/64+1)<<(64-o);if(op!=64)v&=1;full+=v;if(i<batch%64)tail+=v;}if(checksum!=full*(batch/64)+tail)fail("bit checksum");}
#if defined(ARENA_HAS_NATURAL) && !defined(AS11_OLD)
  else if(natural&&own){resultCheck(nAsInteger(out),e);if(op==5)resultCheck(nAsInteger(second),er);resultCheck(nAsInteger(naturalRoots[0]),x);resultCheck(nAsInteger(naturalRoots[1]),y);}
#endif
  else if(own){resultCheck(out,e);if(op==5)resultCheck(second,er);if(op==15){/* Bezout coefficients are not unique. */mpz_t ba,bb,cc;mpz_inits(ba,bb,cc,NULL);value(ba,second);value(bb,third);mpz_mul(ba,ba,x);mpz_addmul(ba,bb,y);if(mpz_cmp(ba,e))fail("Bezout");mpz_clears(ba,bb,cc,NULL);}}
  else {if(mpz_cmp(r,e)||(op==5&&mpz_cmp(s,er)))fail("GMP value");if(op==15){mpz_mul(check,s,x);mpz_addmul(check,t,y);if(mpz_cmp(check,e))fail("GMP Bezout");}}
  if(own&&!prepared){resultCheck(vx,x);resultCheck(vy,y);resultCheck(vz,z);}
#ifndef AS11_OLD
  if(own&&!prepared&&!loop&&!text&&!serial&&!bits&&!radix&&!cmp){
   Value observedOut=out,observedSecond=second;
#if defined(ARENA_HAS_NATURAL)
   if(natural){observedOut=nAsInteger(out);if(op==5)observedSecond=nAsInteger(second);}
#endif
   printf("META representation x=%d y=%d result=%d second=%d\n",(int)U(kImmediate(vx)),(int)U(kImmediate(vy)),(int)U(kImmediate(observedOut)),op==5?(int)U(kImmediate(observedSecond)):-1);
  }
#else
  if(own&&!prepared&&!loop&&!text&&!serial&&!bits&&!radix&&!cmp)
   printf("META representation x=%d y=%d result=%d second=%d\n",(int)(U(vx)&1),(int)(U(vy)&1),(int)(U(out)&1),op==5?(int)(U(second)&1):-1);
#endif
  {struct rusage u;getrusage(RUSAGE_SELF,&u);printf("%s %u %lu %"PRIu64" %lu %lu %"PRIu64" %"PRIu64" %ld %zu %ld\n",sample?"SAMPLE":"WARMUP",sample,batch,elapsed,bytes,ngc,gcount,gbytes,u.ru_maxrss,nw,objects);}
  if(!own&&!prepared&&text&&op!=0&&op!=16&&op!=2)free(string);
 }
 printf("META retentionGc=%d roots=%u checks=%u\n",checkGc,rootCount,gcChecks);
#ifndef AS11_OLD
 while(rootCount){struct RootSlot *slot=&rootSlots[--rootCount];stoRemoveRootRegion(slot->base,(char*)slot->base+slot->bytes);}
#endif
 puts("PASS independent result and storage checks");return 0;
}
