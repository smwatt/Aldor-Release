#include "axllib.as"
#library Forn0 "forn0.ao"
import from Forn0, String, Machine;
import {
        forn0GetEnvBorrowed: BArr -> BPtr;
        forn0Puts: BPtr -> BSInt;
} from Foreign C "forn0c.h";
import {
        forn0ControlChange: () -> BSInt;
        forn0ControlBrokenPipe: () -> BSInt;
        forn0ControlEOF: () -> BSInt;
} from Foreign C "forn0control.h";

#if BrokenPipeControl
if (forn0ControlBrokenPipe() ~= 0)::Boolean then error "pipe setup";
value: BPtr := forn0GetEnvBorrowed data("ALDOR__FORN0__VALUE");
status: BSInt := forn0Puts value;
if (0 <= status)::Boolean then error "puts failure sign";
if (status ~= forn0ControlEOF())::Boolean then error "puts EOF transport";
#else
-- Use a real managed String allocation for the input, not a C literal cast.
name: String := copy("ALDOR__FORN0__VALUE");
if showEnv(name) ~= name then error "name return transport";
if showEnv("ALDOR__FORN0__EMPTY") ~= "ALDOR__FORN0__EMPTY" then error "empty";
if showEnv("ALDOR__FORN0__MISSING") ~= "ALDOR__FORN0__MISSING" then error "missing";
if not (nil?(forn0GetEnvBorrowed data("ALDOR__FORN0__MISSING"))::Boolean) then
        error "missing must be null";
-- The previous borrow ended inside showEnv, before this environment change.
if (forn0ControlChange() ~= 0)::Boolean then error "environment update";
if showEnv(name) ~= name then error "updated name";
value: BPtr := forn0GetEnvBorrowed data(name);
if (forn0Puts(value) < 0)::Boolean then error "puts success transport";
dispose! name;
#endif
