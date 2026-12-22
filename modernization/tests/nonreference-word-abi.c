/* Build 36.3 ABI audit. The model mode needs no target SDK or libc.
 *
 * Host mode tests the actual production typedef. Model mode reproduces that
 * typedef on a cross target; it is static ABI evidence, not Windows execution.
 * LLP64 is expected to reject this requirement until an explicit compatibility
 * design separates native Word from the historical unsigned-long interface.
 */
#ifdef ALDOR_WORD_ABI_MODEL
typedef unsigned long FiWord;
#else
#include "foam_c.h"
#endif

typedef char Build36WordMustHoldNativePointer[
        sizeof(FiWord) == sizeof(void *) ? 1 : -1];

int main(void)
{
        return 0;
}
