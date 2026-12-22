/* Independent calls through the installed C99 runtime ABI (no Scheme model). */
#include "foam_c.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void)
{
    const uint64_t doubles[] = {0, UINT64_C(0x8000000000000000), 1,
        UINT64_C(0x8000000000000001), UINT64_C(0x3fefffffffffffff),
        UINT64_C(0x3ff0000000000001), UINT64_C(0x3ff8000000000000),
        UINT64_C(0x4004000000000000), UINT64_C(0xbff8000000000000),
        UINT64_C(0xc004000000000000), UINT64_C(0x7fefffffffffffff)};
    const uint32_t singles[] = {0, UINT32_C(0x80000000), 1,
        UINT32_C(0x80000001), UINT32_C(0x3f7fffff), UINT32_C(0x3f800001),
        UINT32_C(0x3fc00000), UINT32_C(0x40200000), UINT32_C(0xbfc00000),
        UINT32_C(0xc0200000), UINT32_C(0x7f7fffff)};
    for (unsigned width = 32; width <= 64; width += 32) {
        for (unsigned j = 0; j < sizeof doubles / sizeof doubles[0]; ++j) {
            double d; float s; uint64_t bits = doubles[j], fraction;
            memcpy(&d, &bits, sizeof d);
            memcpy(&s, &singles[j], sizeof s);
            if (width == 32) {
                uint32_t f; float v = fiSFloFraction(s); memcpy(&f, &v, sizeof f);
                bits = singles[j]; fraction = f;
            } else {
                double v = fiDFloFraction(d); memcpy(&fraction, &v, sizeof v);
            }
            printf("F %u %llu %llu\n", width, (unsigned long long)bits,
                (unsigned long long)fraction);
            for (int mode = 0; mode < 5; ++mode) {
                FiBInt n = width == 32 ? fiSFloRound(s, mode) : fiDFloRound(d, mode);
                printf("R %u %llu %d %s\n", width, (unsigned long long)bits,
                    mode, fiBIntToString(n));
            }
            printf("T %u %llu %s\n", width, (unsigned long long)bits,
                fiBIntToString(width == 32 ? fiSFloTruncate(s) : fiDFloTruncate(d)));
        }
    }
    const char *scans[] = {"", " ", "junk", "  -junk", "+12tail", "-0",
        "  00123rest", "99999999999999999999999999999999999999",
        "-99999999999999999999999999999999999999", "1.25tail", "1e999",
        "-1e-999", "0x1.8p2tail", "inf", "nan", "7\0ignored"};
    for (unsigned j = 0; j < sizeof scans / sizeof scans[0]; ++j) {
        FiSInt n, end; FiBInt b; FiSFlo s; FiDFlo d; uint32_t sb; uint64_t db;
        fiScanSInt((FiArr)scans[j], 0, &n, &end);
        printf("I %u %ld %ld\n", j, (long)n, (long)end);
        fiScanBInt((FiArr)scans[j], 0, &b, &end);
        printf("B %u %s %ld\n", j, fiBIntToString(b), (long)end);
        fiScanSFlo((FiArr)scans[j], 0, &s, &end); memcpy(&sb, &s, sizeof sb);
        printf("S %u %u %ld\n", j, sb, (long)end);
        fiScanDFlo((FiArr)scans[j], 0, &d, &end); memcpy(&db, &d, sizeof db);
        printf("D %u %llu %ld\n", j, (unsigned long long)db, (long)end);
    }
    uint32_t state = UINT32_C(0x434c2026);
    const uint32_t special[] = {0, UINT32_C(0x80000000), 1, UINT32_C(0x80000001),
        UINT32_C(0x00800000), UINT32_C(0x7f7fffff), UINT32_C(0x7f800000),
        UINT32_C(0xff800000), UINT32_C(0x7fc00001), UINT32_C(0xffc00001)};
    for (unsigned j = 0; j < 160 + sizeof special / sizeof special[0]; ++j) {
        char buffer[96]; float x;
        state = state * UINT32_C(1664525) + UINT32_C(1013904223);
        uint32_t bits = j < 160 ? state : special[j - 160];
        memcpy(&x, &bits, sizeof x); memset(buffer, '~', sizeof buffer); buffer[95] = 0;
        FiSInt end = fiFormatSFlo(x, (FiArr)buffer, 2);
        if (buffer[end] != 0 || buffer[end + 1] != '~' || buffer[0] != '~') return 2;
        printf("P %u %ld %s\n", bits, (long)end, buffer + 2);
    }
    FiPtr pointer = malloc(32);
    if (!pointer || fiSIntToPtr(fiPtrToSInt(pointer)) != pointer) return 3;
    free(pointer);
    printf("E %ld %ld %zu %zu\n", (long)fiPlatformRTE(), (long)fiPlatformOS(),
        sizeof(FiSInt), sizeof(FiPtr));
    /* This is an observation of the unsupported implementation, not an oracle. */
    printf("U %ld\n", (long)fiSIntTimesModInv(3, 5, 7, 1.0 / 7.0));
    return 0;
}
