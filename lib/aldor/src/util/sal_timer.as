------------------------------- sal_timer.as ----------------------------------
--
-- This file provides a stopwatch-style timers for code profiling
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


macro Z == MachineInteger;

-- Historical documentation: Timer: Manuel Bronstein; 1/10/98; moved from sumit to salli
-- and adapted.
+++: Stopwatch timers for process CPU time, including garbage collection. Precision
+++: depends on the operating system and can be as fine as one millisecond.
Timer: with {
	+++: Returns accumulated garbage-collection time in milliseconds over all start/stop
	+++: cycles since creation or reset. If running, includes time since the last start
	+++: without stopping or otherwise changing the timer.
	gc: % -> Z;
	+++: Returns accumulated CPU time in milliseconds over all start/stop cycles since
	+++: creation or reset, including garbage collection. If running, includes time since
	+++: the last start without stopping or otherwise changing the timer. Use gc to read the
	+++: garbage-collection component.
	+++:
	+++: This example approximates $\sum_{i=1}^n 1/i$ for positive $n$ and returns
	+++: computation time excluding the print operation.
	+++:
	+++: ~~~aldor
	+++: timeHarmonic(n:MachineInteger):MachineInteger == {
	+++:         import from MachineInteger, SingleFloat, Timer, Character, TextWriter;
	+++:         t := timer();
	+++:         m:SingleFloat := 1;
	+++:         start! t;
	+++:         for i in 2..n repeat m := m + 1 / (i::SingleFloat);
	+++:         stop! t;
	+++:         stdout << "H" << n << " = " << m << newline;
	+++:         read t;
	+++: }
	+++: ~~~
	read:   %  -> Z;
	+++: Resets accumulated times to zero, stops the timer if running, and returns it.
	reset!: %  -> %;
	+++: Starts or restarts the timer without clearing accumulated time. If already running,
	+++: has no effect and returns $0$; otherwise returns the absolute start time.
	start!: %  -> Z;
	+++: Stops the timer without clearing accumulated time. Returns milliseconds elapsed
	+++: since the last restart, or $0$ if it was not running.
	stop!:  %  -> Z;
	+++: Creates a stopped timer with accumulated time zero.
	timer:  () -> %;
} == add {
        -- time     = total accumulated time since created or reset
        -- start    = absolute time of last start
        -- gctime   = total accumulated GC-time since created or reset
        -- gcstart  = absolute GC-time of last start
        -- running? = true if currently running, false if currently stopped
	Rep == Record(time:Z,start:Z,gctime:Z,gcstart:Z,running?:Boolean);

	local start(t:%):Z		== { import from Rep; rep(t).start; }
	local gcstart(t:%):Z		== { import from Rep; rep(t).gcstart; }
	local time(t:%):Z		== { import from Rep; rep(t).time; }
	local gctime(t:%):Z		== { import from Rep; rep(t).gctime; }
	local running?(t:%):Boolean	== { import from Rep; rep(t).running?; }

	timer():% == {
		import from Rep, Z, Boolean;
		per [0, 0, 0, 0, false];
	}

	local gcTime():Z == {
		import { gcTimer: () -> Pointer } from Foreign C;
		import from Record(gc:Z);
		(gcTimer() pretend Record(gc:Z)).gc;
	}

	local cpuTime():Z == {
		import { osCpuTime: () -> Z } from Foreign C;
		osCpuTime();
	}

	gc(t:%):Z == {
		running? t => gctime t + gcTime() - gcstart t;
		gctime t;
	}

	read(t:%):Z == {
		running? t => time t + cpuTime() - start t;
		time t;
	}

	stop!(t:%):Z == {
		running? t =>
			stop!(rep t, cpuTime() - start t, gcTime() - gcstart t);
		0;
	}

	local stop!(r:Rep, elapsed:Z, gcelapsed:Z):Z == {
		import from Boolean;
		r.running? := false;
		r.time := r.time + elapsed;
		r.gctime := r.gctime + gcelapsed;
		elapsed;
	}

	start!(t:%):Z == {
		running? t => 0;
		start!(rep t, cpuTime(), gcTime());
	}

	local start!(r:Rep, time:Z, gctime:Z):Z == {
		r.start := time;
		r.gcstart := gctime;
		r.running? := true;
		time;
	}

	reset!(t:%):% == {
		import from Rep, Boolean;
		rec := rep t;
		rec.time := rec.start := rec.gcstart := 0;
		rec.running? := false;
		t
	}
}
