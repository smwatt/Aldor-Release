/*****************************************************************************
 *
 * strops_t.c: Test string operations.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 1990-2026 Stephen M. Watt.
 */

#if !defined(TEST_STROPS) && !defined(TEST_ALL)

void testString(void) { }

#else

# include "axlgen.h"

MutString
testStrVPrintf(const char *fmt, ...)
{
        MutString  s;
        va_list argp;
        va_start(argp, fmt);
        s = strVPrintf(fmt, argp);
        va_end(argp);
        return s;
}

void
testString(void)
{
        MutString  s0, joined;
        String s, s1, s2, s3;
        int     n;

        /* C99 measurement must use the same formatter as emission. The old
         * vxprintf estimate allocated only the "too wide" marker, then let
         * vsprintf overwrite it with thousands of actual digits. */
        s0 = strPrintf("%.2000f", 1.25);
        if (strlen(s0) != 2002 || strncmp(s0, "1.25", 4))
                bug("large precision string formatting");
        for (n = 4; n < 2002; ++n)
                if (s0[n] != '0')
                        bug("large precision digits");
        strFree(s0);
        s0 = strPrintf("%100001d", 42);
        if (strlen(s0) != 100001 || strcmp(s0 + 99999, "42"))
                bug("large width string formatting");
        strFree(s0);

        {
                char expected[512];
                int  length = snprintf(expected, sizeof expected, "%f", 1e300);
                s0 = testStrVPrintf("%f", 1e300);
                if (length < 256 || strlen(s0) != (size_t) length ||
                    strcmp(s0, expected))
                        bug("large float buffered formatting");
                strFree(s0);
        }

        s0 = testStrVPrintf("100%% complete");
        if (strcmp(s0, "100% complete"))
                bug("literal percent buffered formatting");
        strFree(s0);

        s1 = "Pre";  s2 = "Prefix";  s3 = "Postfix";
        printf("strIsPrefix:\n");
        s = strIsPrefix(s1, s2);
        if (s != 0) {
                printf("The prefix is \"%s\", ",s1);
                printf("the rest is \"%s\".\n",s);
        }
        printf("strIsSuffix:\n");
        s = strIsSuffix("fix", s3);
        if (s != 0) {
                printf("\"%s\" is a suffix of \"%s\".\n",s,s3);
        }
        printf("strMatch:\n");
        printf("The first %d characters of \"%s\" and \"%s\" match.\n",
#if EDIT_1_0_n1_07
                (int) strMatch(s2, s3),s2,s3);
#else
                strMatch(s2, s3),s2,s3);
#endif

        printf("strCopy:\n");
        s0 = strCopy(s2);
        printf("\"%s\" and \"%s\" match\n",s2,s0);

        printf("strFree:\n");
        strFree(s0);

        n = 3;
        printf("strnCopy:\n");
        s0 = strnCopy(s2,n);
        printf("The first %d characters of \"%s\" are \"%s\".\n",n,s2,s0);
        strFree(s0);

        printf("strConcat, strLength:\n");
        printf("Concatenating \"%s\" and \"%s\" yields:\n",s1,s3);
        s0 = strConcat(s1,s3);
#if EDIT_1_0_n1_07
        printf("\"%s\", of length %d.\n",s0, (int) strLength(s0));
#else
        printf("\"%s\", of length %d.\n",s0,strLength(s0));
#endif
        strFree(s0);

        printf("strlConcat:\n");
        printf("Concatenating \"%s\", \"%s\" and \"%s\" yields:\n",s1,s2,s3);
        joined = strlConcat((String) s1, (String) s2, (String) s3, (String) NULL);
        printf("\"%s\"\n",joined);
        strFree(joined);

        printf("strPrintf/strVPrintf:\n");
        printf             ("%s--%s--%s--%d--%10.4g\n", s1, s2, s3, 13, 3.14);
        s0 = strPrintf     ("%s--%s--%s--%d--%10.4g\n", s1, s2, s3, 13, 3.14);
        printf("%s", s0);
        strFree(s0);
        s0 = testStrVPrintf("%s--%s--%s--%d--%10.4g\n", s1, s2, s3, 13, 3.14);
        printf("%s", s0);
        strFree(s0);

        printf("strPrint:\n");
        strPrint(osStdout, "The rain's flat by `\\/' gum!, he \"said\". \012",
                '"', '"', '\\', "\\%#o");
        printf("\n");
        strPrint(osStdout, "The rain's flat by `\\/' gum!, he \"said\". \012",
                '`', '\'', '!', "!x%x");
        printf("\n");
}

#endif
