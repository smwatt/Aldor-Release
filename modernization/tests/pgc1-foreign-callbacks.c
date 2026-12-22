/* Protocol test only: native C frames retain borrowed owners without persistent
 * registration. No objects are put in unregistered persistent C storage. */
#include "foam_c.h"
#include <stdio.h>
extern unsigned long stoBytesGc;
static unsigned visits;
FiSInt pgc11Nested(FiPtr callback,FiPtr borrowed,FiSInt depth)
{
        FiPtr volatile owner=fi0AllocScalar(64);
        FiPtr volatile borrowedOwner=borrowed;
        FiClos volatile callbackOwner=(FiClos)callback;
        ((FiWord*)owner)[0]=UINT64_C(0x12345678);
        /* Known unreachable garbage makes actual collection observable. */
        (void)fi0AllocScalar(64);
        fiStoForceGC();
        if (!stoIsPointer(owner) || !stoIsPointer(borrowedOwner)) abort();
        FiSInt result=fiCallUniform3_1(FiSInt,callbackOwner,(FiWord)depth,0,0);
        fiStoForceGC();
        if (!stoIsPointer(owner) || !stoIsPointer(borrowedOwner) ||
            ((FiWord*)owner)[0]!=UINT64_C(0x12345678)) abort();
        ++visits;
        if (visits==48 && !stoBytesGc) abort();
        return result;
}
