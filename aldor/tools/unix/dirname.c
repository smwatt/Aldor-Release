/*
 * dirname /tmp/x --> /tmp
 */

#include <stdio.h>
#include <string.h>

int
main(int argc, char **argv)
{
        int first = argc > 1 && strcmp(argv[1], "--") == 0 ? 2 : 1;
        if (argc != first + 1) {
                fprintf(stderr, "Usage: dirname [--] path\n");
                return 1;
        }
        const char *p = argv[first];
        size_t end = strlen(p);
        while (end > 1 && p[end - 1] == '/') --end;
        while (end > 0 && p[end - 1] != '/') --end;
        if (!end) puts(".");
        else {
                while (end > 1 && p[end - 1] == '/') --end;
                fwrite(p, 1, end, stdout);
                putchar('\n');
        }
        return ferror(stdout) ? 1 : 0;
}
