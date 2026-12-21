import pytest

from geo import Point, distance_km, from_geojson, load_zones, nearest_depot, zone_for

ZONES = load_zones([
    {"name": "mitte", "center": "52.5200,13.4050", "radius_km": 3},
    {"name": "potsdam", "center": "52.3906,13.0645", "radius_km": 5},
])
DEPOTS = {"north": "52.5700,13.4000", "south": "52.4300,13.4000", "west": "52.4000,13.0700"}


def test_from_geojson_order():
    assert from_geojson([13.41, 52.52]) == Point(lat=52.52, lon=13.41)
    assert from_geojson([-73.9857, 40.7484, 12.0]) == Point(lat=40.7484, lon=-73.9857)


def test_from_geojson_rejects_bad_latitude():
    with pytest.raises(ValueError):
        from_geojson([10.0, 95.0])


def test_zone_for_second_zone_and_outside():
    assert zone_for({"location": [13.07, 52.39]}, ZONES) == "potsdam"
    assert zone_for({"location": [11.58, 48.14]}, ZONES) is None


def test_nearest_depot():
    assert nearest_depot([13.39, 52.56], DEPOTS) == "north"
    assert nearest_depot([13.41, 52.44], DEPOTS) == "south"
    assert nearest_depot([13.05, 52.41], DEPOTS) == "west"


def test_distance_sanity():
    berlin, potsdam = Point(52.52, 13.405), Point(52.3906, 13.0645)
    assert distance_km(berlin, potsdam) == pytest.approx(27.2, abs=0.5)
