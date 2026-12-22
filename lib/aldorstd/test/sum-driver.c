/* Public Integer/Natural calls; independent expected values live in Python. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bigint-client.c"
G21_DECLARATIONS
extern unsigned long stoBytesAlloc, g21Unboxes, g21Objects, g21Requested, g21Accounted;
extern unsigned long g21AllObjects,g21AllRequested,g21ScalarObjects,g21ScalarRequested;
extern unsigned long __stoSize(void *);
extern unsigned stoCode(void *);
extern FiWord bigCapacity(FiWord), bigUsed(FiWord), bigIsSmall(FiWord), bigValid(FiWord);
extern void bigTestModes(FiWord,FiWord);
#define W(n) ((FiWord)(uintptr_t)(n))
int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    fiInitialiseFpu(); G21_INITIALIZE;
    /* Query the actual allocator's accounting classes outside every operation.
     * Logical scalar-buffer sizes alone do not include size-class rounding. */
    unsigned long scalarBudget[36]={0};
    for(unsigned words=1;words<36;++words){
        unsigned long before=stoBytesAlloc;
        double *volatile allocation=fi0AllocScalar(words*sizeof(FiWord));
        scalarBudget[words]=stoBytesAlloc-before;
        if(!allocation)return 6;
    }
    unsigned cases;
    if (scanf("%u\n", &cases) != 1) return 2;
    char sx[20000], sy[20000];
    for (unsigned c=0; c<cases; ++c) {
        unsigned op, same;
        if (scanf("%u %u %19999s %19999s", &op, &same, sx, sy) != 4) return 3;
        volatile FiWord roots[5];
        roots[0]=bigParse(W(sx)); roots[1]=same?roots[0]:bigParse(W(sy));
        int natural=op==2||op==3||op==5||op==8||op==9||op==11||(op>=12&&(op&1));
        unsigned mode=op>=12?(op-12)/2+1:0;
        if(mode>4)return 4;
        roots[2]=natural?bigNatural(roots[0]):roots[0];
        roots[3]=natural?bigNatural(roots[1]):roots[1];
        roots[4]=roots[0];
        if (!bigValid(roots[0]) || !bigValid(roots[1])) return 5;
        /* Roots are genuinely used after collection; no foreign global root. */
        fiStoForceGC();
        if(mode)bigTestModes(W(mode),W(0));
        unsigned long bytes=0, unboxes=0, objects=0, requested=0, accounted=0,allObjects=0,allRequested=0,scalarObjects=0,scalarRequested=0;
        for (unsigned pass=0; pass<2; ++pass) {
            g21Unboxes=g21Objects=g21Requested=g21Accounted=0;g21AllObjects=g21AllRequested=g21ScalarObjects=g21ScalarRequested=0; unsigned long before=stoBytesAlloc;
            switch(op) {
            case 0: roots[4]=bigAdd(roots[0],roots[1]); break;
            case 1: roots[4]=bigSub(roots[0],roots[1]); break;
            case 2: roots[4]=natInteger(natAdd(roots[2],roots[3])); break;
            case 3: roots[4]=natInteger(natSub(roots[2],roots[3])); break;
            case 4: case 12: case 14: case 16: case 18:
                roots[4]=bigMul(roots[0],roots[1]); break;
            case 5: case 13: case 15: case 17: case 19:
                roots[4]=natInteger(natMul(roots[2],roots[3])); break;
            case 6: roots[4]=bigQuo(roots[0],roots[1]); break;
            case 7: roots[4]=bigRem(roots[0],roots[1]); break;
            case 8: roots[4]=natInteger(natQuo(roots[2],roots[3])); break;
            case 9: roots[4]=natInteger(natRem(roots[2],roots[3])); break;
            case 10: roots[4]=bigSigned(bigCmp(roots[0],roots[1])); break;
            case 11: roots[4]=bigSigned(natCmp(roots[2],roots[3])); break;
            default: return 4;
            }
            bytes=stoBytesAlloc-before; unboxes=g21Unboxes;
            objects=g21Objects; requested=g21Requested; accounted=g21Accounted;allObjects=g21AllObjects;allRequested=g21AllRequested;scalarObjects=g21ScalarObjects;scalarRequested=g21ScalarRequested;
        }
        if(mode)bigTestModes(W(0),W(0));
        fiStoForceGC();
        unsigned long small=(unsigned long)bigIsSmall(roots[4]);
        void *piece=small?NULL:(void *)FI_GARBOX_FN(UnboxGar)((FiBox)roots[4]);
        unsigned long size=piece?__stoSize(piece):0,kind=piece?stoCode(piece):0;
        unsigned long nx=(unsigned long)bigUsed(roots[0]),ny=(unsigned long)bigUsed(roots[1]);
        unsigned long divisionBudget=0,divisionRequested=0;
        if(op>=6&&op<=9&&ny>1&&ny<=nx&&nx<=16){
            if(op==6||op==8) {
                unsigned long nq=nx-ny+1;
                /* One fresh scalar owner holds disjoint workspace/divisor
                 * intervals, plus a one-word quotient temporary if needed.
                 * A published multiword quotient retains separate ownership. */
                divisionBudget=scalarBudget[nx+ny+2+(nq==1)];
                divisionBudget+=nq==1?(small?0:scalarBudget[3]):scalarBudget[nq+2];
                divisionRequested=(nx+ny+2+(nq==1)+(nq==1?(small?0:3):nq+2))*sizeof(FiWord);
            } else {divisionBudget=scalarBudget[nx+2]+scalarBudget[ny+2];divisionRequested=(nx+ny+4)*sizeof(FiWord);}
        }
        printf("%s|",(char *)(uintptr_t)bigFormat(roots[4],W(10)));
        printf("%s|",(char *)(uintptr_t)bigFormat(roots[0],W(10)));
        printf("%s|",(char *)(uintptr_t)bigFormat(roots[1],W(10)));
        printf("%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu|%lu\n", bytes, unboxes,
            (unsigned long)bigIsSmall(roots[4]),(unsigned long)bigCapacity(roots[4]),
            (unsigned long)bigUsed(roots[4]),(unsigned long)bigValid(roots[4]),
            (unsigned long)bigIsSmall(roots[0]),(unsigned long)bigIsSmall(roots[1]),size,kind,objects,requested,
            (unsigned long)bigCapacity(roots[0]),(unsigned long)bigUsed(roots[0]),
            (unsigned long)bigCapacity(roots[1]),(unsigned long)bigUsed(roots[1]),divisionBudget,accounted,divisionRequested,allObjects,allRequested,scalarObjects,scalarRequested);
    }
    return 0;
}
