from geo import load_zones, zone_for

ZONES = load_zones([
    {"name": "mitte", "center": "52.5200,13.4050", "radius_km": 3},
])


def test_order_inside_zone():
    order = {"id": 17, "location": [13.4100, 52.5230]}
    assert zone_for(order, ZONES) == "mitte"
