#include "replacement-provider.c"
#include "client-init.h"
#include "literal-init.h"
#include <gmp.h>
#include <inttypes.h>
extern unsigned long historicalCalls;
extern FiBInt l10FWord(FiSInt),l10FAdd(FiBInt,FiBInt),l10FMul(FiBInt,FiBInt),l10FLiteral(void),l10FLoad(FiWord);
extern FiBool l10FEQ(FiBInt,FiBInt);extern FiWord l10FHold(FiBInt);
extern void l10FDivide(FiBInt,FiBInt,FiBInt*,FiBInt*);
extern int INIT__0_rtexns(void);extern FiClos G_UGN5B_rtexns;
static unsigned checks;
static void require(int ok,const char*s){++checks;if(!ok){fprintf(stderr,"FAIL %s\n",s);exit(11);}}
static int equal(FiBInt x,const char*s){return !strcmp(fiBIntToString(x),s);}
static __attribute__((noinline)) void collect(void){volatile uintptr_t scrub[4096];for(unsigned j=0;j<4096;++j)scrub[j]=j;fiStoForceGC();}
static __attribute__((noinline)) FiBInt*retained(void){FiBInt*a=fiArrNew_BInt(2);a[0]=fiBIntTimes(l10FLiteral(),fiBIntFrInt(11));a[1]=fiBIntTimes(l10FLiteral(),fiBIntFrInt(13));return a;}
static __attribute__((noinline)) FiWord retainedRecord(void){return l10FHold(fiBIntTimes(l10FLiteral(),fiBIntFrInt(17)));}
static __attribute__((noinline)) FiClos retainedClosure(void){return l11Hold(BOX(fiBIntTimes(l10FLiteral(),fiBIntFrInt(19))));}
static __attribute__((noinline)) void retainedGlobal(void){l11KeepGlobal(BOX(fiBIntTimes(l10FLiteral(),fiBIntFrInt(23))));}
static int equalZ(FiBInt v,mpz_t e){size_t n=(uintptr_t)l11U16Length(BOX(v));uint16_t*a=calloc(n,2);FiWord neg;FiWord used;l11WriteU16((FiArr)a,W(n),BOX(v),&neg,&used);mpz_t x;mpz_init(x);mpz_import(x,n,-1,2,0,0,a);if((uintptr_t)neg)mpz_neg(x,x);int ok=!mpz_cmp(x,e);mpz_clear(x);free(a);return ok;}
static FiBInt fromZ(mpz_t z){size_t n=0;uint16_t*a=calloc((mpz_sizeinbase(z,2)+15)/16,2);mpz_export(a,&n,-1,2,0,0,z);FiBInt v=fiBIntFrPlacev(mpz_sgn(z)<0,n,a);free(a);return v;}
extern char*formatBInt(FiBInt);
int main(int argc,char**argv){setvbuf(stdout,NULL,_IOLBF,0);fiInitialiseFpu();
 /* Pre-ready construction is only the fundamental Box representation primitive,
  * never an early call into a partially initialized Aldor arithmetic domain. */
 FiBInt early=fiBIntFrInt(42);replacementInitialize();INIT__0_rtexns();fiCall0(void,G_UGN5B_rtexns);clientInitialize();literalInitialize();
 require(equal(early,"42"),"pre-ready immediate representation");
 require(equal(l11SerializedNegative,"-1461501637330902918203684832716283019655932542975")&&equal(l11SerializedPositive,"18446744073709551615")&&equal(l11SerializedTiny,"-13")&&equal(l11SerializedZero,"0"),"actual FOAM AO U16 literals");replacementInitialize();clientInitialize();
 if(argc>1){FiBool ok;FiWord exn;unsigned code=strtoul(argv[1],0,10);fiVoidBlock(ok,exn,{
  if(code==0)(void)fiBIntQuo(fiBInt1(),fiBInt0());
  if(code==1)(void)replacementDFloTruncate(1.0/0.0);
  if(code==2)(void)fiBIntShiftUp(fiBInt1(),INTPTR_MAX);
  if(code==3)(void)fiBIntShiftRem(fiBIntFrInt(-13),-1);
  if(code==4)(void)fiBIntSIPower(fiBIntFrInt(2),-1);
  if(code==5)(void)fiBIntPowerMod(fiBIntFrInt(2),fiBIntFrInt(-1),fiBIntFrInt(5));
  if(code==6)(void)fiBIntToSInt(l10FLiteral());
  if(code==7)(void)fiArrToBInt((FiArr)"nonsense");
  if(code==8)(void)fiBIntShiftRem(fiBInt1(),-1);
  if(code==9){FiBInt v;FiSInt n;fiScanBInt((FiArr)"1",-1,&v,&n);}
  if(code==10){char shortBuffer[4];memset(shortBuffer,32,3);shortBuffer[3]=0;(void)fiFormatBInt(l10FLiteral(),(FiArr)shortBuffer,0);}
  if(code==11)(void)replacementDFloRound(1.5,5);
  });require(!ok,"expected error");printf("PASS provider error %u historical=%lu\n",code,historicalCalls);return historicalCalls!=0;}
 require(equal(l10FAdd(l10FWord(12345),l10FWord(37)),"12382"),"separate immediate add");
 require(equal(l10FMul(l10FWord(12345),l10FWord(37)),"456765"),"separate immediate mul");
 require(equal(l10FAdd(l10FWord(140737488355327L),l10FWord(37)),"140737488355364"),"promotion");
 FiBInt x=l10FLiteral(),square=l10FMul(x,x),q,r;l10FDivide(square,x,&q,&r);
 require(equal(x,"123456789012345678901234567890123456789")&&l10FEQ(q,x)&&equal(r,"0"),"literal allocated full division");
 FiBInt*array=retained();FiWord record=retainedRecord();FiClos closure=retainedClosure();retainedGlobal();
 for(unsigned j=0;j<7;++j){collect();
  require(equal(l11SerializedNegative,"-1461501637330902918203684832716283019655932542975"),"FOAM BInt exported global GC root");
  require(equal(array[0],"1358024679135802467913580246791358024679")&&equal(array[1],"1604938257160493825716049382571604938257")&&equal(l10FLoad(record),"2098765413209876541320987654132098765413")&&equal(B(l11Load(closure)),"2345678991234567899123456789912345678991")&&equal(B(l11GetGlobal()),"2839506147283950614728395061472839506147"),"GC carriers unique array record closure global");
 }
 fiBIntFree(array[0]);collect();require(equal(array[0],"1358024679135802467913580246791358024679"),"shared managed disposal");
 require(equal(replacementDFloRound(-2.5,1),"-2"),"halfway truncating nearest");
 require(equal(replacementSFloRound(2.75f,1),"3"),"SFlo round");
 require(equal(replacementDFloMantissa(1.5),"27670116110564327424")&&equal(replacementDFloExponent(1.5),"-64"),"DFlo mantissa scaling");
 require(equal(replacementSFloMantissa(1.5f),"6442450944")&&equal(replacementSFloExponent(1.5f),"-32"),"SFlo mantissa scaling");
 require(fiBIntToDFlo(fiBIntFrInt(-17))==-17.0,"integer to DFlo");
 require(fiBIntToSFlo(fiBIntFrInt(16777219))==16777220.0f,"explicit nearest-even integer to SFlo");
 require(l11ToSFlo(BOX(fiBIntFrInt(16777219)))==16777220.0f,"separate nearest-even integer to SFlo");
 require(!strcmp(formatBInt(x),"123456789012345678901234567890123456789"),"actual foreign formatBInt forwarding");
 FiSInt next;replacementScanBInt((FiArr)"  -123_4",0,&q,&next);require(equal(q,"-123")&&next==6,"legacy prefix scanning");
 char out[80];memset(out,' ',79);out[79]=0;FiSInt end=replacementFormatBInt(x,(FiArr)out,2);require(!strcmp(out+2,"123456789012345678901234567890123456789")&&end==41&&out[0]==' '&&out[1]==' '&&out[42]==' ',"bounded format");
 const char*scanInputs[]={""," \t-00013_tail","16rFF","12_3"," +42","-","  z","0012trailing","x  -3q"};
 const char*scanExpected[]={"0","-13","16","12","0","0","0","12","-3"};long scanNext[]={0,8,2,2,1,1,2,4,5};
 for(unsigned j=0;j<9;++j){fiScanBInt((FiArr)scanInputs[j],j==8?2:0,&q,&next);require(equal(q,scanExpected[j])&&next==scanNext[j],"shared lexer legacy-prefix cases");}
 require(equal(fiBIntTimesPlus(x,fiBIntFrInt(-1),x),"0"),"fused cancellation");
 require(fiBIntIsSingle(fiBIntFrInt(INTPTR_MIN))&&fiBIntToSInt(fiBIntFrInt(INTPTR_MIN))==INTPTR_MIN,"full signed minimum");
 require(equal(fiBIntShiftUp(fiBIntFrInt(-13),-2),"-3"),"explicit magnitude shift");
 require(equal(fiBIntShiftUp(fiBInt1(),INTPTR_MIN),"0"),"extreme negative count");
 require(fiBIntBit(fiBIntFrInt(-13),2)&&!fiBIntBit(fiBIntFrInt(-13),1)&&!fiBIntBit(fiBIntFrInt(-13),100),"negative magnitude bits");
 require(equal(fiBIntShiftRem(fiBIntFrInt(13),3),"5")&&equal(fiBIntShiftRem(fiBIntFrInt(-13),3),"5"),"magnitude shift remainder");
 require(equal(fiBIntShiftRem(fiBIntNegate(x),63),fiBIntToString(fiBIntShiftRem(x,63))),"allocated negative shift remainder");
 require(equal(fiBIntPowerMod(fiBIntFrInt(-2),fiBIntFrInt(3),fiBIntFrInt(-5)),"2"),"nonnegative modular power");
 /* Independent Python-generated arithmetic cases, checked again by GMP here. */
 unsigned op;long k;char aa[8192],bb[8192],cc[8192],ee[16384],ff[8192];unsigned rows=0;
 while(scanf("%u %ld %8191s %8191s %8191s %16383s %8191s",&op,&k,aa,bb,cc,ee,ff)==7){
  mpz_t a,b,c,e,f;mpz_inits(a,b,c,e,f,NULL);mpz_set_str(a,aa,16);mpz_set_str(b,bb,16);mpz_set_str(c,cc,16);mpz_set_str(e,ee,16);mpz_set_str(f,ff,16);
  FiBInt av=fromZ(a),bv=fromZ(b),cv=fromZ(c);FiBox rv;FiBox sv=BOX(fiBInt0());FiBInt answer=NULL;
  switch(op){case 0:answer=fiBIntNegate(av);break;case 1:answer=fiBIntMinus(av,fiBInt1());break;case 2:answer=fiBIntPlus(av,fiBInt1());break;case 3:answer=fiBIntTimesPlus(av,bv,cv);break;
   case 4:answer=fiBIntQuo(av,bv);break;case 5:answer=fiBIntRem(av,bv);break;case 6:answer=fiBIntMod(av,bv);break;
   case 7:{FiBInt remainder;fiBIntDivide(av,bv,&answer,&remainder);sv=BOX(remainder);break;}
   case 8:answer=fiBIntGcd(av,bv);break;case 9:answer=fiBIntSIPower(av,k);break;case 10:answer=fiBIntBIPower(av,bv);break;case 11:answer=fiBIntPowerMod(av,bv,cv);break;
   case 12:answer=fiBIntShiftUp(av,k);break;case 13:answer=fiBIntShiftRem(av,k);break;default:return 14;}
  rv=BOX(answer);
  require(fiBIntIsZero(av)==(mpz_sgn(a)==0)&&fiBIntIsNeg(av)==(mpz_sgn(a)<0)&&fiBIntIsPos(av)==(mpz_sgn(a)>0),"sign predicates");
  require(fiBIntIsSingle(av)==(mpz_fits_slong_p(a)!=0)&&fiBIntLength(av)==(long)mpz_sizeinbase(a,2),"native representability/length");
  require(fiBIntEQ(av,bv)==(mpz_cmp(a,b)==0)&&fiBIntNE(av,bv)==(mpz_cmp(a,b)!=0)&&fiBIntLT(av,bv)==(mpz_cmp(a,b)<0)&&fiBIntLE(av,bv)==(mpz_cmp(a,b)<=0),"all comparisons");
  require(fiBIntIsEven(av)==(mpz_even_p(a)!=0)&&fiBIntIsOdd(av)==(mpz_odd_p(a)!=0),"parity");
  mpz_t magnitude;mpz_init(magnitude);mpz_abs(magnitude,a);long positions[]={-1,0,47,63,64,129,8192};for(unsigned j=0;j<7;++j)require(fiBIntBit(av,positions[j])==(positions[j]>=0&&mpz_tstbit(magnitude,positions[j])),"magnitude bit including negative operands");mpz_clear(magnitude);
  require(equalZ(B(rv),e)&&equalZ(B(sv),f),"Python compatibility oracle");require(equalZ(av,a)&&equalZ(bv,b)&&equalZ(cv,c),"immutable inputs");
  mpz_clears(a,b,c,e,f,NULL);++rows;
 }
 printf("PASS provider %u checks, %u oracle rows; historical=%lu early-constructors=%lu init=%lu repeated=%lu\n",checks,rows,historicalCalls,replacementEarlyConstructors,replacementInitCalls,replacementRepeatedInit);
 return historicalCalls!=0;
}
