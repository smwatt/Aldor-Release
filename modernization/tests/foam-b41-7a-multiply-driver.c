#include "foam_c.h"
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern FiBox b417Make(FiBool,uint64_t,FiArr),b417Small(uint64_t),b417Add(FiBox,FiBox),b417Mul(FiBox,FiBox);
extern uint64_t b417Count(FiBox),b417Digit(FiBox,uint64_t);
extern FiBool b417Neg(FiBox);
extern FiWord b7New(uint64_t),b7Read(FiWord),b7Sub(FiWord,uint64_t,uint64_t);
extern uint64_t b7Get(FiWord,uint64_t),b7Row(FiWord,uint64_t,FiWord),b7Aug(FiWord,FiWord,FiWord);
extern void b7Put(FiWord,uint64_t,uint64_t),b7Set(FiWord,FiWord,FiWord);
static size_t checks;
static void require(int b){if(!b){fprintf(stderr,"failed after %zu checks\n",checks);abort();}checks++;}
static uint64_t *digits(size_t n){uint64_t*p=malloc((n+1)*8);if(!p)abort();for(size_t i=0;i<n;i++)if(scanf("%"SCNx64,p+i)!=1)abort();return p;}
static void verify(FiBox a,int s,size_t n,uint64_t*d){require(b417Count(a)==n);require(b417Neg(a)==s);for(size_t i=0;i<n;i++)require(b417Digit(a,i)==d[i]);}
static FiWord span(size_t n,uint64_t*d){FiWord s=b7New(n);for(size_t i=0;i<n;i++)b7Put(s,i,d[i]);return s;}
static FiWord run_tests(int argc,char**argv){
 fiInitialiseFpu();
 if(argc>1){
  if(!strcmp(argv[1],"capacity")){FiWord r=b7New(1),x=b7Read(b7New(1));b7Set(r,x,x);}
  else if(!strcmp(argv[1],"overflow"))b7New(UINT64_MAX);
  else if(!strcmp(argv[1],"subspan"))b7Sub(b7New(2),2,1);
  else if(!strcmp(argv[1],"row"))b7Row(b7New(1),0,b7Read(b7New(2)));
  return 17; /* valid failure must halt before this sentinel */
 }
 size_t nc;if(scanf("%zu",&nc)!=1)return 2;
 for(size_t k=0;k<nc;k++){
  int sa,sb,sr,alias;size_t na,nb,nr;
  if(scanf("%d%zu%d%zu%d%zu%d",&sa,&na,&sb,&nb,&sr,&nr,&alias)!=7)abort();
  uint64_t*a=digits(na),*b=digits(nb),*r=digits(nr);
  FiBox x=b417Make(sa,na,(FiArr)a),y=alias?x:b417Make(sb,nb,(FiArr)b),z=b417Mul(x,y);
  if(k%7==0)fiStoForceGC();
  verify(z,sr,nr,r);verify(x,sa,na,a);verify(y,sb,nb,b);
  free(a);free(b);free(r);
 }
 size_t ns;if(scanf("%zu",&ns)!=1)abort();
 for(size_t k=0;k<ns;k++){
  size_t nx,ny,nr;uint64_t carry;if(scanf("%zu%zu%zu%"SCNx64,&nx,&ny,&nr,&carry)!=4)abort();
  uint64_t*x=digits(nx),*y=digits(ny),*init=digits(nr),*expected=digits(nr),*aug=digits(nr);
  FiWord xs=span(nx,x),ys=span(ny,y),r=span(nr,init),a=span(nr,init),xr=b7Read(xs),yr=b7Read(ys);
  if(k%5==0)fiStoForceGC();
  b7Set(r,xr,yr);require(b7Aug(a,xr,yr)==carry);
  for(size_t i=0;i<nr;i++){require(b7Get(r,i)==expected[i]);require(b7Get(a,i)==aug[i]);}
  for(size_t i=0;i<nx;i++)require(b7Get(xs,i)==x[i]);for(size_t i=0;i<ny;i++)require(b7Get(ys,i)==y[i]);
  free(x);free(y);free(init);free(expected);free(aug);
 }
 /* Full-range rows and exact destination/source alias use independent128-bit oracle. */
 uint64_t seed=417;for(size_t n=0;n<129;n++)for(size_t pass=0;pass<4;pass++){
  uint64_t *a=malloc((n+1)*8),*b=malloc((n+1)*8),x;
  for(size_t i=0;i<n;i++){seed=seed*6364136223846793005ULL+1;a[i]=pass==0?UINT64_MAX:seed;seed=seed*6364136223846793005ULL+1;b[i]=pass==0?UINT64_MAX:seed;}
  seed=seed*6364136223846793005ULL+1;x=pass==0?UINT64_MAX:seed;FiWord r=span(n,a),y=pass==2?b7Read(r):b7Read(span(n,b));
  uint64_t c=0;for(size_t i=0;i<n;i++){__uint128_t t=(__uint128_t)x*(pass==2?a[i]:b[i])+a[i]+c;a[i]=(uint64_t)t;c=(uint64_t)(t>>64);}
  require(b7Row(r,x,y)==c);for(size_t i=0;i<n;i++)require(b7Get(r,i)==a[i]);free(a);free(b);
 }
 FiBox minimum=b417Small((uint64_t)INT64_MIN),one=b417Small(1);uint64_t d=1ULL<<63;verify(b417Mul(minimum,one),1,1,&d);
 printf("%zu multiplication checks passed\n",checks);return 0;
}

int main(int argc,char**argv){
 extern long mainArgc;extern char**mainArgv;mainArgc=argc;mainArgv=argv;
 FiBool flag;FiWord exception,unused;
 fiBlock(flag,unused,exception,run_tests(argc,argv));
 if(!flag){fiUnhandledException(exception);return 2;}
 return 0;
}
