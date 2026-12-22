// Read-only archived C++ difference-product control, matched cutoff/operands.
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <new>
#include <vector>
#include <gmp.h>
#include "multiply.h"
static unsigned long objects,bytes;
void *operator new(std::size_t n){++objects;bytes+=n;if(void*p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void *operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void*p)noexcept{std::free(p);}void operator delete[](void*p)noexcept{std::free(p);}
void operator delete(void*p,std::size_t)noexcept{std::free(p);}void operator delete[](void*p,std::size_t)noexcept{std::free(p);}
using U=mp_limb_t;using Span=smw::digit_span<U,64>;
static_assert(sizeof(U)==8 && GMP_NUMB_BITS==64 && GMP_NAIL_BITS==0);
using CM=smw::MultiplyClassical<U,64>;using KM=smw::MultiplyKaratsuba<U,64,40>;
static volatile U sink;
static U state;
static U random64(){U z=(state+=UINT64_C(0x9e3779b97f4a7c15));z=(z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);z=(z^(z>>27))*UINT64_C(0x94d049bb133111eb);return z^(z>>31);}
static U tick(){timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return U(t.tv_sec)*1000000000+t.tv_nsec;}
__attribute__((noinline)) static void product(int alg,Span r,Span x,Span y,Span w){if(alg)KM::setMul(r,x,y,w);else CM::setMul(r,x,y,w);}
int main(int argc,char**argv){
 if(argc!=4)return 2;size_t n=std::strtoul(argv[1],0,0),m=std::strtoul(argv[2],0,0);int samples=std::atoi(argv[3]);if(!n||!m)return 3;
 size_t nr=n+m;std::vector<U>a(n),b(m),expected(nr),r(nr+4,71),w(KM::mul_workSizeNeeded(n,m)+4,71);
 state=UINT64_C(0x79bd135468ace024)+n*37+m*113;for(auto&v:a)v=random64();for(auto&v:b)v=random64();
 if(n>=m)mpn_mul(expected.data(),a.data(),n,b.data(),m);else mpn_mul(expected.data(),b.data(),m,a.data(),n);
 size_t it=2000000/(n*m);if(it>20000)it=20000;if(!it)it=1;
 for(int s=-1;s<samples;++s)for(int turn=0;turn<3;++turn){int kind=(turn+s+3)%3;if(kind==0&&n>1024)continue;
  size_t nw=kind==0?0:KM::mul_workSizeNeeded(n,m);std::fill(w.begin(),w.end(),71);objects=bytes=0;U t=tick();
  for(size_t j=0;j<it;++j){if(kind<2)product(kind,Span(nr,r.data()+2),Span(n,a.data()),Span(m,b.data()),Span(nw,w.data()+2));else if(n>=m)mpn_mul(r.data()+2,a.data(),n,b.data(),m);else mpn_mul(r.data()+2,b.data(),m,a.data(),n);sink=r[2];}
  U elapsed=tick()-t;if(objects||bytes||std::memcmp(r.data()+2,expected.data(),nr*8)||r[0]!=71||r[1]!=71||r[nr+2]!=71||r[nr+3]!=71||w[0]!=71||w[1]!=71||w[nw+2]!=71||w[nw+3]!=71){std::fprintf(stderr,"FAIL kind %d sample %d allocation %lu/%lu result %d workspace guards %lu/%lu\n",kind,s,objects,bytes,std::memcmp(r.data()+2,expected.data(),nr*8),(unsigned long)w[nw+2],(unsigned long)w[nw+3]);return 4;}
  if(s>=0)std::printf("CPP %d %d %zu %llu %lu %lu %zu\n",kind,s,it,(unsigned long long)elapsed,objects,bytes,nw);
 }
 std::puts("PASS archived mathematical results, workspace guards, zero allocations");return 0;
}
