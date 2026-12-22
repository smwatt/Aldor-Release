# Imported record-return callback format

Two ordinary AxlLib-only files reduce the next mathematical division workspace
boundary. A generic relay retains mutable copy/get/set callbacks over a private
Record(value:T), returning two T values. Both sealed1.5.10 and current9a87e1cb
accept provider/client and execute native+interpreter at Q0. At Q3, provider and
client AO compile, interpreter executes two unconditional checks, but C99 rejects
an undeclared PFmt result type on the imported copy callback. Its body allocates
the correctly remapped record format; Prog.format still has the producer index.

Read-only cause: of_inlin.cpp inlUpdateConstProg remaps return format only for
NOp (multiple results); record/trailing-record return formats also require the
existing mapping. No fix is applied in the category-parent tranche. REP1 agreed
LIB1 may own this separate optimizer correction after exact function notice.
It is distinct from REP typed-value export/Generic entry protocols and requires
no library wrapper or new representation. Records and full generated C/FOAM are
retained under dev/notes/lib1-evidence/record-callback-format/.
