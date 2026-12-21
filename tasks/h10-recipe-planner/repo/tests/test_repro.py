from planner import parse_cookbook, shopping_list

COOKBOOK = """
# pancakes (serves 4)
200 g flour
2 pcs egg
"""


def test_same_recipe_twice():
    book = parse_cookbook(COOKBOOK)
    needed = shopping_list([("pancakes", 8), ("pancakes", 2)], book)
    assert needed[("flour", "g")] == 500
    assert needed[("egg", "pcs")] == 5
