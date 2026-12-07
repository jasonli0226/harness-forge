"""Estimating what a meal plan costs."""

from planner.scale import scale_recipe


def plan_cost(plan, cookbook, prices):
    """Return the cost of `plan`, given `prices` per unit of each item.

    `prices` maps (item, unit) to the price of one unit.
    """
    total = 0.0
    for name, servings in plan:
        for ingredient in scale_recipe(cookbook[name], servings)["ingredients"]:
            total += ingredient["qty"] * prices[(ingredient["item"], ingredient["unit"])]
    return round(total, 2)
