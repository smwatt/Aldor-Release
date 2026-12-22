/* B41.0a: current native adapter invariants, strict C99 on the actual target. */
#include "foam_c.h"
#include <stdio.h>

static unsigned checks;
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"B41.0a native: %s\n",#x); return 1; } ++checks; } while (0)

int main(void)
{
    FoamBoxWord box; int64_t decoded;
    CHECK(sizeof(FiWord)==sizeof(void *));
    CHECK(sizeof(FiBool)==sizeof(FiWord));
    CHECK(sizeof(FiBox)==sizeof(FiWord));
    CHECK(sizeof(FiBits1)==1 && sizeof(FiBits2)==1 && sizeof(FiBits4)==1);
    CHECK(sizeof(FiBits8)==1 && sizeof(FiBits16)==2 && sizeof(FiBits32)==4);
    CHECK(sizeof(FiBits64)==8 && sizeof(FiBits128)==16);
    CHECK(fiBits1Value(255)==1 && fiBits2Value(255)==3 && fiBits4Value(255)==15);
    CHECK(fiBitsBooleanValue((FiBool)0)==0 && fiBitsBooleanValue((FiBool)1)==1);
    CHECK(foamBoxOfIData(-17,&box)==FOAM_BOX_OK);
    CHECK(foamBoxAsIData(box,&decoded) && decoded==-17);
    printf("%u\n",checks);
    return 0;
}
