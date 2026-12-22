------------------------- sit_heugcd.as ----------------------------
#include "algebra"


-- Historical documentation: HeuristicGcd: Manuel Bronstein; 13/8/94; created.
+++: HeuristicGcd provides an implementation of the HEUGCD algorithm for univariate
+++: polynomials over the integers.
+++:
+++: $Z$ denotes an integer-like ring. $P$ denotes polynomials over Z.
HeuristicGcd(Z:IntegerCategory, P:UnivariatePolynomialAlgebra0 Z): with {
		+++: Returns $-m/2 ≤ r < m/2$ such that $n ≡ r \pmod m$.
		balancedRemainder: (Z, Z) -> Z;
		+++: Returns $(g, q_1, q_2)$ such that $g = \gcd(p_1, p_2)$, $p_1 = g q_1$ and
		+++: $p_2 = g q_2$.
		+++:
		+++: This heuristic can fail in theory, in which case (failed, $p_1, p_2$) is
		+++: returned, although this has never been reported.
		heuristicGcd: (P, P) -> (Partial P, P, P);
		+++: Returns the unique polynomial $p$ such that $p(n) = m$ and
		+++:
		+++: $$
		+++: \vert\vert p \vert\vert_∞ ≤ \frac{n - 1}2\,.
		+++: $$
		+++:
		+++: The above bound is useful when an upper bound $M$ on
		+++: $\vert\vert p \vert\vert_∞$ is known a priori, since it is then sufficient
		+++: to take $n ≥ 2 M + 1$.
		+++:
		+++: $n$ denotes a point. $m$ denotes the value of the desired polynomial at n.
		radixInterpolate: (Z, Z) -> P;
} == add {
	-- From Zippel, "Effective Polynomial Computation",
	-- sec. 15.1 on HeuristicGCD
	heuristicGcd(p:P, q:P):(Partial P, P, P) == {
		import from Boolean, Integer, Z, Partial P;
		zero? p => ([q], 0, 1); zero? q => ([p], 1, 0);
		TIMESTART;
		d := next min(degree p, degree q);
		(cp, p) := primitive p; (cq, q) := primitive q;
		bound := (d * 2^d)::Z * max(height p, height q);
		for i in 1..100@Integer repeat {
			e := bound + random()@Z;
			h := primitivePart radixInterpolate(e, gcd(p e, q e));
			~failed?(pquo := exactQuotient(p, h)) and
				~failed?(qquo := exactQuotient(q, h)) => {
					(g, cp, cq) := gcdquo(cp, cq);
					TIME("heuristicGcd:success at ");
					return([times!(g, h)],
						times!(cp, retract pquo),
						times!(cq, retract qquo));
			}
		}
		TIME("heuristicGcd:failure at ");
		(failed, p, q);
	}

	balancedRemainder(a:Z, b:Z):Z == {
		assert(b > 0);
		r := a rem b;
		r < b quo 2 => r;
		r - b;
	}

	-- From Zippel, "Effective Polynomial Computation",
	-- sec. 15.1 on HeuristicGCD
	radixInterpolate(point:Z, image:Z):P == {
		assert(point > 0);
		p:P := 0;
		d:Integer := 0;
		while image ~= 0 repeat {
			h := balancedRemainder(image, point);
			p := add!(p, h, d);
			image := (image - h) quo point;
			d := next d;
		}
		p;
	}
}
