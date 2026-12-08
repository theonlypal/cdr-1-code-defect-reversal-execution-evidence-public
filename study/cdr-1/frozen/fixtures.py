"""Build the twelve finite-domain code-review families. Returned sources never contain state labels."""
from textwrap import indent

DOMAIN = range(65)
FAMILIES = (
    "cartons", "tick_count", "cycle_slot", "band", "credits", "nearest",
    "mirror", "overtime", "spacing", "window", "round_up", "runs",
)

def triplet(family, variant):
    k = variant + 3
    a, b = k + 1, 2 * k + 2
    if family == "cartons":
        contract = f"Return the minimum number of cartons of capacity {k} needed to hold n items. An empty order takes zero cartons."
        forms = [f"return (n + {k-1}) // {k}", f"return (n + {k-2}) // {k}", f"return -(-n // {k})"]
    elif family == "tick_count":
        contract = f"Return how many positive multiples of {k} are strictly less than n. Zero is never counted."
        forms = [f"return max(0, (n - 1) // {k})", f"return n // {k}", f"return len(range({k}, n, {k}))"]
    elif family == "cycle_slot":
        contract = f"A dial has {b} positions numbered 0 through {b-1}. Start at {a}, advance n positions clockwise, and return the final position number."
        forms = [f"return (n + {a}) % {b}", f"return (n + {a}) % {b-1}", f"return divmod({a} + n, {b})[1]"]
    elif family == "band":
        contract = f"Return 1 if n is in the closed interval [{a}, {b}], and return 0 otherwise."
        forms = [f"return int({a} <= n <= {b})", f"return int({a} <= n < {b})", f"return int(n in range({a}, {b+1}))"]
    elif family == "credits":
        contract = f"The first {a} units cost 2 credits each, and every additional unit costs {k} credits. Return the total for n units."
        forms = [f"return 2*min(n, {a}) + {k}*max(0, n-{a})", f"return 2*min(n, {a}) + {k}*max(0, n-{a+1})", f"if n <= {a}:\n    return 2*n\nreturn {2*a} + (n-{a})*{k}"]
    elif family == "nearest":
        contract = f"Markers lie at {a} and {b} on a number line. Return the distance from n to the nearer marker."
        forms = [f"return min(abs(n-{a}), abs(n-{b}))", f"return min(abs(n-{a}), abs(n-{b+1}))", f"return min(abs(pos-n) for pos in ({a}, {b}))"]
    elif family == "mirror":
        contract = f"A pointer starts at 0, advances by one each step until it reaches {k}, then reverses by one until it reaches 0, and repeats. Return its position after n steps."
        forms = [f"r = n % {2*k}\nreturn min(r, {2*k}-r)", f"r = n % {2*k-1}\nreturn min(r, {2*k}-r)", f"return {k} - abs((n % {2*k}) - {k})"]
    elif family == "overtime":
        contract = f"Each complete group of {k} hours earns 2 vouchers. A remainder of at least {k-1} hours earns one more voucher. Return the voucher total for n hours."
        forms = [f"q, r = divmod(n, {k})\nreturn 2*q + int(r >= {k-1})", f"q, r = divmod(n, {k})\nreturn 2*q + int(r > {k-1})", f"return 2*(n // {k}) + int(n % {k} == {k-1})"]
    elif family == "spacing":
        contract = f"Slots are numbered from 0. A flag is placed at slot 0 and every {k} slots thereafter. Return the number of flags among the first n slots."
        forms = [f"return len(range(0, n, {k}))", f"return len(range(0, n+1, {k}))", f"return (n + {k-1}) // {k}"]
    elif family == "window":
        contract = f"Return the sum of the last {k} positive integers up through n. If there are fewer than {k}, sum all positive integers through n."
        forms = [f"return sum(range(max(1, n-{k}+1), n+1))", f"return sum(range(max(1, n-{k}), n+1))", f"m = min(n, {k})\nreturn m * (2*n - m + 1) // 2"]
    elif family == "round_up":
        contract = f"Return the smallest multiple of {k} greater than or equal to n. Zero is a multiple."
        forms = [f"return ((n+{k-1}) // {k}) * {k}", f"return ((n+{k}) // {k}) * {k}", f"return n + (-n % {k})"]
    elif family == "runs":
        contract = f"Each repeating block of {b} positions begins with {k} blue positions and ends with {b-k} white positions. Return the number of blue positions in the first n positions."
        forms = [f"q, r = divmod(n, {b})\nreturn q*{k} + min(r, {k})", f"q, r = divmod(n, {b})\nreturn q*{k} + min(r, {k-1})", f"return sum(i % {b} < {k} for i in range(n))"]
    else:
        raise ValueError(family)
    # Counterbalance the two valid surface forms across triplets.
    if (variant + FAMILIES.index(family)) % 2:
        forms[0], forms[2] = forms[2], forms[0]
    return contract, ["def review_value(n):\n" + indent(f, "    ") + "\n" for f in forms]
