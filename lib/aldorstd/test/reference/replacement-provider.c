/* Experimental native64 island. The installed FiBInt C spelling remains a
 * pointer; these explicit bit-carrier bridges are NOT a production ABI change.
 * Every value on this link island is a Box, including foundational literals.
 * No old BInt object is accepted or converted. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <execinfo.h>
#include "replacement-entry.c"
#include "entry-init.h"
#define W(x) ((FiWord)(uintptr_t)(x))
#define BOX(x) ((FiBox)(uintptr_t)(x))
#define B(x) ((FiBInt)(uintptr_t)(x))
static unsigned providerState;
unsigned long replacementEarlyConstructors,replacementInitCalls,replacementRepeatedInit;
static void needReady(void){if(providerState!=2){fprintf(stderr,"PROVIDER NOT READY: state %u\n",providerState);abort();}}
static FiBInt unary(unsigned op,FiBInt x,FiSInt k){FiBox a,b;needReady();l11CompatOp(W(op),BOX(x),BOX(x),BOX(x),W(k),&a,&b);return B(a);}
static FiBInt binary(unsigned op,FiBInt x,FiBInt y,FiBInt z,FiSInt k){FiBox a,b;needReady();l11CompatOp(W(op),BOX(x),BOX(y),BOX(z),W(k),&a,&b);return B(a);}
void replacementInitialize(void){
 if(providerState==2){++replacementRepeatedInit;return;}
 if(providerState){fputs("recursive provider initialization\n",stderr);abort();}
 providerState=1;entryInitialize();providerState=2;
}
/* tblGlobalsInit may reach this before any Aldor exports exist. No reentry. */
void fiBIntInit(void){++replacementInitCalls;}
FiBInt fiBIntFrInt(long x){
 if(providerState!=2){FiBox b;FiBool ok;fiTryBoxIDataInline(W(x),&b,&ok);if(ok){++replacementEarlyConstructors;return B(b);}fprintf(stderr,"non-immediate literal %ld before provider ready, state=%u\n",x,providerState);void*bt[32];int n=backtrace(bt,32);backtrace_symbols_fd(bt,n,2);abort();}
 return B(l11Word(W(x)));
}
FiBInt fiBInt0(void){return fiBIntFrInt(0);}FiBInt fiBInt1(void){return fiBIntFrInt(1);}
FiBInt fiBIntNew(long x){return fiBIntFrInt(x);}FiBInt fiSIntToBInt(FiSInt x){return fiBIntFrInt(x);}
FiBInt fiBIntFrPlacev(int neg,unsigned long n,FiBIntS*a){needReady();return B(l11FromU16(W(neg), (FiArr)a,W(n)));}
FiBool fiBIntIsSingle(FiBInt x){needReady();return (uintptr_t)l11CompatInfo(W(0),BOX(x),W(0));}
FiSInt fiBIntToSInt(FiBInt x){needReady();return (intptr_t)l11CompatInfo(W(4),BOX(x),W(0));}
FiBool fiBIntIsZero(FiBInt x){needReady();return l11Compare(BOX(x),BOX(fiBInt0()))==W(0);}
FiBool fiBIntIsNeg(FiBInt x){needReady();return (intptr_t)l11Compare(BOX(x),BOX(fiBInt0()))<0;}
FiBool fiBIntIsPos(FiBInt x){needReady();return (intptr_t)l11Compare(BOX(x),BOX(fiBInt0()))>0;}
FiBool fiBIntIsOdd(FiBInt x){needReady();return (uintptr_t)l11CompatInfo(W(3),BOX(x),W(0))&1;}
FiBool fiBIntIsEven(FiBInt x){return !fiBIntIsOdd(x);}
FiBool fiBIntEQ(FiBInt x,FiBInt y){needReady();return l11Compare(BOX(x),BOX(y))==W(0);}
FiBool fiBIntNE(FiBInt x,FiBInt y){return !fiBIntEQ(x,y);}
FiBool fiBIntLT(FiBInt x,FiBInt y){needReady();return (intptr_t)l11Compare(BOX(x),BOX(y))<0;}
FiBool fiBIntLE(FiBInt x,FiBInt y){needReady();return (intptr_t)l11Compare(BOX(x),BOX(y))<=0;}
FiBInt fiBIntNegate(FiBInt x){return unary(0,x,0);}
FiBInt fiBIntPlus(FiBInt x,FiBInt y){needReady();return B(l11Add(BOX(x),BOX(y)));}
FiBInt fiBIntMinus(FiBInt x,FiBInt y){needReady();return B(l11Sub(BOX(x),BOX(y)));}
FiBInt fiBIntTimes(FiBInt x,FiBInt y){needReady();return B(l11Mul(BOX(x),BOX(y)));}
FiBInt fiBIntTimesPlus(FiBInt x,FiBInt y,FiBInt z){return binary(3,x,y,z,0);}
FiSInt fiBIntLength(FiBInt x){needReady();return (intptr_t)l11CompatInfo(W(1),BOX(x),W(0));}
FiBool fiBIntBit(FiBInt x,FiSInt k){needReady();return (uintptr_t)l11CompatInfo(W(2),BOX(x),W(k));}
FiBInt fiBIntShiftUp(FiBInt x,FiSInt k){return unary(12,x,k);}
FiBInt fiBIntShiftDn(FiBInt x,FiSInt k){
 /* Negating min(SInt) as signed arithmetic is forbidden. Its upshift cannot
  * fit result metadata unless x=0; diagnose, never truncate the count. */
 if(k==INTPTR_MIN){if(fiBIntIsZero(x))return x;fputs("BInt compatibility: shift size overflow\n",stdout);fiHalt(0);}
 return unary(12,x,-k);
}
FiBInt fiBIntShiftRem(FiBInt x,FiSInt k){return unary(13,x,k);}
FiBInt fiBIntQuo(FiBInt x,FiBInt y){return binary(4,x,y,y,0);}
FiBInt fiBIntRem(FiBInt x,FiBInt y){return binary(5,x,y,y,0);}
FiBInt fiBIntMod(FiBInt x,FiBInt y){return binary(6,x,y,y,0);}
void fiBIntDivide(FiBInt x,FiBInt y,FiBInt*q,FiBInt*r){FiBox a,b;needReady();l11Divide(BOX(x),BOX(y),&a,&b);*q=B(a);*r=B(b);}
FiBInt fiBIntGcd(FiBInt x,FiBInt y){return binary(8,x,y,y,0);}
FiBInt fiBIntSIPower(FiBInt x,FiSInt k){return unary(9,x,k);}
FiBInt fiBIntBIPower(FiBInt x,FiBInt k){return binary(10,x,k,k,0);}
FiBInt fiBIntPowerMod(FiBInt x,FiBInt k,FiBInt m){return binary(11,x,k,m,0);}
void fiBIntFree(FiBInt x){(void)x;/* immutable GC-managed, may be shared */}
char*fiBIntToString(FiBInt x){needReady();return(char*)l11Format(BOX(x));}
FiBInt fiArrToBInt(FiArr s){needReady();return B(l11Parse((FiWord)s));}
FiSFlo fiBIntToSFlo(FiBInt x){needReady();return l11ToSFlo(BOX(x));}
FiDFlo fiBIntToDFlo(FiBInt x){needReady();return l11ToDFlo(BOX(x));}
/* foam_c.o owns the old float/text functions as well as fundamental runtime
 * services. These scoped entries demonstrate their replacements; a production
 * link must split/select those definitions rather than silently retain them. */
FiBInt replacementSFloTruncate(FiSFlo x){needReady();return B(l11SFloTruncate(x));}
FiBInt replacementDFloTruncate(FiDFlo x){needReady();return B(l11DFloTruncate(x));}
static void legacyRoundMode(FiSInt m){if(m<0||m>4){puts("Integer: invalid rounding mode");fiHalt(0);}}
FiBInt replacementSFloRound(FiSFlo x,FiSInt m){needReady();legacyRoundMode(m);return B(l11SFloRound(x,(FiBits64)m));}
FiBInt replacementDFloRound(FiDFlo x,FiSInt m){needReady();legacyRoundMode(m);return B(l11DFloRound(x,(FiBits64)m));}
FiBInt replacementMantissa(FiDFlo x,int wide){uint64_t bits=0;if(wide)memcpy(&bits,&x,8);else{float f=x;uint32_t b;memcpy(&b,&f,4);bits=b;}return B(l11MantissaBits(W(bits),W(wide)));}
FiBInt replacementExponent(FiDFlo x,int wide){uint64_t bits=0;if(wide)memcpy(&bits,&x,8);else{float f=x;uint32_t b;memcpy(&b,&f,4);bits=b;}return B(l11ExponentBits(W(bits),W(wide)));}
void replacementScanBInt(FiArr s,FiSInt offset,FiBInt*x,FiSInt*next){FiBox v;FiWord n;needReady();l11ScanDecimal((FiWord)s,W(offset),&v,&n);*x=B(v);*next=(intptr_t)n;}
FiSInt replacementFormatBInt(FiBInt x,FiArr out,FiSInt offset){
 needReady();size_t capacity=strlen((char*)out),n;char*s=fiBIntToString(x);n=strlen(s);
 if(offset<0||(size_t)offset>capacity||n>capacity-(size_t)offset){fputs("BInt compatibility: format buffer too small\n",stdout);fiHalt(0);}
 memcpy((char*)out+offset,s,n+1);return offset+n;
}
void fiScanBInt(FiArr s,FiSInt i,FiBInt*x,FiSInt*n){replacementScanBInt(s,i,x,n);}
FiSInt fiFormatBInt(FiBInt x,FiArr a,FiSInt i){return replacementFormatBInt(x,a,i);}
/* Exact foreign signatures, scoped until foam_c.o service selection changes. */
FiBInt replacementSFloMantissa(FiSFlo x){uint32_t b;memcpy(&b,&x,4);return B(l11MantissaBits(W(b),W(0)));}
FiBInt replacementSFloExponent(FiSFlo x){uint32_t b;memcpy(&b,&x,4);return B(l11ExponentBits(W(b),W(0)));}
FiBInt replacementDFloMantissa(FiDFlo x){uint64_t b;memcpy(&b,&x,8);return B(l11MantissaBits(W(b),W(1)));}
FiBInt replacementDFloExponent(FiDFlo x){uint64_t b;memcpy(&b,&x,8);return B(l11ExponentBits(W(b),W(1)));}
