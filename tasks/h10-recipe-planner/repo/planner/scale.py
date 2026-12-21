"""Scaling recipes to a number of servings."""


def scale_recipe(recipe, servings):
    """Return a copy of `recipe` with quantities adjusted to `servings`.

    Quantities are rounded to 2 decimals. The input recipe, including its
    ingredient list, is not modified.
    """
    if servings <= 0:
        raise ValueError("servings must be positive")
    factor = servings / recipe["serves"]
    scaled = dict(recipe)
    scaled["serves"] = servings
    for ingredient in scaled["ingredients"]:
        ingredient["qty"] = round(ingredient["qty"] * factor, 2)
    return scaled
