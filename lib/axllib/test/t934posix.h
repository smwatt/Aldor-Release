/* Native C-int boundary for the historical process-interface regression.
 * FOAM SInt is C long, so an SInt array is not an int status object or int[2].
 * Keep POSIX-owned storage and macro operands in their actual C types.
 */
#ifndef ALDOR_TEST_T934_POSIX_H
#define ALDOR_TEST_T934_POSIX_H
#include "foam_c.h"
#include <stdlib.h>
#include <unistd.h>
#include <sys/wait.h>

static inline FiPtr t934StatusNew(void)
{
        return calloc(1, sizeof(int));
}
static inline void t934StatusFree(FiPtr status)
{
        free(status);
}
static inline FiSInt t934StatusValue(FiPtr status)
{
        return *(int *) status;
}
/* On Darwin these macros require an int lvalue, not a cast expression. */
static inline FiBool t934WIFSTOPPED(FiSInt value)
{
        int status = (int) value;
        return WIFSTOPPED(status);
}
static inline FiHInt t934WSTOPSIG(FiSInt value)
{
        int status = (int) value;
        return (FiHInt) WSTOPSIG(status);
}
static inline FiBool t934WIFSIGNALED(FiSInt value)
{
        int status = (int) value;
        return WIFSIGNALED(status);
}
static inline FiHInt t934WTERMSIG(FiSInt value)
{
        int status = (int) value;
        return (FiHInt) WTERMSIG(status);
}
static inline FiBool t934WIFEXITED(FiSInt value)
{
        int status = (int) value;
        return WIFEXITED(status);
}
static inline FiHInt t934WEXITSTATUS(FiSInt value)
{
        int status = (int) value;
        return (FiHInt) WEXITSTATUS(status);
}
/* The adjacent pipe interface also needs native int storage rather than an
 * SInt array. Copy actual descriptors into the caller's declared carriers. */
static inline FiSInt t934Pipe(FiPtr array)
{
        int descriptors[2];
        int result = pipe(descriptors);
        if (result == 0) {
                ((FiSInt *) array)[0] = descriptors[0];
                ((FiSInt *) array)[1] = descriptors[1];
        }
        return result;
}
#endif
