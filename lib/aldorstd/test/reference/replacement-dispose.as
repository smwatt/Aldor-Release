-- Source of the external lowering blocker, not a destructive execution test.
#include "axllib"
import {BIntDispose:BBInt->();}from Builtin;
export {l11OldDispose:BBInt->();}to Foreign C;
l11OldDispose(x:BBInt):()==BIntDispose x;
