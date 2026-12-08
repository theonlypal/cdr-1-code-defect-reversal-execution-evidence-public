"""Independent executable specifications. No fixture generator or model output is imported."""

def expected(family, variant, n):
    k = variant + 3
    a, b = k+1, 2*k+2
    if family == "cartons":
        return next(c for c in range(n+1) if c*k >= n)
    if family == "tick_count":
        return sum(x % k == 0 for x in range(1, n))
    if family == "cycle_slot":
        pos = a
        for _ in range(n):
            pos = 0 if pos == b-1 else pos+1
        return pos
    if family == "band":
        return int(n in set(range(a, b+1)))
    if family == "credits":
        return sum(2 if item <= a else k for item in range(1, n+1))
    if family == "nearest":
        return next(d for d in range(66) if n-d in (a, b) or n+d in (a, b))
    if family == "mirror":
        pos, direction = 0, 1
        for _ in range(n):
            pos += direction
            if pos in (0, k):
                direction = -direction
        return pos
    if family == "overtime":
        hours, vouchers = n, 0
        while hours >= k:
            hours -= k
            vouchers += 2
        return vouchers + int(hours == k-1)
    if family == "spacing":
        return sum(pos % k == 0 for pos in range(n))
    if family == "window":
        return sum(list(range(1, n+1))[-k:])
    if family == "round_up":
        return next(q for q in range(n, n+k) if q % k == 0)
    if family == "runs":
        colors = [1]*k + [0]*(b-k)
        return sum((colors*65)[:n])
    raise ValueError(family)
