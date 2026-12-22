------------------------------ sit_maple.as ------------------------------
--
-- Basic Maple - Aldor Interface
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"

macro {
	TREE	== ExpressionTree;
	PTREE	== Partial TREE;
}


-- Historical documentation: Maple: Manuel Bronstein; 15/04/98; created.
+++: Maple provides utilities that allow its clients to batch Maple sessions and recover
+++: the output.
Maple:with {
	+++: Returns the input stream for the maple session.
	+++:
	+++: Use that stream to send sequences of valid maple commands, making sure that all the
	+++: commands are terminated with `:` in order to avoid any printing from Maple. Do not
	+++: use any of Maple's printing functions. Note that the system maple is not started
	+++: until 'run' is called.
	+++:
	+++: $m$ denotes a maple session.
	input: % -> TextWriter;
	+++: Creates a maple session, by associating unique communications channels to and from
	+++: that session.
	+++:
	+++: The maple input and output files used for communication are located in the /tmp
	+++: directory and are deleted after the session is run, unless the call maple(true) is
	+++: used, in which case they remain and can be inspected. Note that the system maple is
	+++: not started until 'run' is called.
	maple: (debug?:Boolean == false) -> %;
	+++: Launches the system maple and executes all the commands that were sent to the input
	+++: stream of the session. Returns the expression tree corresponding to the value
	+++: returned by the last maple command executed.
	+++:
	+++: This example shows how to call Maple to compute the integral of the $\sth{5}$
	+++: Legendre polynomial:
	+++:
	+++: ~~~aldor
	+++: import from Integer, Maple, ExpressionTree, Partial ExpressionTree;
	+++:
	+++: n := 5;
	+++: -- create a session (maple is not launched but a unique link is created)
	+++: mapl := maple();
	+++:
	+++: -- send the maple code to compute the integral of the n-th legendre poly
	+++: -- note that all the maple commands are terminated with ":"
	+++: -- so that they do not generate any output
	+++: -- here again, nothing happens, the commands are only stored
	+++: input(mapl) << "with(orthopoly): p := P(" << n << ", x): int(p, x):";
	+++:
	+++: -- now launch maple and recover the result of the last command ("int")
	+++: tree := run mapl;
	+++:
	+++: failed? tree => error "Unable to parse Maple's output";
	+++: retract tree;
	+++: ~~~
	+++:
	+++: Running the above code produces the following expression tree:
	+++:
	+++: ~~~aldor
	+++: (+ (- (* (/ 21 16) (^ x 6)) (* (/ 35 16) (^ x 4))) (* (/ 15 16) (^ x 2)))
	+++: ~~~
	+++:
	+++: Arguments: $m$: a maple session.
	run: % -> PTREE;
} == add {
	Rep == Record(nam:String, inp:File, del?:Boolean);
	import from Rep;

	local name(m:%):String		== rep(m).nam;
	local file(m:%):File		== rep(m).inp;
	local delete?(m:%):Boolean	== rep(m).del?;
	local outputName(m:%):String	== name(m) + ".out";
	input(m:%):TextWriter	== { import from File; file(m)::TextWriter; }

	maple(debug?:Boolean):% == {
		import from Character, File, MachineInteger;
		TRACE("maple::maple(): debug? = ", debug?);
		s := uniqueName "/tmp/sumitMaple";
		TRACE("maple::maple(): s = ", s);
		m := per [s, open(s,fileWrite + fileText), ~debug?];
		-- Maple hack: _sumitMapleVersion is 1 for V.4, 0 for V.5
		input(m) << "1:1:_sumitMapleVersion := length(_"_"):" <<newline;
		m;
	}

	run(m:%):PTREE == {
		import from Character, String, File, MachineInteger;
		import from TextReader, InfixExpressionParser;
		import { fiSystemVoid: Pointer -> () } from Foreign;
		TRACE("maple::run: ", name m);
		-- Maple hack: _sumitMapleVersion is 1 for V.4, 0 for V.5
		input(m) << "if _sumitMapleVersion = 0 then ";
		input(m) << "printf(`%a\n`, eval(`%`)) else ";
		input(m) << "printf(`%a\n`, eval(`_"`)) fi: done:" << newline;
		close! file m;
		sout := outputName m;
		cmd := "maple -q < " + name(m) + " > " + sout;
		TRACE("maple::run: cmd = ", cmd);
		fiSystemVoid pointer cmd;
		out := open(sout, fileRead + fileText);
		ans := parse! parser(out::TextReader);
		if delete? m then {
			remove name m;
			remove sout;
		}
		ans;
	}
}
