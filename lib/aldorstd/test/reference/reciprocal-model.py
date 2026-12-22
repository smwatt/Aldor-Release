"""Independent exact-integer model for the transported lower-bound Newton step.

This is mathematical evidence, not a replacement for compiled algorithm tests.
"""
import random


def reciprocal(y, n, B):
    A = B ** (2*n)
    top = y // B**(n-1)
    z = (B*B // (top+1)) * B**(n-1)
    assert 0 < z <= A//y and 3*z*y >= A
    steps = 0
    while True:
        d = A-y*z
        dz = z*d//A
        assert d >= 0
        if dz == 0:
            break
        z += dz
        steps += 1
        assert z <= A//y
    # Stalling implies z*d<A and z*y>=A/3, hence d<3*y.
    d = A-y*z
    assert d < 3*y
    corrections = d//y
    assert corrections <= 2
    z += corrections
    assert z*y <= A < (z+1)*y
    return z, steps, corrections


def staged_reciprocal(y, n, B):
    s = 1
    while y >= B**s:
        s += 1
    Y = y*B**(n-s)
    k = 1
    denominator = (Y+B**(n-k)-1)//B**(n-k)
    z = B**2//denominator
    steps = adjustments = 0
    while k < n:
        new = n
        while (new+1)//2 > k:
            new = (new+1)//2
        z *= B**(new-k)
        k = new
        denominator = (Y+B**(n-k)-1)//B**(n-k)
        A = B**(2*k)
        assert 0 < z <= A//denominator and 3*z*denominator >= A
        while True:
            residual = A-z*denominator
            if residual < 3*denominator:
                break
            delta = z*residual//A
            assert delta > 0
            z += delta
            steps += 1
            assert z <= A//denominator
        correction = residual//denominator
        assert correction <= 2
        adjustments = max(adjustments, correction)
        z += correction
        assert z == A//denominator
    assert z == B**(n+s)//y
    return z, steps, adjustments, n+s


def divide(x, y, B, padding=0):
    n = 1
    while y >= B**n:
        n += 1
    n += padding
    z, steps, corrections, h = staged_reciprocal(y, n, B)
    A = B**h
    C = B**n
    chunks = []
    while x:
        chunks.append(x % C)
        x //= C
    q = r = qcorrections = 0
    for c in reversed(chunks):
        u = r*C+c
        assert 0 <= u < A
        digit = u*z//A
        remainder = u-digit*y
        assert 0 <= remainder < 2*y
        if remainder >= y:
            digit += 1
            remainder -= y
            qcorrections += 1
        assert digit < C and remainder < y
        q = q*C+digit
        r = remainder
    return q, r, steps, corrections, qcorrections


if __name__ == '__main__':
    rng = random.Random(170064)
    count = 0
    maxima = [0, 0, 0]
    for B in [8, 16, 256, 1 << 64]:
        sizes = range(1, 4) if B < 256 else [1, 2, 3, 7, 16, 33, 65]
        for n in sizes:
            ys = [B**(n-1), B**(n-1)+1, B**n-1, B**n//2, B**n//2+1]
            ys += [rng.randrange(B**(n-1), B**n) for _ in range(25)]
            if B == 8:
                ys += list(range(B**(n-1), B**n))
            for y in ys:
                xs = [0, y-1, y, y+1, B**(2*n)-1, B**(4*n)-1]
                xs += [rng.getrandbits(64*n*ratio) for ratio in [1, 2, 4, 8, 32]] if B == 1 << 64 else []
                for x in xs:
                    q, r, *stats = divide(x, y, B, count % 3)
                    assert (q, r) == divmod(x, y)
                    maxima = list(map(max, zip(maxima, stats)))
                    count += 1
    print('PASS reciprocal mathematical model:', count, 'divisions; maxima', maxima)
