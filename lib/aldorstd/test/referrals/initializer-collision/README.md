# F2: native file-initializer name collision

The two provider filenames differ after `lib1-initializer`. They export distinct
functions but generated objects both define `INIT__0_lib1_MINUS_initializer`.
A client explicitly linking both fails with a duplicate symbol. In the initial
Std archive, the analogous `linear-aggregate-types` / `linear-aggregate-memberships`
collision instead suppressed one initializer and left its global closure null.

From this directory in a scratch copy, using a verified ALDORROOT and its PATH:

```sh
aldor -laxllib -Q0 -Fao -Fo lib1-initializer-first.as
aldor -laxllib -Q0 -Fao -Fo lib1-initializer-second.as
aldor -laxllib -Q0 -Fao -Fc -Fx=client client.as \
  lib1-initializer-first.o lib1-initializer-second.o
```

Repeat with Q3. Both sealed1.5.10 and the LIB1 combined compiler at d68e0a4d
fail the native link in both variants. These are four reproduced failures,
not passing tests. Exact commands, exits and diagnostics are retained in
`dev/notes/lib1-evidence/initializer-collision/results.json`. No compiler fix
is included. New library source basenames use distinct prefixes; public
mathematical and collection interfaces are unchanged.
