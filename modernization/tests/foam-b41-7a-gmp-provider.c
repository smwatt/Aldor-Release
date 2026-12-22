/* B41.7a focused explicit Foreign C provider, not a FOAM integer primitive.
 * Handles own GMP objects. Arithmetic never mutates published operands.
 * The focused Aldor client releases every handle explicitly; this is not a
 * production GC/finalizer integration or a GMP replacement for the digit loop. */
#include "foam_c.h"
#include <gmp.h>
#include <stdlib.h>
#include <string.h>
_Static_assert(sizeof(FiWord)==8,"focused GMP provider requires native64 IntW");
typedef struct {mpz_t value;} GmpInteger;
static unsigned long live_handles;
unsigned long b7GmpLiveHandles(void){return live_handles;}
FiBool fiGmpProviderAvailable(void){return gmp_version&&gmp_version[0]!=0;}
static GmpInteger *fresh(void){GmpInteger *p=malloc(sizeof(*p));if(!p)abort();mpz_init(p->value);++live_handles;return p;}
FiPtr b7GmpFromIntW(FiBits64 bits){
    GmpInteger *p=fresh();uint64_t magnitude=(bits>>63)?(uint64_t)0-bits:bits;
    mpz_import(p->value,1,1,sizeof magnitude,0,0,&magnitude);
    if(bits>>63)mpz_neg(p->value,p->value);return p;
}
FiPtr b7GmpAdd(FiPtr aa,FiPtr bb){GmpInteger *p=fresh(),*a=aa,*b=bb;mpz_add(p->value,a->value,b->value);return p;}
FiPtr b7GmpMul(FiPtr aa,FiPtr bb){GmpInteger *p=fresh(),*a=aa,*b=bb;mpz_mul(p->value,a->value,b->value);return p;}
void b7GmpRelease(FiPtr pp){GmpInteger *p=pp;if(p){mpz_clear(p->value);free(p);--live_handles;}}
/* Test oracle boundary: direct comparison with an independently supplied decimal. */
int b7GmpEqualsDecimal(FiPtr pp,const char *decimal){
    mpz_t expected;mpz_init(expected);int ok=mpz_set_str(expected,decimal,10)==0&&mpz_cmp(((GmpInteger*)pp)->value,expected)==0;mpz_clear(expected);return ok;
}
