/* Benchmark-only declarations of the installed portable BInt ABI.
 * Provenance: v1.5.1:distro/aldor/src/{bigint.h,axlport.h,cport.h}.
 * No arithmetic implementation is copied or substituted. The build probe and
 * every prepared result check verify the representation before timing it.
 * Native ARM64 only; library digit width is independently 16 bits. */
#include <stddef.h>
typedef struct AS11OldBInt {
 int isNeg; unsigned long placea,placec; unsigned short placev[1];
} *OldBInt;
typedef char check_old_digits[(sizeof(unsigned short)==2)?1:-1];
typedef char check_old_layout[(offsetof(struct AS11OldBInt,placev)==24)?1:-1];
extern OldBInt bintAllocPlaces(unsigned long);
extern void bintFree(OldBInt);
extern void iintPlus(OldBInt,OldBInt,OldBInt);
extern void iintMinus(OldBInt,OldBInt,OldBInt);
extern void iintTimes(OldBInt,OldBInt,OldBInt);
extern void iintDivide(OldBInt,OldBInt,OldBInt,OldBInt);
extern void bintToPlacevS(OldBInt,int*,unsigned short**);
