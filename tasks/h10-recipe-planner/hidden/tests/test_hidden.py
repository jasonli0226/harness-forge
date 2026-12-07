from planner import parse_cookbook, plan_cost, scale_recipe, shopping_list

COOKBOOK = """
# pancakes (serves 4)
200 g flour
2 pcs egg
# omelette (serves 1)
3 pcs egg
10 g butter
"""
PRICES = {("flour", "g"): 0.01, ("egg", "pcs"): 0.25, ("butter", "g"): 0.02}


def test_scale_does_not_touch_input():
    book = parse_cookbook(COOKBOOK)
    scaled = scale_recipe(book["pancakes"], 2)
    assert scaled["ingredients"][0]["qty"] == 100
    assert book["pancakes"]["serves"] == 4
    assert book["pancakes"]["ingredients"][0]["qty"] == 200


def test_plan_cost_is_repeatable():
    book = parse_cookbook(COOKBOOK)
    plan = [("pancakes", 8), ("omelette", 2)]
    first = plan_cost(plan, book, PRICES)
    assert first == 6.9
    assert plan_cost(plan, book, PRICES) == first


def test_cost_then_shopping_list():
    book = parse_cookbook(COOKBOOK)
    plan_cost([("omelette", 4)], book, PRICES)
    needed = shopping_list([("omelette", 1), ("pancakes", 4)], book)
    assert needed == {("butter", "g"): 10, ("egg", "pcs"): 5, ("flour", "g"): 200}


def test_scaling_twice_from_original():
    book = parse_cookbook(COOKBOOK)
    scale_recipe(book["omelette"], 3)
    again = scale_recipe(book["omelette"], 2)
    assert [i["qty"] for i in again["ingredients"]] == [6, 20]


def test_three_mixed_meals():
    book = parse_cookbook(COOKBOOK)
    needed = shopping_list([("omelette", 2), ("pancakes", 2), ("omelette", 1)], book)
    assert needed == {("butter", "g"): 30, ("egg", "pcs"): 10, ("flour", "g"): 100}
