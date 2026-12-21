"""Loyalty point rules.

An order earns points on the amount the member actually pays for it, after
any discount code; the member's tier bonus is then applied to those points.
"""

CENTS_PER_POINT = 100
TIER_MULTIPLIERS = {"basic": 1, "silver": 1.5, "gold": 2}


def points_for(amount_cents):
    """Points earned for spending `amount_cents`: one per whole dollar.

    Fractions of a dollar earn nothing, and negative amounts earn 0.
    """
    return max(amount_cents, 0) // CENTS_PER_POINT


def with_tier_bonus(points, tier):
    """Apply the member tier's multiplier, rounding down."""
    return int(points * TIER_MULTIPLIERS[tier])
