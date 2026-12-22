#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <gmp.h>
#include "replacement-entry.c"
#include "entry-init.h"
#include "bits-init.h"
#ifndef STRICT_ALLOC
#define STRICT_ALLOC 1
#endif
#define W(x) ((FiWord)(uintptr_t)(x))
#include "bits-exports.h"
extern void storageReset(void);
extern unsigned long storageCounts[32],stoBytesAlloc;
extern int INIT__0_rtexns(void);extern FiClos G_UGN5B_rtexns;
static unsigned long objects(void){unsigned long n=0;for(unsigned j=0;j<32;++j)n+=storageCounts[j];return n;}
int main(int argc,char**argv){INIT__0_rtexns();fiCall0(void,G_UGN5B_rtexns);fiInitialiseFpu();entryInitialize();bitsInitialize();
 unsigned checks=0;char text[8192];uint64_t start,n,expected;
 while(scanf("%8191s %llu %llu %llu",text,&start,&n,&expected)==4){mpz_t z;mpz_init_set_str(z,text,16);size_t count=0;uint16_t*data=calloc((mpz_sizeinbase(z,2)+15)/16,2);mpz_export(data,&count,-1,2,0,0,z);FiBox x=l11FromU16(W(mpz_sgn(z)<0),(FiArr)data,W(count)),natural=l11FromU16(W(0),(FiArr)data,W(count));size_t digits=(mpz_sgn(z)?mpz_sizeinbase(z,2):0)+63;digits/=64;
  FiWord array=l11BitsArray(W(digits+8));for(unsigned j=0;j<digits+8;++j)l11BitsPut(array,W(j),W(UINT64_C(0x123abcffff)));
  mpz_t a;mpz_init(a);mpz_abs(a,z);for(size_t j=0;j<digits;++j){l11BitsPut(array,W(j+3),W(mpz_get_ui(a)));mpz_fdiv_q_2exp(a,a,64);}FiWord span=l11BitsSpan(array,W(3),W(3+digits));
  if(argc>1){FiBool ok;FiWord e;fiVoidBlock(ok,e,{(void)l11IntegerBits(x,W(start),W(n));});if(ok)return 8;puts("PASS bits error");return 0;}
  /* All domains are warm before measuring the four actual call boundaries. */
  (void)l11IntegerBits(x,W(start),W(n));(void)l11NaturalBits(natural,W(start),W(n));(void)l11IncomingBits(span,W(start),W(n));(void)l11LocalBits(array,W(3),W(3+digits),W(start),W(n));
  storageReset();unsigned long before=stoBytesAlloc;uint64_t v[4];v[0]=(uintptr_t)l11IntegerBits(x,W(start),W(n));v[1]=(uintptr_t)l11NaturalBits(natural,W(start),W(n));v[2]=(uintptr_t)l11IncomingBits(span,W(start),W(n));v[3]=(uintptr_t)l11LocalBits(array,W(3),W(3+digits),W(start),W(n));
  if(STRICT_ALLOC&&(objects()||stoBytesAlloc!=before)){fprintf(stderr,"bits allocated %lu objects %lu bytes start=%llu count=%llu\n",objects(),stoBytesAlloc-before,start,n);return 3;}
  for(unsigned j=0;j<4;++j)if(v[j]!=expected){fprintf(stderr,"bits incorrect path=%u start=%llu count=%llu got=%llu expected=%llu\n",j,start,n,v[j],expected);return 4;}
  if(++checks%117==0)fiStoForceGC();free(data);mpz_clears(z,a,NULL);
 }
 printf("PASS magnitude bits %u cases, four call boundaries; allocation gate=%u\n",checks,STRICT_ALLOC);return 0;}
