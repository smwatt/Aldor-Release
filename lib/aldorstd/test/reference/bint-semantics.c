/* Observe the actual installed portable provider; never reinterpret NewInteger. */
#define FOAM_BOX_REP 2
#include "foam_c.h"
#include "bigint.h"
#include <stdint.h>
#include <inttypes.h>
#include <limits.h>
#include <float.h>
#include <math.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "new-init.h"
extern FiWord l10NewParse(FiWord),l10NewFormat(FiWord,FiWord);
extern void l10NewOp(FiWord,FiWord,FiWord,FiWord,FiWord,FiWord*,FiWord*);
#define W(x) ((FiWord)(uintptr_t)(x))
static void value(const char*name,FiBInt b){char*s=fiBIntToString(b);printf("value %s %s %u %u\n",name,s,(unsigned)((uintptr_t)b&1),(unsigned)fiBIntIsSingle(b));}
static uint32_t fb(float x){uint32_t u;memcpy(&u,&x,4);return u;}
static uint64_t db(double x){uint64_t u;memcpy(&u,&x,8);return u;}
static FiWord errorCase(unsigned op){
 FiBInt a=fiBIntNew(7),z=fiBInt0(),negative=fiBIntNew(-1);
 if(op==0)return W(fiBIntQuo(a,z));if(op==1)return W(fiBIntRem(a,z));
 if(op==2)return W(fiBIntMod(a,z));if(op==3){FiBInt q,r;fiBIntDivide(a,z,&q,&r);return W(q);}
 if(op==4)return W(fiBIntSIPower(a,-1));if(op==5)return W(fiBIntBIPower(a,negative));
 if(op==6)return W(fiBIntPowerMod(a,negative,fiBIntNew(3)));
 if(op==7)return W(fiBIntPowerMod(a,z,z));
 if(op==8)return W(fiBIntPowerMod(z,negative,fiBIntNew(3)));
 return 0;
}
int main(int argc,char**argv){
 fiInitialiseFpu();newInitialize();
 if(argc>1){FiBool ok;FiWord r,e;unsigned n=strtoul(argv[1],0,10);fiBlock(ok,r,e,errorCase(n));printf("error %u %u\n",n,(unsigned)ok);if(ok)value("returned",(FiBInt)(uintptr_t)r);return 0;}
 printf("layout %zu %zu %zu %zu %zu\n",sizeof(long),sizeof(BIntS),sizeof(Length),offsetof(struct bint,placev),sizeof(FiBInt));
 long cases[]={0,1,-1,65535,65536,(1L<<47)-1,1L<<47,(1L<<62)-1,-((1L<<62)-1),1L<<62,-(1L<<62),LONG_MIN,LONG_MAX};
 for(unsigned i=0;i<sizeof(cases)/sizeof(*cases);++i){char n[80];snprintf(n,80,"word-%ld",cases[i]);FiBInt b=fiBIntNew(cases[i]);value(n,b);printf("length %s %ld\n",n,fiBIntLength(b));fiBIntFree(b);}
 BInt im=bintNew(-13),al=xintStoreI(-13);
 for(unsigned k=0;k<7;++k)printf("negative-bit %u %u %u\n",k,bintBit(im,k),bintBit(al,k));
 value("negative-shift-rem-immediate",fiBIntShiftRem((FiBInt)im,3));value("negative-shift-rem-stored",fiBIntShiftRem((FiBInt)al,3));
 value("negative-shift-down",fiBIntShiftDn((FiBInt)im,2));value("negative-count-up",fiBIntShiftUp((FiBInt)im,-2));
 value("wide-count-up",fiBIntShiftUp(fiBInt1(),INT64_C(4294967296)));
 for(long a=-7;a<=7;a+=14)for(long b=-3;b<=3;b+=6){FiBInt q,r;fiBIntDivide(fiBIntNew(a),fiBIntNew(b),&q,&r);printf("divide %ld %ld %s %s %s\n",a,b,fiBIntToString(q),fiBIntToString(r),fiBIntToString(fiBIntMod(fiBIntNew(a),fiBIntNew(b))));}
 value("zero-power-zero",fiBIntSIPower(fiBInt0(),0));value("zero-exponent-mod-one",fiBIntPowerMod(fiBIntNew(7),fiBInt0(),fiBInt1()));
 for(long a=-2;a<=2;a+=4)for(long m=-5;m<=5;m+=10)printf("power-mod %ld %ld %s\n",a,m,fiBIntToString(fiBIntPowerMod(fiBIntNew(a),fiBIntNew(3),fiBIntNew(m))));
 FiBInt wrap=fiArrToBInt((FiArr)"18446744073709551619");printf("wrapped-native %ld\n",fiBIntToSInt(wrap));
 const char*strings[]={"123 tail","  -123 tail","+123","16rFF","2r101","1_234","-","xyz","0000012","3.5","1e3"};
 for(unsigned i=0;i<sizeof(strings)/sizeof(*strings);++i){FiBInt v;FiSInt next;fiScanBInt((FiArr)strings[i],0,&v,&next);printf("scan %u %s %ld\n",i,fiBIntToString(v),next);}
 char formatted[80];memset(formatted,'?',79);formatted[79]=0;FiSInt end=fiFormatBInt(fiBIntNew(-123),(FiArr)formatted,3);printf("format %ld %s\n",end,formatted);
 double floats[]={0.0,-0.0,1.5,-1.5,3.5,-3.5,0x1p-1074,0x1p80,DBL_MAX,INFINITY,NAN};
 for(unsigned i=0;i<sizeof(floats)/sizeof(*floats);++i){double x=floats[i];printf("float %u %016" PRIx64 " %s %s %s %s %s\n",i,db(x),fiBIntToString(fiDFloTruncate(x)),fiBIntToString(fiDFloRound(x,fiRoundNearest())),fiBIntToString(fiDFloRound(x,fiRoundUp())),fiBIntToString(fiDFloExponent(x)),fiBIntToString(fiDFloMantissa(x)));}
 FiBInt mid=fiArrToBInt((FiArr)"1208925891672223212634113");printf("double-round %08" PRIx32 "\n",fb(fiBIntToSFlo(mid)));
 float smalls[]={0.0f,-0.0f,1.5f,-1.5f,0x1p-149f,FLT_MAX,INFINITY,NAN};
 for(unsigned i=0;i<sizeof(smalls)/sizeof(*smalls);++i){float x=smalls[i];printf("sfloat %u %08" PRIx32 " %s %s %s %s\n",i,fb(x),fiBIntToString(fiSFloTruncate(x)),fiBIntToString(fiSFloRound(x,fiRoundNearest())),fiBIntToString(fiSFloExponent(x)),fiBIntToString(fiSFloMantissa(x)));}
 FiBInt huge=fiBIntShiftUp(fiBInt1(),20000);
 printf("float-overflow %u %u\n",(unsigned)isinf(fiBIntToSFlo(huge)),(unsigned)isinf(fiBIntToDFlo(huge)));
 printf("stored-zero-length %lu\n",(unsigned long)bintLength(xintStoreI(0)));
 printf("provider %u\n",(unsigned)fiHostHasGmpProvider());
 return 0;
}
