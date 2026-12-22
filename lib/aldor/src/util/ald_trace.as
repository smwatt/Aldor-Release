-------------------------------- ald_trace.as ------------------------------
--
-- This file provides trace activation routines needed to support
-- the -Wdebug option of the compiler
-- It is derived from the debug.as file, part of axllib, belonging to 
-- Aldor.org.
--
-- Compile any .as file with -Wdebug, then use traceActivate()$Trace and
-- traceStop()$Trace to get traces of functions from that file (PB 8/1995)
--
-- The traces look first for a function
--	dbgPrint: (TextWriter,%)->TextWriter 
-- from a type T, and fall back on << otherwise,
-- which lets you define a dbgPrint more appropriate for debugging than <<
-- You can also trace types that are not OutputType that way
--
-- Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright (c) Manuel Bronstein 2003
-- Copyright (c) INRIA 2003
-- Logiciel libaldor (c) INRIA 2003
-----------------------------------------------------------------------------

#include "aldor"

-- NB: Do not add-inherit from this package (dixit PB 8/1995)

-- Historical documentation: Trace: Peter Broadbery; 8/1995; created for axllib.
-- Historical documentation: Trace: Manuel Bronstein; 31/7/2003; adapted for libaldor and
-- renamed Trace.
+++: Tracing support for source files compiled with the Aldor -Wdebug option.
Trace: with {
	+++: Returns the full expanded name of $T$, including the arguments when
	+++: $T=F(T_1,…,T_n)$.
	name: Type -> String;
	+++: Returns the name of $T$, abbreviating constructor arguments as
	+++: $F(\ast,…,\ast)$.
	shortName: Type -> String;
	+++: Enables tracing of functions from source files compiled with -Wdebug. Full type
	+++: names are printed unless abbr? is true, in which case constructor arguments are
	+++: omitted.
	+++:
	+++: For a file foo.as containing:
	+++:
	+++: ~~~aldor
	+++: #include "aldor"
	+++: #include "aldorio"
	+++:
	+++: local fact(n:Integer):Integer == {
	+++:     assert(n >= 0);
	+++:     zero? n or one? n => 1;
	+++:     n * fact(n-1);
	+++: }
	+++:
	+++: main():() == {
	+++:     import from Boolean, Integer, Trace;
	+++:     traceActivate();
	+++:     stdout << "5! = " << fact 5 << newline;
	+++:     traceStop();
	+++:     stdout << "20! = " << fact 20 << newline;
	+++: }
	+++:
	+++: main();
	+++: ~~~
	+++:
	+++: ~~~aldor
	+++: {Line: 7 Entering: fact
	+++: {Line: 7 Entering: fact
	+++: {Line: 7 Entering: fact
	+++: {Line: 7 Entering: fact
	+++: {Line: 7 Entering: fact
	+++: Line: 11 Return: AldorInteger is: 1}
	+++: Line: 11 Return: AldorInteger is: 2}
	+++: Line: 11 Return: AldorInteger is: 6}
	+++: Line: 11 Return: AldorInteger is: 24}
	+++: Line: 11 Return: AldorInteger is: 120}
	+++: 5! = 120
	+++: 20! = 2432902008176640000
	+++: ~~~
	+++:
	+++: Compiling and running with aldor -grun -Wdebug -laldor foo.as produces the shown
	+++: output. The call fact 20 is not traced because it follows traceStop().
	traceActivate: (abbr?:Boolean == false) -> ();
	+++: Stops tracing enabled by traceActivate().
	traceStop:     () -> ();
} == add {
	-- from gf_rtime.
	macro DbgTypes == 'assign,entry,exit,dominit';
	macro I == MachineInteger;
	
	-- local state
	local doItAll   := true;
	local activated := false;
	local inDebug   := false;
	local debugAbbr := true;

	name(T:Type):String	== { import from Boolean; name(T, false); }
	shortName(T:Type):String== { import from Boolean; name(T, true); }

	-- horrible hack to get the type name,
	-- at least this avoids linking with langx.as from axllib!
	macro DN == Record(tag:I, p:Pointer);
	local name(T:Type, abbr?:Boolean):String == {
		macro DV == Record(tag:I, namer:Type -> DN);
		macro Dom == Record(dispatcher:DV, domainRep:Type);
		import from DV, Dom;
		dom := T pretend Dom;
		dn := (dom.dispatcher.namer) (dom.domainRep);
		name(dn, abbr?);
	}

	local name(dn:DN, abbr?:Boolean):String == {
		import from List DN;
		dn.tag = 0 => string(dn.p);
		dn.tag = 1 => {
			ldn := (dn.p) pretend List DN;
			assert(~empty? ldn);
			s := string(first(ldn).p) + "(";
			empty?(ldn := rest ldn) => s + ")";
			t := { abbr? => "*"; name(first ldn, abbr?) };
			s := s + t;
			while ~empty?(ldn := rest ldn) repeat {
				s := s + ",";
				t := { abbr? => "*"; name(first ldn, abbr?) };
				s := s + t;
			}
			s + ")";
		}
		empty;
	}

	--
	-- activation
	--
	traceActivate(abbr?:Boolean): () == {
		free doItAll, activated, debugAbbr;
		import { fiSetDebugVar: Pointer -> () } from Foreign;
		-- only do this once.
		if (not activated) then fiSetDebugVar(doDebug pretend Pointer);
		activated := true;
		doItAll   := true;
		debugAbbr := abbr?;
	}
	traceStop(): () == { free doItAll := false; }

	-- 
	-- The real thing
	--
	-- name is a C-string, which is not the same as a libaldor debug String
	local doDebug(kind: DbgTypes, name: Pointer, line: I, 
			T: Type, v: Pointer, v2: Pointer): () == {
		free  inDebug;
		inDebug		 => return;
		not doItAll      => return;
		inDebug := true;
		if kind = assign then doAssign(name, line, T, v pretend T, 
					       v2 pretend Boolean);
		if kind = entry  then
			 doEntry(name, line, T, v pretend Boolean);
		if kind = exit then 
			doExit(name, line, T, v pretend T, v2 pretend Boolean);
		inDebug := false;
		return;
	}

	-- f is true for parameter initialisations, 
	-- false for ordinary assignments.
	-- nme is a C-string, which is not the same as a libaldor debug String
	local doAssign(nme:Pointer, line:I, T:Type, v:T, f:Boolean): () == {
		import from TextWriter, Character, String;
		stderr << "Line " << line << ": " << string nme << " : ";
		stderr << name(T, debugAbbr) << " := ";
		printValue(T, v);
		stderr << newline;
	}

	-- v indicates if the exporter was valid
	-- T is the exporter, if v is true. 
	-- nme is a C-string, which is not the same as a libaldor debug String
	local doEntry(nme:Pointer, line: I, T: Type, v: Boolean):() == {
		import from TextWriter, Character, String;
		stderr << "{Line: " << line << " Entering: " << string nme;
		if v then stderr << " from: " << name(T, debugAbbr);
		stderr << newline;
	}

	-- f false indicates that T and v are not bone fide objects
	-- doExit1 is necessary as we don't know if T is a type at this point.
	-- nme is a C-string, which is not the same as a libaldor debug String
	local doExit(nme:Pointer,line: I,T:Type,v:T, f:Boolean): () == {
		import from TextWriter, Character, String;
		not f => stderr << "Line: " << line << "}" << newline;
		doExit1(nme, line, T, v);
	}

	-- nme is a C-string, which is not the same as a libaldor debug String
	local doExit1(nme:Pointer, line:I, T: Type, v: T): () == {
		import from TextWriter, Character, String;
		stderr << "Line: " << line << " Return: " ;
		stderr << name(T, debugAbbr) << " is: ";
		printValue(T, v);
		stderr << "}" << newline;
		
	}

	-- finding an appropriate print routine
	local printValue(T: Type, v: T): () == {
		import from TextWriter, String;
		T has (with { dbgPrint: ((TextWriter, %) ->TextWriter) }) =>
							dbgPrint(stderr, v);
		T has OutputType => stderr << v;
		stderr << "--unprintable--";
	}
		
	--
	-- type-matching predicates
	-- 
	local debugType?(T: Type): Boolean == { return true }
}

