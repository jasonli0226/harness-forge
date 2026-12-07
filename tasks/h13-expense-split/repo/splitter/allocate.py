"""Allocating an integer number of cents by weight."""


def allocate(cents, weights):
    """Split integer `cents` into shares proportional to `weights`.

    Uses the largest-remainder method: every share gets its rounded-down
    portion, and the leftover cents go one each to the largest remainders
    (earlier positions win ties). Shares always sum exactly to `cents`.
    A negative `cents` (a refund) is split the same way, with negative shares.
    """
    if not isinstance(cents, int):
        raise TypeError("cents must be an int")
    if not weights or any(w < 0 for w in weights) or sum(weights) == 0:
        raise ValueError("weights must be non-negative and not all zero")
    if cents < 0:
        return [-share for share in allocate(-cents, weights)]
    total = sum(weights)
    shares = [cents * w // total for w in weights]
    remainders = [cents * w % total for w in weights]
    leftover = cents - sum(shares)
    order = sorted(range(len(weights)), key=lambda i: -remainders[i])
    for i in order[:leftover]:
        shares[i] += 1
    return shares
