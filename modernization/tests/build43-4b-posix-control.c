#include "t934posix.h"
#include <assert.h>
#include <signal.h>
#include <stdio.h>

int main(void)
{
        FiPtr status = t934StatusNew();
        pid_t child;
        assert(status);
        child = fork();
        assert(child >= 0);
        if (!child) _exit(23);
        assert(wait(status) == child);
        assert(t934WIFEXITED(t934StatusValue(status)));
        assert(t934WEXITSTATUS(t934StatusValue(status)) == 23);
        assert(!t934WIFSIGNALED(t934StatusValue(status)));

        child = fork();
        assert(child >= 0);
        if (!child) { raise(SIGSTOP); _exit(8); }
        assert(waitpid(child, status, WUNTRACED) == child);
        assert(t934WIFSTOPPED(t934StatusValue(status)));
        assert(t934WSTOPSIG(t934StatusValue(status)) == SIGSTOP);
        assert(kill(child, SIGCONT) == 0);
        assert(waitpid(child, status, 0) == child);
        assert(t934WIFEXITED(t934StatusValue(status)));
        assert(t934WEXITSTATUS(t934StatusValue(status)) == 8);

        child = fork();
        assert(child >= 0);
        if (!child) { raise(SIGTERM); _exit(99); }
        assert(waitpid(child, status, 0) == child);
        assert(t934WIFSIGNALED(t934StatusValue(status)));
        assert(t934WTERMSIG(t934StatusValue(status)) == SIGTERM);
        assert(!t934WIFEXITED(t934StatusValue(status)));
        t934StatusFree(status);

        {
                FiSInt descriptors[2] = {-1, -1};
                char byte = 0;
                assert(t934Pipe(descriptors) == 0);
                assert(write((int) descriptors[1], "x", 1) == 1);
                assert(read((int) descriptors[0], &byte, 1) == 1 && byte == 'x');
                assert(close((int) descriptors[0]) == 0);
                assert(close((int) descriptors[1]) == 0);
        }
        puts("POSIX STATUS PASS");
        return 0;
}
