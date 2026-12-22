-- Appended to the actual t934 source fixture for independent execution checks.
import from Process, Boolean, SingleInteger, HalfInteger;
import {
        __exit: BSInt -> ();
} from Foreign C "<unistd.h>";
import {
        raise: BSInt -> BSInt;
        SIGTERM: BSInt;
} from Foreign C "<signal.h>";

check(value: Boolean): () == if not value then error "process contract";
(child, inChild?) := fork()$Process;
if inChild? then __exit((7@SingleInteger)::BSInt);
(dead, standard?, code) := wait()$Process;
check(standard? and code::SingleInteger = 7 and pid(dead) = pid(child));
(child, inChild?) := fork()$Process;
if inChild? then { raise SIGTERM; __exit((99@SingleInteger)::BSInt); }
(dead, standard?, code) := wait()$Process;
check(not standard? and code::SingleInteger = SIGTERM::SingleInteger and pid(dead) = pid(child));
import from WaitStatus;
status := empty();
(child, inChild?) := fork()$Process;
if inChild? then __exit((11@SingleInteger)::BSInt);
got: BSInt := waitpid((pid child)::BSInt, status::BPtr, 0@BSInt);
check(got::SingleInteger = pid(child) and isStdExit?(status) and exitStatus(status)::SingleInteger = 11);
dispose! status;
(reader, writer) := pipe()$FileDescriptor;
close(reader)$FileDescriptor;
close(writer)$FileDescriptor;
print << "ALDOR PROCESS PASS" << newline;
