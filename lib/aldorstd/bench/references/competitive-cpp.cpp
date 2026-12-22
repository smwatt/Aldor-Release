// Archived templates are used unchanged. This adapter only prepares, times and
// verifies their public/prepared operations. C++23 matches the archive Makefile.
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <new>
#include <sstream>
#include <string>
#include <vector>
#include <sys/resource.h>
#include <gmp.h>
#include "bigint.h"
static unsigned long allocations,allocatedBytes;
void* operator new(std::size_t n){++allocations;allocatedBytes+=n;if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void *p) noexcept{std::free(p);}void operator delete[](void *p) noexcept{std::free(p);}
void operator delete(void *p,std::size_t) noexcept{std::free(p);}void operator delete[](void *p,std::size_t) noexcept{std::free(p);}
using Z=smw::BigInt<uint64_t,64>;using S=smw::digit_span<uint64_t,64>;
using CM=smw::MultiplyClassical<uint64_t,64>;using KM=smw::MultiplyKaratsuba<uint64_t,64,32>;
using NM=smw::MultiplyFFT<uint64_t,64>;using AM=smw::MultiplyThreeWayBlended<uint64_t,64>;
using CD=smw::DivideClassical<uint64_t,64>;
static volatile uint64_t observed;
static uint64_t now(){timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static std::vector<uint64_t> words(mpz_t x){std::vector<uint64_t> a((mpz_sizeinbase(x,2)+63)/64);size_t n=0;mpz_export(a.data(),&n,-1,8,0,0,x);a.resize(n);return a;}
static bool equal(const Z &x,mpz_t y){auto a=std::vector<uint64_t>(x.spanSize());x.spanFill(S(a.size(),a.data()));mpz_t z;mpz_init(z);mpz_import(z,a.size(),-1,8,0,0,a.data());if(x.sign()<0)mpz_neg(z,z);bool ok=mpz_cmp(z,y)==0;mpz_clear(z);return ok;}
__attribute__((noinline)) static Z operation(unsigned op,const Z x,const Z y,unsigned long k,unsigned algorithm){
 switch(op){case 0:return x+y;case 1:return x-y;case 2:
  if(algorithm==1)return Z::mulByAlgorithm<KM>(x,y);
  if(algorithm==2)return Z::mulByAlgorithm<NM>(x,y);
  if(algorithm==3)return Z::mulByAlgorithm<AM>(x,y);
  return x*y;
 case 3:return x.quo(y);case 4:return x.rem(y);case 6:return x.gcd(y);case 7:return x^unsigned(k);
 default:std::abort();}
}
static size_t size(unsigned alg,size_t n,size_t m){return alg==0?CM::mul_workSizeNeeded(n,m):alg==1?KM::mul_workSizeNeeded(n,m):alg==2?NM::mul_workSizeNeeded(n,m):AM::mul_workSizeNeeded(n,m);}
__attribute__((noinline)) static void product(unsigned alg,S r,S x,S y,S w){if(alg==0)CM::setMul(r,x,y,w);else if(alg==1)KM::setMul(r,x,y,w);else if(alg==2)NM::setMul(r,x,y,w);else AM::setMul(r,x,y,w);}
int main(int argc,char **argv){
 unsigned algorithm=argc>1?std::strtoul(argv[1],0,0):3,prepared=argc>2?std::strtoul(argv[2],0,0):0;
 unsigned op,samples,it,mask;unsigned long k;size_t cap;if(std::scanf("%u %lu %u %u %u %zu",&op,&k,&samples,&it,&mask,&cap)!=6)return 1;
 std::vector<char> sx(cap),sy(cap),sz(cap),se(cap);if(std::scanf("%s %s %s %s",sx.data(),sy.data(),sz.data(),se.data())!=4)return 2;
 if(!((op<=7)||op==13)){std::printf("SKIP unsupported archived operation %u\n",op);return 0;}
 if(prepared&&op!=2&&op!=5){std::printf("SKIP prepared operation %u\n",op);return 0;}
 mpz_t x,y,e,remainder;mpz_inits(x,y,e,remainder,nullptr);mpz_set_str(x,sx.data(),16);mpz_set_str(y,sy.data(),16);mpz_set_str(e,se.data(),16);if(op==5)mpz_tdiv_r(remainder,x,y);
 auto a=words(x),b=words(y);Z X(S(a.size(),a.data())),Y(S(b.size(),b.data()));
 if(mpz_sgn(x)<0){Z v=-X;X.release();X=v;}if(mpz_sgn(y)<0){Z v=-Y;Y.release();Y=v;}
 size_t nr=op==2?a.size()+b.size():a.size()-b.size()+1,nw=op==2?size(algorithm,a.size(),b.size()):CD::div_workSizeNeeded(a.size(),b.size());
 std::vector<uint64_t> r((op==2||op==5)?nr+4:4,71),s(b.size()+4,71),work(nw+4,71);
 Z out=X,outR=Y;int cmpResult=0;
 for(unsigned sample=0;sample<=samples;++sample){
  allocations=allocatedBytes=0;uint64_t start=now();
  for(unsigned j=0;j<it;++j){
   if(prepared){if(op==2)product(algorithm,S(nr,r.data()+2),S(a.size(),a.data()),S(b.size(),b.data()),S(nw,work.data()+2));else CD::div(S(nr,r.data()+2),S(b.size(),s.data()+2),S(a.size(),a.data()),S(b.size(),b.data()),S(nw,work.data()+2));observed=r[2];}
   else if(op==13){cmpResult=cmp(X,Y);observed=cmpResult;}
   else if(op==5){auto qr=X.div(Y);observed=qr.first.spanSize();if(j+1==it){out=qr.first;outR=qr.second;}else{qr.first.releaseIfNEq(X,Y);qr.second.releaseIfNEq(X,Y);}}
   else {Z v=operation(op,X,Y,k,algorithm);observed=v.spanSize();if(j+1==it)out=v;else v.releaseIfNEq(X,Y);}
  }
  uint64_t elapsed=now()-start;auto ac=allocations,ab=allocatedBytes;
  if(prepared){
   Z check(S(nr,r.data()+2));if(!equal(check,e))return 3;check.release();
   if(op==5){Z rem(S(b.size(),s.data()+2));if(!equal(rem,remainder))return 4;rem.release();}
   if(r[0]!=71||r[1]!=71||r[nr+2]!=71||r[nr+3]!=71||work[0]!=71||work[1]!=71||work[nw+2]!=71||work[nw+3]!=71)return 5;
   if(ac||ab){std::fprintf(stderr,"prepared allocation %lu/%lu\n",ac,ab);return 6;}
  }else if(op==13){if(cmpResult!=mpz_get_si(e))return 7;}
  else {if(!equal(out,e)){std::fprintf(stderr,"incorrect archived result\n");return 8;}if(op==5&&!equal(outR,remainder))return 9;out.releaseIfNEq(X,Y);if(op==5)outR.releaseIfNEq(X,Y);}
  if(sample){rusage usage;getrusage(RUSAGE_SELF,&usage);std::printf("%u %u %u %u %lu %lu %lu %zu %ld\n",algorithm,prepared,sample-1,it,static_cast<unsigned long>(elapsed),ac,ab,nw,usage.ru_maxrss);}
 }
 return 0;
}
