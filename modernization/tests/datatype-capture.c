/* Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE. */
#include "foam_c.h"
#include <stdio.h>
#include <stdlib.h>

static unsigned checks;
#define CHECK(test) do { ++checks; if (!(test)) { \
        fprintf(stderr, "capture failure at line %d\n", __LINE__); return 1; \
} } while (0)

int main(int argc, char **argv)
{
        FiWord local[16], expected[12];
        const FiWord guard = (FiWord)1234567;
        FiSInt count, mode, extent, i;
        if (argc == 3) {
                /* Deliberate invalid extents must retain the runtime error. */
                fiDataBufferCapture(local, (FiWord)strtol(argv[2], 0, 10),
                                    (FiSInt)strtol(argv[1], 0, 10));
                return 2;
        }
        for (count = 0; count <= 6; ++count) {
                for (mode = 0; mode <= count*2; ++mode) {
                        if (mode && mode <= count) continue;
                        extent = mode ? mode : (count > 2 ? count-2 : 0);
                        for (i = 0; i < 16; ++i) local[i] = guard;
                        for (i = 0; i < 12; ++i) {
                                fiThreadState.argBuffer[i] = (FiWord)(100+i);
                                expected[i] = i < extent ? (FiWord)(100+i) : 0;
                        }
                        CHECK(fiDataBufferCapture(local+1, (FiWord)mode, count)
                              == (FiArr)(local+1));
                        CHECK(local[0] == guard);
                        for (i = count*2+1; i < 16; ++i)
                                CHECK(local[i] == guard);
                        /* A nested call may overwrite all shared words. */
                        for (i = 0; i < 12; ++i)
                                fiThreadState.argBuffer[i] = (FiWord)999;
                        for (i = 0; i < count*2; ++i)
                                CHECK(local[i+1] == (!extent && count <= 4
                                      ? guard : expected[i]));
                }
        }
        printf("DATATYPE-CAPTURE PASS checks=%u\n", checks);
        return 0;
}
