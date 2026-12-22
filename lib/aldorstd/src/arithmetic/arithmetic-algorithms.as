---- arithmetic-algorithms.as: Aldor support for arithmetic algorithms.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

#include "axllib"
#include "aldorstd-internal/storage.as"

+++ Algorithms use unsigned little-endian magnitudes and caller-owned storage.
+++ High zero digits and empty zero operands are permitted. Indices are absolute.
+++ Every source digit must be initialized. No operation allocates storage.
+++ Result/workspace extents are fixed; partial or exact output/input aliasing is
+++ forbidden. The two read-only operands may overlap. Workspace contents need
+++ no initialization and have no specified value on return.
MultiplyAlgorithm:Category==with {
 +++ Sufficient workspace extent in digits for overwriting multiplication.
 +++ Reject unrepresentable extent arithmetic before allocating/calling.
 workspaceSize:(xLength:Nat,yLength:Nat)->(digits:Nat);
 +++ Overwrite all r, including unused high digits, with x*y.
 +++ Require length(r)>=length(x)+length(y) and workspace>=workspaceSize.
 +++ r and workspace must be disjoint from each other and both operands.
 +++ Destination contents need no initialization. No storage allocation.
 setMul!:(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,workspace:DigitSpanRW)->();
 +++ Internal scalar calling boundary for algorithm composition. Same overwrite,
 +++ workspace and disjointness contracts as the span entry. Each array/start/
 +++ extent triple denotes the corresponding existing span; no descriptor or
 +++ storage allocation is permitted. This entry allows an opaque supplied
 +++ algorithm to consume locally described subranges without escaping Records.
 setMul!:(r:NewArray(Digit),rStart:Index,rLength:Nat,
          x:NewArray(Digit),xStart:Index,xLength:Nat,
          y:NewArray(Digit),yStart:Index,yLength:Nat,
          workspace:NewArray(Digit),workspaceStart:Index,workspaceLength:Nat)->();
 +++ Sufficient workspace extent for accumulating multiplication.
 addMulWorkspaceSize:(xLength:Nat,yLength:Nat)->(digits:Nat);
 +++ old(r)+x*y=new(r)+carryOut*B^length(r), B=2^64.
 +++ Require initialized r, length(r)>=length(x)+length(y), sufficient
 +++ addMulWorkspaceSize workspace, and the disjointness above.
 +++ Return 0 or 1. Empty product changes nothing and returns zero.
 +++ No storage allocation, including entry points and recursive calls.
 addMul!:(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,workspace:DigitSpanRW)->(carryOut:Digit);
}

+++ Common contract for ClassicalDivision(M:MultiplyAlgorithm) and
+++ ReciprocalDivision(M:MultiplyAlgorithm). Both algorithms are implemented.
+++ Treat high zero digits as padding; y must have nonzero significant magnitude.
+++ Let nx=significantDigits(x), ny=significantDigits(y). Require ny>0.
+++ For x>=y require quotient extent>=nx-ny+1, otherwise zero quotient extent
+++ is permitted. Require remainder extent>=min(nx,ny), including x<y.
+++ Query workspace using physical operand extents, so leading zeros never make
+++ a workspace bound insufficient. Checked size arithmetic is required.
+++ All output extents are overwritten, with high zero padding; no output
+++ initialization is needed. Inputs must be initialized and are preserved.
+++ Quotient, remainder and workspace must be mutually disjoint and disjoint
+++ from both inputs. Inputs may overlap. Remainder-only needs no quotient array.
+++ Workspace includes any multiplication workspace needed by the supplied M.
+++ Workspace contents need no initialization and are unspecified on return.
+++ Algorithms neither select their own M nor allocate storage or descriptors.
DivideAlgorithm:Category==with {
 +++ Sufficient workspace for quotient and remainder on these physical extents.
 workspaceSize:(dividendLength:Nat,divisorLength:Nat)->(digits:Nat);
 +++ x=q*y+r, 0<=r<y; extents and disjointness as above. No allocation.
 divide!:(q:DigitSpanRW,r:DigitSpanRW,x:DigitSpan,y:DigitSpan,workspace:DigitSpanRW)->();
 +++ Internal scalar boundary for generic composition over locally constructed
 +++ ranges. Each array/start/extent triple denotes the same existing span as
 +++ above. Same overwrite, capacity, aliasing and workspace contracts; allocate
 +++ neither storage nor descriptors. The ordinary span interface is unchanged.
 divide!:(q:NewArray(Digit),qStart:Index,qLength:Nat,
          r:NewArray(Digit),rStart:Index,rLength:Nat,
          x:NewArray(Digit),xStart:Index,xLength:Nat,
          y:NewArray(Digit),yStart:Index,yLength:Nat,
          workspace:NewArray(Digit),workspaceStart:Index,workspaceLength:Nat)->();
 +++ Sufficient workspace for remainder-only; no owning quotient array required.
 remainderWorkspaceSize:(dividendLength:Nat,divisorLength:Nat)->(digits:Nat);
 +++ r=x mod y, 0<=r<y; no quotient destination or storage allocation.
 remainder!:(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,workspace:DigitSpanRW)->();
}
