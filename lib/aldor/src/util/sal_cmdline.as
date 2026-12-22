---------------------------- sal_cmdline.as ----------------------------------
--
-- This file provides utilities for command-line processing
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	PA == PrimitiveArray;
	A  == Array;
	Ch == Character;
	Z  == MachineInteger;
}


-- Historical documentation: CommandLine: Manuel Bronstein; 7/10/98; created.
+++: Command-line processing utilities.
CommandLine: with {
	+++: The command-line arguments, excluding the command itself.
	arguments: A String;
	+++: The command, the first word of the command line.
	command: String;
	+++: Returns every value associated with flag $c$, or an empty list if absent. The
	+++: optional string $s$ lists flag codes that cause the rest of an argument to be
	+++: skipped.
	+++:
	+++: For command line myprog -lsalli -l gmp -v, flag(char "l") returns ["salli","gmp"].
	flag: (Ch, s:String == empty) -> List String;
	+++: Tests whether flag $c$ occurs. The optional string $s$ lists flag codes that
	+++: cause the rest of an argument to be skipped.
	+++:
	+++: If the command line to the program was `myprog -lsalli -l gmp -v`, then
	+++: `flag?(char "a")` and `flag?(char "v")` both return true, while
	+++: `flag?(char "b")` and `flag?(char "a", "l")` both return false.
	flag?: (Ch, s:String == empty) -> Boolean;
} == add {
	import {
		mainArgc:  Z;
		mainArgv:  Pointer;
	} from Foreign C;

	import from Z, A String;

	-- The following is for safe conversion in the debug version
	local argv:PA Pointer	== array(mainArgv, mainArgc);

	command:String		== { import from PA Pointer; string argv 0; }
	local flagsign:Ch	== { import from String; char "-"; }

	arguments:A String == {
		import from PA Pointer;
		local locala:A String := new(prev mainArgc, "");
		for locali in 0..prev prev mainArgc repeat
			locala.locali := string argv(next locali);
		locala;
	}

	flag?(c:Ch, s:String):Boolean == {
		import from List String;
		not empty? flag(c, s);
	}

	local nextarg(i:Z, n:Z):String == {
		(i := next i) = n => empty;
		arguments i;
	}

	flag(c:Ch, s:String):List String == {
		assert(c ~= flagsign);
		import from A String, Partial String, Z;
		n := #arguments;
		l:List String := empty;
		for i in 0..prev n repeat {
			if char(arguments.i) = flagsign then {
				u := flag(arguments.i, nextarg(i, n), s, c);
				if not failed? u then l := cons(retract u, l);
			}
		}
		reverse! l;
	}

	-- TEMPORARY: SHOULD HAVE SUBSTRINGS SO NO COPY IS MADE
	local (s:String) + (n:Z):String == {
		zero? n => s;
		[s.i for i in n..#s];
	}

	local flag(arg:String, t:String, s:String, c:Ch):Partial String == {
		import from Z;
		assert(char arg = flagsign);
		n := prev(#arg);
		for i in 1..prev n repeat {
			arg.i = c => return [arg + next i];
			member?(arg.i, s) => return failed;
		}
		arg.n = c => [t];
		failed;
	}
}

#if ALDORTEST
---------------------- test sal_command.as --------------------------
#include "aldor"
#include "aldortest"

-- command line must have "-v -b -Lfoo -abar"
local flags():Boolean == {
	import from String, List String, CommandLine;
	prefix := "aleoBCDFILMPQRSUW";
	boolean := "bcdfghijkmnpqrstuvwxyzAEGHJKNOTWXYZ";
	boolfound := "";
	for c in boolean | flag?(c, prefix) repeat
		boolfound := boolfound + c::String;
	preffound := "";
	for c in prefix repeat {
		l := flag(c, prefix);
		if ~empty?(l) then {
			preffound := preffound + c::String;
			for s in l repeat preffound := preffound + s;
		}
	}
	boolfound = "bv" and preffound = "abarLfoo";
}

stderr << "Testing sal__command..." << newline;
aldorTest("flags", flags);
stderr << newline;
#endif

