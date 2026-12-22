/* Public, separately compiled calls; Python is the independent arithmetic oracle. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bigint-client.c"
CONTROLS_DECLARATIONS
extern void storageReset(void);
extern unsigned long storageCounts[32],storageBytes,stoBytesAlloc,integerCalls[16];
extern FiWord bigMode(FiWord,FiWord,FiWord),bigCapacity(FiWord),bigUsed(FiWord),bigIsSmall(FiWord),bigPolicy(FiWord,FiWord),bigValid(FiWord);
extern void bigTestModes(FiWord,FiWord);
extern FiWord bigMultiplyPolicy(FiWord,FiWord),bigDividePolicy(FiWord,FiWord,FiWord);
extern unsigned long gcdLoopObjects,gcdLoopBytes;
extern FiWord iDivide(FiWord,FiWord,FiWord),nDivide(FiWord,FiWord,FiWord);
extern FiWord iAdd(FiWord,FiWord,FiWord),iSub(FiWord,FiWord,FiWord),iMul(FiWord,FiWord,FiWord),iCmp(FiWord,FiWord,FiWord),iQuo(FiWord,FiWord,FiWord),iRem(FiWord,FiWord,FiWord),iMod(FiWord,FiWord,FiWord),iPoly(FiWord,FiWord);
extern FiWord nAdd(FiWord,FiWord,FiWord),nSub(FiWord,FiWord,FiWord),nMul(FiWord,FiWord,FiWord),nCmp(FiWord,FiWord,FiWord),nQuo(FiWord,FiWord,FiWord),nRem(FiWord,FiWord,FiWord),nMod(FiWord,FiWord,FiWord),nPoly(FiWord,FiWord);
#define W(n) ((FiWord)(uintptr_t)(n))
int main(void){
 setvbuf(stdout,NULL,_IOLBF,0);fiInitialiseFpu();TASK_INIT();TASK_INITIALIZE;CONTROL_INIT();CONTROL_INITIALIZE;
 char *line=malloc(2000000);if(!fgets(line,2000000,stdin))return 3;unsigned cases=strtoul(line,0,10);
 for(unsigned ci=0;ci<cases;++ci){
  if(!fgets(line,2000000,stdin))return 4;
  char *opstr=strtok(line,"|"),*sx=strtok(NULL,"|"),*sy=strtok(NULL,"|"),*sd=strtok(NULL,"|"),*sk=strtok(NULL,"|"),*sr=strtok(NULL,"|\n");
  if(!sr)return 5;int op=atoi(opstr),radix=atoi(sr);uint64_t d=strtoull(sd,0,10),k=strtoull(sk,0,10);
  FiWord x=(op==19||op==30)?bigSigned(W(0)):bigParse(W(sx)),y=bigParse(W(sy)),r=x;
  /* Warm representation diagnostics and delayed exports outside measurement. */
  (void)bigCapacity(x);(void)bigUsed(x);(void)bigIsSmall(x);(void)bigBits(x);
  if(op>=70&&op<=79)bigTestModes(W(op<=71?k:0),W(op>=72?k:0));
  if(ci%19==0)fiStoForceGC();
  unsigned long count=0,bytes=0,generated=0,calls[16];
  for(unsigned pass=0;pass<2;++pass){
   storageReset();unsigned long before=stoBytesAlloc;
   switch(op){
    case 0:r=bigAdd(x,y);break;case 1:r=bigSub(x,y);break;case 2:r=bigMul(x,y);break;
    case 3:r=bigQ(x,W(d));break;case 4:r=bigR(x,W(d));break;
    case 5:r=bigUp(x,W(k));break;case 6:r=bigDown(x,W(k));break;
    case 7:r=bigSigned(bigCmp(x,y));break;case 8:r=bigNeg(x);break;case 9:r=bigAbs(x);break;
    case 10:r=bigSigned(W(d));break;case 11:r=bigUnsigned(W(d));break;
    case 12:r=bigUnsigned(bigLiterals());break;case 13:r=bigPoly(x,W(k));break;
    case 14:r=natInteger(natAdd(bigNatural(x),bigNatural(y)));break;
    case 15:r=natInteger(natSub(bigNatural(x),bigNatural(y)));break;
    case 16:r=natInteger(natMul(bigNatural(x),bigNatural(y)));break;
    case 17:r=natInteger(bigNatural(x));break;
    case 18:r=bigParse(W(sx));break;
    case 19:r=bigSigned(bigPosition(W(sx),W(k)));break;
    case 20:r=bigImmediate(W(d),W(k));break;
    case 21:r=bigMode(x,y,W(k));break;
    case 22:r=bigSigned(bigToSigned(x));break;case 23:r=bigUnsigned(bigToUnsigned(x));break;
    case 24:r=bigUnsigned(W(bigRadix(x,W(k),W(d))));break;
    case 25:r=natInteger(natParse(W(sx)));break;
    case 26:r=bigProduced(W(k));break;
    case 27:r=bigDivisionWitness(x,W(d));break;
    case 28:r=bigShift(x,W(d));break;
    case 29:r=bigSigned(bigCompareLoop(x,y,W(k)));break;
    case 30:r=bigAtValue(W(sx),W(k));break;
    case 31:r=bigUnsigned(bigPolicy(W(d),W(k)));break;
    case 32:r=bigQuo(x,y);break;case 33:r=bigRem(x,y);break;case 34:r=bigMod(x,y);break;case 35:r=bigGcd(x,y);break;
    case 36:r=bigDivideQ(x,y);break;case 37:r=bigDivideR(x,y);break;
    case 38:r=natInteger(natQuo(bigNatural(x),bigNatural(y)));break;
    case 39:r=natInteger(natRem(bigNatural(x),bigNatural(y)));break;
    case 40:r=natInteger(natMod(bigNatural(x),bigNatural(y)));break;
    case 41:r=natInteger(natGcd(bigNatural(x),bigNatural(y)));break;
    case 50:r=iAdd(x,y,W(k));break;case 51:r=iSub(x,y,W(k));break;case 52:r=iMul(x,y,W(k));break;
    case 53:r=bigSigned(iCmp(x,y,W(k)));break;case 54:r=iQuo(x,y,W(k));break;case 55:r=iRem(x,y,W(k));break;case 56:r=iMod(x,y,W(k));break;case 57:r=iPoly(x,W(k));break;
    case 60:r=natInteger(nAdd(bigNatural(x),bigNatural(y),W(k)));break;case 61:r=natInteger(nSub(bigNatural(x),bigNatural(y),W(k)));break;
    case 62:r=natInteger(nMul(bigNatural(x),bigNatural(y),W(k)));break;case 63:r=bigSigned(nCmp(bigNatural(x),bigNatural(y),W(k)));break;
    case 64:r=natInteger(nQuo(bigNatural(x),bigNatural(y),W(k)));break;case 65:r=natInteger(nRem(bigNatural(x),bigNatural(y),W(k)));break;case 66:r=natInteger(nMod(bigNatural(x),bigNatural(y),W(k)));break;case 67:r=natInteger(nPoly(bigNatural(x),W(k)));break;
    case 58:r=iDivide(x,y,W(k));break;case 68:r=natInteger(nDivide(bigNatural(x),bigNatural(y),W(k)));break;
    case 70:r=bigMul(x,y);break;case 71:r=natInteger(natMul(bigNatural(x),bigNatural(y)));break;
    case 72:r=bigQuo(x,y);break;case 73:r=bigRem(x,y);break;case 74:r=bigMod(x,y);break;
    case 75:r=bigDivideQ(x,y);break;case 76:r=bigDivideR(x,y);break;
    case 77:r=natInteger(natQuo(bigNatural(x),bigNatural(y)));break;
    case 78:r=natInteger(natRem(bigNatural(x),bigNatural(y)));break;
    case 79:r=natInteger(natMod(bigNatural(x),bigNatural(y)));break;
    case 81:r=bigUnsigned(bigMultiplyPolicy(W(d),W(k)));break;
    case 82:r=bigUnsigned(bigDividePolicy(W(d),W(k),W(strtoull(sy,0,10)!=0)));break;
    default:return 6;
   }
   bytes=stoBytesAlloc-before;count=0;for(unsigned j=0;j<32;++j)count+=storageCounts[j];generated=storageBytes;memcpy(calls,integerCalls,sizeof calls);
  }
  if(op>=70&&op<=79)bigTestModes(W(0),W(0));
  if(ci%19==0)fiStoForceGC();
  if(!bigValid(r)||!bigValid(x)||!bigValid(y))return 12;
  printf("%s|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%s|%s|%lu|%lu|%lu|%lu",(char*)bigFormat(r,W(radix)),count,bytes,generated,(unsigned long)(uintptr_t)bigIsSmall(r),(unsigned long)(uintptr_t)bigCapacity(r),(unsigned long)(uintptr_t)bigUsed(r),(unsigned long)(uintptr_t)bigBits(r),(char*)bigFormat(x,W(10)),(char*)bigFormat(y,W(10)),calls[0],calls[1],calls[2],calls[3]);
  for(unsigned j=4;j<9;++j)printf("|%lu",calls[j]);printf("|%lu|%lu\n",gcdLoopObjects,gcdLoopBytes);
 }
 free(line);return 0;
}
