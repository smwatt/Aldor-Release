---------------------------- sal_string.as ----------------------------------
--
-- This file defines 0-indexed null-terminated strings.
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	Ch == Character;
	Z  == MachineInteger;
}


-- Historical documentation: String: Manuel Bronstein; 4/10/98; created.
-- Historical documentation: StringBuffer: Manuel Bronstein; 14/11/2003; created.
+++: Null-terminated strings, $0$-indexed and without bounds checking.
String: ArrayType(Ch, PackedPrimitiveArray Ch) with {
	+++: Concatenates $s$ and $t$ by copying all their characters. Neither input is
	+++: changed or shares characters with the result. Adding the empty string on either
	+++: side therefore copies $s$. If $s$ is "abcde", then $s+(s+2)$ is
	+++: "abcdecde".
	+: (%, %) -> %;
	+++: Returns the first character of a nonempty string.
	char: % -> Ch;
	+++: Converts a character to a one-character string.
	coerce: Ch -> %;
	+++: Creates a text reader with a fresh cursor at the beginning of the string. To read
	+++: successive values, retain and reuse the reader rather than coercing the string on
	+++: every read.
	+++:
	+++: ~~~aldor
	+++: import from MachineInteger, String;
	+++: s := "  12  56";
	+++: a:MachineInteger := << s::TextReader;
	+++: b:MachineInteger := << s::TextReader;
	+++: ~~~
	+++:
	+++: ~~~aldor
	+++: import from MachineInteger, String;
	+++: s := "  12  56";
	+++: p := s::TextReader;
	+++: a:MachineInteger := << p;
	+++: b:MachineInteger := << p;
	+++: ~~~
	+++:
	+++: The first example assigns $12$ to both a and b; the second assigns $12$ to a
	+++: and $56$ to b.
	coerce: % -> TextReader;
	+++: Creates a text writer with a fresh cursor at the beginning of the string. Writes
	+++: modify the underlying characters. The string does not grow, so it must have room
	+++: for all output; writing does not protect against overwriting.
	coerce: % -> TextWriter;
	+++: Writes the message to stderr and exits.
	error: % -> Exit;
	+++: Returns a copy of $s$ without leading occurrences of $c$. If its first
	+++: character is not $c$, returns $s$ without copying.
	leftTrim: (%, Character) -> %;
        +++: Returns a copy of $s$ without trailing occurrences of $c$. If its last
        +++: character is not $c$, returns $s$ without copying.
        rightTrim: (%, Character) -> %;
        +++: Removes trailing occurrences of $c$ in place, without copying $s$.
        rightTrim!: (%, Character) -> %;
	+++: Creates $n+1$ null characters for a nonnegative size $n$, useful as a
	+++: fixed-capacity memory buffer or TextWriter destination.
	new: Z -> %;
	+++: Returns the C pointer for the null-terminated string. Use this adapter for C calls
	+++: even though it is a no-op in release builds; debug builds require it. Declare C
	+++: char* parameters as Pointer in Aldor prototypes.
	pointer: % -> Pointer;
	+++: Views a null-terminated C string at pointer $p$. Use this adapter even though it
	+++: is a no-op in release builds; debug builds require it.
	string: Pointer -> %;
	string: Literal -> %;
        +++: Copies the substring beginning at index $n$. In particular,
        +++: substring(s,0) copies the entire string.
        substring: (%, Z) -> %;
        +++: Copies the substring of length $m$ beginning at index $n$.
        substring: (%, Z, Z) -> %;
} == add {
	Rep == PackedPrimitiveArray Ch;

	pointer(s:%):Pointer		== { import from Rep; pointer rep s; }
	apply(x:%, n:Z):Ch		== { import from Rep; rep(x).n }
	set!(x:%, n:Z, y:Ch):Ch		== { import from Rep; rep(x).n := y; }
	coerce(s:%):TextReader		== textReader getc! s;
	coerce(s:%):TextWriter		== textWriter putc! s;
	new(n:Z):%			== { import from Ch; new(n, null); }
	coerce(c:Ch):%			== { import from Z; new(1, c); }
	empty:%				== { import from Z; new 0; }
	empty?(s:%):Boolean		== { import from Z; zero?(#s); }
	firstIndex:Z			== 0;
	local quote:Ch			== char "_"";
	string(l:Literal):%		== string(l pretend Pointer);
        substring(s: %, pos: Z): %	== substring(s, pos, #s - pos);
	data(s:%):PackedPrimitiveArray Ch	== rep s;

        substring(s1: %, pos: Z, len: Z): % == {
		assert(len >= 0);
		zero? len => empty;
		n := #s1;
		assert(pos >= 0); assert(pos < n);
		if len > n - pos then len := n - pos;
                s2:% := new len;
                for i in 0..len-1 repeat s2.i := s1(i + pos);
                s2;
        }

	rightTrim(s: %, c: Character): % == {
		empty? s or s(prev(#s)) ~= c => s;	-- no copy if no trim
		rightTrim!(copy s, c);
	}

	rightTrim!(s: %, c: Character): % == {
		n := prev(#s);
		while n >= 0 and s.n = c repeat { s.n := null; n := prev n };
		s;
	}

	leftTrim(s: %, c: Character): % == {
		n := prev(#s);
		n < 0 or s.0 ~= c => s;		-- no copy if no trim
		for i in 1..n repeat { s.i ~= c => return substring(s, i) }
		empty;
	}

	free!(x:%):() == {
		import from Rep;
		if ~empty? x then free! rep x;
	}

	array(a:PackedPrimitiveArray Ch, n:Z):%	== {
		import from Ch;
		a.n := null;
		per a;
	}

	resize!(s:%, n:Z):% == {
		import from Rep;
		assert(n >= 0);
		if zero?(m := #s) then {
			-- do not call resize!$Rep, that would free empty
			if n > 0 then {
				s := per new next n;
				s.0 := null;
			}
			s;
		}
		else if n > m then s := per resize!(rep s, next m, next n);
		s.n := null;
		s;
	}

	char(x:%):Ch == {
		import from Z, Boolean;
		assert(~empty? x);
		x.0;
	}

	bracket(g:Generator Ch):% == {
		import from Z, List Ch;
		l:List Ch := [g];
		zero?(n := #l) => empty;
		s:% := new n;
		i:Z := 0;
		for c in l repeat {
			s.i := c;
			i := next i;
		}
		s;
	}

	map!(f:Ch -> Ch)(s:%):% == {
		import from Z;
		n := prev(#s);
		for i in 0..n repeat s.i := f(s.i);
		s;
	}

	map(f:Ch -> Ch)(s:%):% == {
		import from Z;
		zero?(n := #s) => empty;
		t:% := new n;
		for i in 0..prev n repeat t.i := f(s.i);
		t;
	}

	copy!(t:%, s:%):% == {
		import from Boolean, Z;
		tooSmall? := (n := #s) > #t;
		if tooSmall? then t := new n;
		for i in 0..prev n repeat t.i := s.i;
		if ~tooSmall? then t.n := null;
		t;
	}

	copy(s:%):% == {
		import from Z;
		zero?(n := #s) => empty;
		t:% := new n;
		for i in 0..prev n repeat t.i := s.i;
		t;
	}

	error(a:%):Exit == {
		import from TextWriter, Ch, Z, Machine;
		stderr << a << newline;
		halt 0;
	}

	<< (p:BinaryReader):% == {
		import from Z, Ch;
		n:Z := << p;				-- read size first
		s:% := new n;
		for m in 0..prev n repeat s.m := << p;
		s;
	}

	bracket(t:Tuple Ch):% == {
		import from Z;
		zero?(n := length t) => empty;
		s := new n;
		for i in 0..prev n repeat s.i := element(t, next i);
		s;
	}

	(s:%) + (t:%):% == {
		import from Z;
		a := new(#s + #t);
		n:Z := 0;
		for c in s repeat { a.n := c; n := next n; }
		for c in t repeat { a.n := c; n := next n; }
		a;
	}

	new(n:Z, x:Ch):% == {
		import from Rep;
		assert(n >= 0);
		s := per new(next n, x);
		s.n := null;
		s;
	}

#if DEBUG
	string(p:Pointer):% == {
		import from Rep, Boolean, Ch, Z, Machine;
		import { ArrElt: (Arr, SInt) -> Char } from Builtin;
		n:Z := 0;
		s := p pretend Arr;
		while ~zero?(ord(ArrElt(s, n::SInt)::Ch)) repeat n := next n;
		per array(p, next n);
	}
#else
	-- actual size is irrelevant
	string(p:Pointer):% == { import from Rep; per array(p, 0); }
#endif

	generator(a:%):Generator Ch == generate {
		import from Boolean, Ch, Z;
		for n in 0.. while ~zero?(ord(c := a.n)) repeat yield c;
	}

	local putc!(s:%):Ch -> () == {
		i:Z := 0;
		(c:Ch):() +-> { s.i := c; free i := next i; }
	}

	-- Text-mode scanning, send eof on a null-character
	local getc!(s:%):(() -> Ch, Ch -> ()) == {
		import from Boolean, Z;
		i:Z := 0;
		(():Ch +-> {
			zero? ord(c := s.i) => eof;
			free i := next i;
			c;
		}, (c:Ch):() +-> {
			if ~(zero? i or c = eof) then {
				free i := prev i;
				s.i := c;
			}
		})
	}

	#(s:%):Z == {
		import from Boolean, Ch;
		n:Z := 0;
		while ~zero?(ord(s.n)) repeat n := next n;
		n;
	}

	(a:%) = (b:%):Boolean == {
		import from Z, Ch;
		(na := #a) ~= #b => false;
		for n in 0..prev na repeat {
			a.n ~= b.n => return false;
		}
		true;
	}

	(p:TextWriter) << (s:%):TextWriter == {
		import from Ch;
		for c in s repeat p << c;
		p;
	}

	-- strings must be either quoted, in which case they contain any char,
	-- or chains of letters and digits (no punctuation or special chars)
	<< (p:TextReader):% == {
		import from Z, Ch, List Ch;
		local c:Ch;
		while space?(c := << p) or c = newline repeat {};
		l := { c = quote => quotedString p; unquotedString(p, c) }
		s:% := new(n := #l);
		for cc in l for i in prev(n).. by -1 repeat s.i := cc;
		free! l;
		s;
	}

	-- opening quote has been read
	local quotedString(p:TextReader):List Ch == {
		import from Boolean, Ch;
		local c:Ch;
		l:List Ch := empty;
		c := << p;
		while c ~= quote repeat {
			l := cons(c, l);
			c := << p;
		}
		l;
	}

	-- first char has been read (in c), string is not quoted
	local unquotedString(p:TextReader, c:Ch):List Ch == {
		l:List Ch := empty;
		while letter? c or digit? c repeat {
			l := cons(c, l);
			c := << p;
		}
		c = newline => cons(c, l);
		push!(c, p);
		l;
	}
}

extend Enumeration(T: Tuple Type): Join(PrimitiveType, OutputType) == add {
	-- this is due to the compiler's internal handling of Enumeration
	local TT(): Tuple Pointer == T pretend Tuple Pointer;
	Rep == MachineInteger;
	import from Rep;

	(a: %) = (b: %): Boolean == rep a = rep b;

	(outp: TextWriter) << (a: %): TextWriter == {
		import from String, Tuple Pointer;
		outp << string element(TT(), next rep a);
	}
}


+++: Extensible character buffers for reading or writing an undetermined number of
+++: characters.
StringBuffer: Join(DataStructureType, PrimitiveType, OutputType) with {
	+++: Creates a text reader over the buffer.
	coerce: % -> TextReader;
	+++: Creates a text writer over the buffer. The buffer grows to accommodate all output.
	coerce: % -> TextWriter;
	+++: Creates a new empty extensible buffer.
	new: () -> %;
	+++: Returns the underlying string without copying. Later modifications to the buffer
	+++: can affect that string. Copy the returned string when independent storage is
	+++: required.
	string: % -> String;
} == add {
	Rep == Record(sz:Z, str:String);
	import from String;

	new():%			== { import from Rep, Z; per [0, empty]; }
	empty?(s:%):Boolean	== { import from Z; zero? size s; }
	string(s:%):String	== { import from Rep; rep(s).str; }
	local size(s:%):Z	== { import from Rep; rep(s).sz; }
	free!(s:%):()		== free! string s;
	coerce(s:%):TextReader	== string(s)::TextReader;
	coerce(s:%):TextWriter	== textWriter putc! s;
	(s1:%) = (s2:%):Boolean	== string(s1) = string(s2);
	(p:TextWriter) << (s:%):TextWriter	== p << string s; 

	local update!(s:%, n:Z, strg:String):() == {
		import from Rep;
		rep(s).sz := n;
		rep(s).str := strg;
	}

	local putc!(s:%):Ch -> () == {
		n := size s;
		str := string s;
		i:Z := 0;
		(c:Ch):() +-> {
			if i >= n then {
				free n := { zero? n => 1; n + n };
				free str := resize!(str, n);
				update!(s, n, str);
			}
			str.i := c;
			free i := next i;
		}
	}
}

-- readUntil! and readWhile! are documented in sal_tstream.as
extend TextReader: with {
	readUntil!: (StringBuffer, %, Ch) -> Ch;
	readWhile!: (StringBuffer, %, Ch -> Boolean) -> Ch;
} == add {
	readUntil!(s:StringBuffer, port:%, stop:Ch):Ch ==
		readWhile!(s, port, (c:Ch):Boolean +-> c ~= stop);

	readWhile!(s:StringBuffer, port:%, read?:Ch -> Boolean):Ch == {
		wr := s::TextWriter;
		c:Ch := << port;
		while c ~= eof and read? c repeat { wr << c; c := << port }
		wr << null;
		c;
	}
}

