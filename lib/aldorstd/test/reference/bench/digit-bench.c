#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "digit-code.c"
MINI_DECLARATIONS
extern FiWord b7New(FiWord),b7Read(FiWord),b7Sub(FiWord,FiWord,FiWord),b7Get(FiWord,FiWord);
extern void b7Put(FiWord,FiWord,FiWord);
extern uint64_t b417a_c_row(uintptr_t,uint64_t,uintptr_t);
extern uint64_t b417a_c_mul(uintptr_t,uintptr_t,uintptr_t,int);
#define W(x) ((FiWord)(uintptr_t)(x))
static uint64_t ticks(void){struct timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
struct view {uintptr_t data;size_t start,count;};
static uint64_t *digits(struct view s){return (uint64_t*)s.data+1+s.start;}
/* Elementary C controls mirror the archived double_digit/digit_span equations. */
static uint64_t elementary(int op,uint64_t*r,const uint64_t*x,const uint64_t*y,size_t n,uint64_t d,uint64_t c){
 if(op==5){for(size_t i=n;i-->0;){__uint128_t a=((__uint128_t)c<<64)|r[i];r[i]=a/d;c=a%d;}return c;}
 for(size_t i=0;i<n;++i){
  if(op==0){uint64_t a=x[i],t=a+y[i],u=t+c;r[i]=u;c=(t<a)+(u<t);}
  else if(op==1){uint64_t a=x[i],t=a-y[i],u=t-c;r[i]=u;c=(a<y[i])+(t<c);}
  else if(op==2){__uint128_t a=(__uint128_t)r[i]*d+c;r[i]=a;c=a>>64;}
  else if(op==3){__uint128_t a=(__uint128_t)x[i]*d+r[i]+c;r[i]=a;c=a>>64;}
  else {__uint128_t p=(__uint128_t)x[i]*d;uint64_t lo=p,hi=p>>64,t=r[i]-lo,u=t-c;c=hi+(r[i]<lo)+(t<c);r[i]=u;}
 }return c;
}
static volatile uintptr_t sink;
/* Keep the C digit control generic, like the separately compiled Aldor callee. */
static volatile uint64_t runtimeDigit=UINT64_C(0xffffffffffffffc5);
int main(void){
 fiInitialiseFpu();DIGIT_INIT();DIGIT_INITIALIZE;MINI_INIT();MINI_INITIALIZE;
 FiClos fn[]={DIGIT_CLOSURES};FiClos mini[]={MINI_CLOSURES};
 const size_t sizes[]={4,64,1024};
 const size_t products[][2]={{4,4},{32,32},{128,128},{4,256},{128,4}};
 for(unsigned test=0;test<28;++test){
  int op;size_t n,m,nr;
  if(test<18){op=test/3;n=sizes[test%3];m=n;nr=n;}
  else {op=6+(test-18)/5;n=products[(test-18)%5][0];m=products[(test-18)%5][1];nr=n+m;}
  size_t units=op>=6?n*m:n;
  unsigned iterations=(unsigned)(2000000/(units?units:1));if(iterations<25)iterations=25;if(iterations>100000)iterations=100000;
  const uint64_t d=runtimeDigit,cin=op==5?d-1:0;
  const size_t rs=3,xs=5,ys=7;
  FiWord ra=digitArray(W(rs+nr+3)),xa=digitArray(W(xs+n+3)),ya=digitArray(W(ys+m+3));
  FiWord mr=b7New(W(rs+nr+3)),mx=b7New(W(xs+n+3)),my=b7New(W(ys+m+3));
  uint64_t *rg=calloc(rs+nr+4,8),*xg=calloc(xs+n+4,8),*yg=calloc(ys+m+4,8),*expected=calloc(rs+nr+4,8);
  if(!rg||!xg||!yg||!expected)return 2;
  for(size_t i=0;i<xs+n+3;++i){uint64_t v=UINT64_C(0x9123456789abcdef)+i*37;digitPut(xa,W(i),W(v));b7Put(mx,W(i),W(v));xg[1+i]=v;}
  for(size_t i=0;i<ys+m+3;++i){uint64_t v=UINT64_C(0x7123456789abcdef)+i*71;digitPut(ya,W(i),W(v));b7Put(my,W(i),W(v));yg[1+i]=v;}
  FiWord empty=digitRW(ra,W(rs),W(rs));
  FiWord r=digitRW(ra,W(rs),W(rs+nr)),x=digitRO(xa,W(xs),W(xs+n)),y=digitRO(ya,W(ys),W(ys+m));
  FiWord rmini=b7Sub(mr,W(rs),W(nr)),xmini=b7Read(b7Sub(mx,W(xs),W(n))),ymini=b7Read(b7Sub(my,W(ys),W(m)));
  struct view cr={(uintptr_t)rg,rs,nr},cx={(uintptr_t)xg,xs,n},cy={(uintptr_t)yg,ys,m},er={(uintptr_t)expected,rs,nr};
  for(int sample=0;sample<3;++sample)for(int order=0;order<3;++order){
   int provider=(order+sample)%3;
   if(provider==1&&op!=3&&op<6)continue; /* No public allocation-free Mini equivalent. */
   for(size_t i=0;i<rs+nr+3;++i){uint64_t v=i<rs||i>=rs+nr?UINT64_C(0xa5a5a5a5a5a5a5a5):(op==2||op==5?UINT64_C(0x823456789abcdef0)+i:0);digitPut(ra,W(i),W(v));b7Put(mr,W(i),W(v));rg[1+i]=expected[1+i]=v;}
   /* One untimed call resolves any lazy closure; restore destinations after it. */
   if(provider==0){if(op==0)sink=fiCall(FiWord,fn[op],r,x,y,W(0));else if(op==1)sink=fiCall(FiWord,fn[op],r,x,y,W(0));else if(op==2||op==5)sink=fiCall(FiWord,fn[op],r,W(d),W(cin));else if(op==3||op==4)sink=fiCall(FiWord,fn[op],r,x,W(d),W(0));else if(op==6)fiCall(void,fn[op],r,x,y,empty);else sink=fiCall(FiWord,fn[op],r,x,y,empty);}
   else if(provider==1){if(op==3)sink=fiCall(FiWord,mini[0],rmini,W(d),xmini);else if(op==6)fiCall(void,mini[1],rmini,xmini,ymini);else sink=fiCall(FiWord,mini[2],rmini,xmini,ymini);}
   for(size_t i=0;i<nr;++i){uint64_t v=op==2||op==5?UINT64_C(0x823456789abcdef0)+rs+i:0;digitPut(ra,W(rs+i),W(v));b7Put(mr,W(rs+i),W(v));}
   uint64_t begin=ticks();
   for(unsigned it=0;it<iterations;++it){
    if(provider==0){if(op==0||op==1)sink=fiCall(FiWord,fn[op],r,x,y,W(0));else if(op==2||op==5)sink=fiCall(FiWord,fn[op],r,W(d),W(cin));else if(op==3||op==4)sink=fiCall(FiWord,fn[op],r,x,W(d),W(0));else if(op==6)fiCall(void,fn[op],r,x,y,empty);else sink=fiCall(FiWord,fn[op],r,x,y,empty);}
    else if(provider==1){if(op==3)sink=fiCall(FiWord,mini[0],rmini,W(d),xmini);else if(op==6)fiCall(void,mini[1],rmini,xmini,ymini);else sink=fiCall(FiWord,mini[2],rmini,xmini,ymini);}
    else if(op>=6)sink=b417a_c_mul((uintptr_t)&cr,(uintptr_t)&cx,(uintptr_t)&cy,op==7);
    else if(op==3)sink=b417a_c_row((uintptr_t)&cr,d,(uintptr_t)&cx);
    else sink=elementary(op,digits(cr),digits(cx),digits(cy),nr,d,cin);
   }
   uint64_t elapsed=ticks()-begin;
   for(unsigned it=0;it<iterations;++it){if(op>=6)(void)b417a_c_mul((uintptr_t)&er,(uintptr_t)&cx,(uintptr_t)&cy,op==7);else if(op==3)(void)b417a_c_row((uintptr_t)&er,d,(uintptr_t)&cx);else(void)elementary(op,digits(er),digits(cx),digits(cy),nr,d,cin);}
   uint64_t checksum=0;
   for(size_t i=0;i<rs+nr+3;++i){uint64_t got=provider==0?(uintptr_t)digitGet(ra,W(i)):provider==1?(uintptr_t)b7Get(mr,W(i)):rg[1+i];if(got!=expected[1+i]){fprintf(stderr,"FAIL bench op%d provider%d index%zu\n",op,provider,i);return 3;}checksum^=got;}
   printf("%d %zu %zu %d %d %u %" PRIu64 " %" PRIu64 "\n",op,n,m,provider,sample,iterations,elapsed,checksum);
  }
  free(rg);free(xg);free(yg);free(expected);
 }
 return 0;
}
