#include "foam_c.h"
#include <assert.h>
#include <stdio.h>
extern FiBool b417NarrowChecks(void);
extern FiBits1 b417Int1(FiBits1),b417Nat1(FiBits1);
extern FiBits2 b417Int2(FiBits2),b417Nat2(FiBits2);
extern FiBits4 b417Int4(FiBits4),b417Nat4(FiBits4);
extern FiBits8 b417Int8(FiBits8),b417Nat8(FiBits8);
int main(void){unsigned checks=0;assert(b417NarrowChecks()==1);++checks;
for(unsigned x=0;x<(1u<<1);++x){assert(b417Int1((FiBits1)x)==x);assert(b417Nat1((FiBits1)x)==x);checks+=2;}
for(unsigned x=0;x<(1u<<2);++x){assert(b417Int2((FiBits2)x)==x);assert(b417Nat2((FiBits2)x)==x);checks+=2;}
for(unsigned x=0;x<(1u<<4);++x){assert(b417Int4((FiBits4)x)==x);assert(b417Nat4((FiBits4)x)==x);checks+=2;}
for(unsigned x=0;x<(1u<<8);++x){assert(b417Int8((FiBits8)x)==x);assert(b417Nat8((FiBits8)x)==x);checks+=2;}
printf("%u narrow Aldor checks passed\n",checks);return 0;}
