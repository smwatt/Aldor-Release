#include <stdint.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
typedef size_t Length;typedef int CBool;typedef unsigned long ULong;typedef unsigned long UIInt;
#define bitsizeof(T) (CHAR_BIT*sizeof(T))
uintptr_t bint0=1,bint1=3;
unsigned long historicalCalls;
Length
uintLength(unsigned long u)
{
        Length i;
        UIInt  p;

        /* Eventually the unsigned quantity p is bigger than u = abs(n). */
        /* At each stage of the loop, any u < p can fit in i bits. */
        for (i = 1, p = 2; ; i += 1, p <<= 1)
                if (!p || u < p) break;
        return i;
}
Length
intLength(long n)
{
        return uintLength(n < 0 ? (ULong)0 - (ULong)n : (ULong)n);
}
CBool
uintBit(unsigned long si, Length ix)
{
        return ix >= 0 && ix < bitsizeof(UIInt) && (si & (1UL << ix)) != 0;
}
CBool
intBit(long si, Length ix)
{
        return uintBit(si < 0 ? (ULong)0 - (ULong)si : (ULong)si, ix);
}
void bintAbs(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintAbs\n");abort();}
void bintAlloc(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintAlloc\n");abort();}
void bintAllocPlaces(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintAllocPlaces\n");abort();}
void bintBit(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintBit\n");abort();}
void bintCopy(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintCopy\n");abort();}
void bintDivide(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintDivide\n");abort();}
void bintEQ(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintEQ\n");abort();}
void bintFrPlacev(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintFrPlacev\n");abort();}
void bintFrPlacevS(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintFrPlacevS\n");abort();}
void bintFrString(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintFrString\n");abort();}
void bintFree(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintFree\n");abort();}
void bintGT(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintGT\n");abort();}
void bintIntoString(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintIntoString\n");abort();}
void bintIsNeg(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintIsNeg\n");abort();}
void bintIsPos(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintIsPos\n");abort();}
void bintIsSmall(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintIsSmall\n");abort();}
void bintIsZero(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintIsZero\n");abort();}
void bintLT(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintLT\n");abort();}
void bintLength(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintLength\n");abort();}
void bintMinus(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintMinus\n");abort();}
void bintMod(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintMod\n");abort();}
void bintNegate(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintNegate\n");abort();}
void bintNew(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintNew\n");abort();}
void bintPlus(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintPlus\n");abort();}
void bintPrint(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintPrint\n");abort();}
void bintPrint16(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintPrint16\n");abort();}
void bintPrint2(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintPrint2\n");abort();}
void bintPrintDb(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintPrintDb\n");abort();}
void bintRadixScanFrString(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintRadixScanFrString\n");abort();}
void bintReleasePlacevS(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintReleasePlacevS\n");abort();}
void bintScanFrString(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintScanFrString\n");abort();}
void bintShift(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintShift\n");abort();}
void bintShiftRem(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintShiftRem\n");abort();}
void bintSmall(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintSmall\n");abort();}
void bintStringSize(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintStringSize\n");abort();}
void bintTimes(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintTimes\n");abort();}
void bintToPlacevS(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintToPlacevS\n");abort();}
void bintToString(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: bintToString\n");abort();}
void iintAbs(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: iintAbs\n");abort();}
void iintDivide(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: iintDivide\n");abort();}
void iintDivideS(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: iintDivideS\n");abort();}
void iintMinus(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: iintMinus\n");abort();}
void iintNegate(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: iintNegate\n");abort();}
void iintPlus(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: iintPlus\n");abort();}
void iintShift(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: iintShift\n");abort();}
void iintTimes(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: iintTimes\n");abort();}
void iintTimesPlusS(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: iintTimesPlusS\n");abort();}
void iintTimesS(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: iintTimesS\n");abort();}
void xintCopyInI(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintCopyInI\n");abort();}
void xintDivide(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintDivide\n");abort();}
void xintImmedIfCan(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintImmedIfCan\n");abort();}
void xintMinus(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintMinus\n");abort();}
void xintNeeds(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintNeeds\n");abort();}
void xintNegate(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintNegate\n");abort();}
void xintPlus(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintPlus\n");abort();}
void xintPrint(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintPrint\n");abort();}
void xintPrint16(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintPrint16\n");abort();}
void xintPrint2(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintPrint2\n");abort();}
void xintShift(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintShift\n");abort();}
void xintStore(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintStore\n");abort();}
void xintStoreI(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintStoreI\n");abort();}
void xintTimes(void){++historicalCalls;fprintf(stderr,"LEGACY-ARITHMETIC: xintTimes\n");abort();}
unsigned long legacyConstantCalls,legacyInitCalls;
void fiArrToBInt(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiArrToBInt\n");abort();}
void* fiBInt0(void){++legacyConstantCalls;return(void*)(uintptr_t)1;}
void* fiBInt1(void){++legacyConstantCalls;return(void*)(uintptr_t)3;}
void fiBIntBIPower(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntBIPower\n");abort();}
void fiBIntBit(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntBit\n");abort();}
void fiBIntDivide(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntDivide\n");abort();}
void fiBIntEQ(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntEQ\n");abort();}
void fiBIntFrInt(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntFrInt\n");abort();}
void fiBIntFrPlacev(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntFrPlacev\n");abort();}
void fiBIntFree(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntFree\n");abort();}
void fiBIntGcd(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntGcd\n");abort();}
void fiBIntInit(void){++legacyInitCalls;}
void fiBIntIsNeg(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntIsNeg\n");abort();}
void fiBIntIsPos(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntIsPos\n");abort();}
void fiBIntIsSingle(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntIsSingle\n");abort();}
void fiBIntIsZero(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntIsZero\n");abort();}
void fiBIntLE(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntLE\n");abort();}
void fiBIntLT(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntLT\n");abort();}
void fiBIntLength(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntLength\n");abort();}
void fiBIntMake(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntMake\n");abort();}
void fiBIntMinus(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntMinus\n");abort();}
void fiBIntMod(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntMod\n");abort();}
void fiBIntNE(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntNE\n");abort();}
void fiBIntNegate(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntNegate\n");abort();}
void fiBIntNew(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntNew\n");abort();}
void fiBIntPlus(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntPlus\n");abort();}
void fiBIntPowerMod(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntPowerMod\n");abort();}
void fiBIntQuo(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntQuo\n");abort();}
void fiBIntRem(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntRem\n");abort();}
void fiBIntSIPower(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntSIPower\n");abort();}
void fiBIntShiftDn(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntShiftDn\n");abort();}
void fiBIntShiftRem(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntShiftRem\n");abort();}
void fiBIntShiftUp(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntShiftUp\n");abort();}
void fiBIntTimes(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntTimes\n");abort();}
void fiBIntTimesPlus(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntTimesPlus\n");abort();}
void fiBIntToDFlo(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntToDFlo\n");abort();}
void fiBIntToSFlo(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntToSFlo\n");abort();}
void fiBIntToSInt(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntToSInt\n");abort();}
void fiBIntToString(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiBIntToString\n");abort();}
void fiFormatBInt(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiFormatBInt\n");abort();}
void fiSIntToBInt(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiSIntToBInt\n");abort();}
void fiScanBInt(void){++historicalCalls;fprintf(stderr,"LEGACY-FOAM: fiScanBInt\n");abort();}
