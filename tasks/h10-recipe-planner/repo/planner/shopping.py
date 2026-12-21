"""Building a shopping list for a meal plan."""

from collections import defaultdict

from planner.scale import scale_recipe


def shopping_list(plan, cookbook):
    """Return the total of each (item, unit) needed for `plan`.

    `plan` is a list of (recipe name, servings). The result is a dict sorted
    by item then unit.
    """
    totals = defaultdict(float)
    for name, servings in plan:
        recipe = scale_recipe(cookbook[name], servings)
        for ingredient in recipe["ingredients"]:
            totals[(ingredient["item"], ingredient["unit"])] += ingredient["qty"]
    return {key: round(totals[key], 2) for key in sorted(totals)}
