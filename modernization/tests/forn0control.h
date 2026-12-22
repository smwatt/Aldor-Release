/* Execution setup only: real POSIX environment and write-error controls.
 * No Foreign Lisp providers or replacement libc functions are defined.
 */
#ifndef ALDOR_TEST_FORN0_CONTROL_H
#define ALDOR_TEST_FORN0_CONTROL_H
#include "foam_c.h"
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <unistd.h>

static inline FiSInt forn0ControlChange(void)
{
        return (FiSInt) setenv("ALDOR_FORN0_VALUE", "changed environment", 1);
}
static inline FiSInt forn0ControlEOF(void)
{
        return (FiSInt) EOF;
}
static inline FiSInt forn0ControlBrokenPipe(void)
{
        int descriptors[2];
        if (pipe(descriptors) != 0) return -1;
        if (signal(SIGPIPE, SIG_IGN) == SIG_ERR ||
            setvbuf(stdout, NULL, _IONBF, 0) != 0 ||
            dup2(descriptors[1], STDOUT_FILENO) < 0) {
                close(descriptors[0]);
                close(descriptors[1]);
                return -1;
        }
        close(descriptors[0]);
        close(descriptors[1]);
        return 0;
}
#endif
