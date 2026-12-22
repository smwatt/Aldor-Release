#include "foam_c.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
extern FiBox b417Make(FiBool,uint64_t,FiArr),b417Small(uint64_t),b417Add(FiBox,FiBox),b417Mul(FiBox,FiBox),b417Words(uint64_t,uint64_t);
extern uint64_t b417Count(FiBox),b417Digit(FiBox,uint64_t);
extern FiBool b417Neg(FiBox);
static size_t checks;
static void check(int b){if(!b){fprintf(stderr,"BigInt immediate check %zu failed\n",checks);abort();}checks++;}
static uint64_t *digits(size_t n){uint64_t*p=malloc((n+1)*8);if(!p)abort();for(size_t i=0;i<n;i++)check(scanf("%"SCNx64,p+i)==1);return p;}
static void verify(FiBox x,int sign,size_t n,uint64_t*d){check(b417Count(x)==n);check(b417Neg(x)==sign);for(size_t i=0;i<n;i++)check(b417Digit(x,i)==d[i]);}
int main(int argc,char**argv){
 extern long mainArgc;extern char**mainArgv;mainArgc=argc;mainArgv=argv;fiInitialiseFpu();
 size_t nc;check(scanf("%zu",&nc)==1);
 for(size_t k=0;k<nc;k++){
  int op,sa,sb,sr,immediate;size_t na,nb,nr;
  check(scanf("%d%d%zu%d%zu%d%zu%d",&op,&sa,&na,&sb,&nb,&sr,&nr,&immediate)==8);
  uint64_t*a=digits(na),*b=digits(nb),*r=digits(nr);
  FiBox x=b417Make(sa,na,(FiArr)a),y=b417Make(sb,nb,(FiArr)b);
  FiBox z=op?b417Mul(x,y):b417Add(x,y);
  if(k%11==0)fiStoForceGC();
  verify(x,sa,na,a);verify(y,sb,nb,b);verify(z,sr,nr,r);
  check(fiIsBoxIDataInline(z)==immediate);
  if(!immediate)check(FI_BOX_FN_IS(Gar)(z));
  free(a);free(b);free(r);
 }
 size_t nw;check(scanf("%zu",&nw)==1);
 for(size_t k=0;k<nw;k++){
  uint64_t hi,lo;int sign,immediate;size_t n;
  check(scanf("%"SCNx64"%"SCNx64"%d%zu%d",&hi,&lo,&sign,&n,&immediate)==5);
  uint64_t *d=digits(n);FiBox r=b417Words(hi,lo);verify(r,sign,n,d);
  check(fiIsBoxIDataInline(r)==immediate);free(d);
 }
 int64_t edge[]={INT64_MIN,INT64_MIN+1,INT32_MIN,-1,0,1,INT32_MAX,INT64_MAX};
 for(size_t i=0;i<sizeof(edge)/sizeof(*edge);i++){
  uint64_t u=(uint64_t)edge[i],mag=edge[i]<0?0-u:u;
  FiBox x=b417Small(u);verify(x,edge[i]<0,mag!=0,&mag);
 }
 printf("%zu Aldor immediate checks passed\n",checks);return 0;
}
