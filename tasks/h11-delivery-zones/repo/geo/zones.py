"""Delivery zones: circles around a centre point."""

from dataclasses import dataclass

from geo.points import Point, distance_km, from_geojson, parse_point


@dataclass(frozen=True)
class Zone:
    name: str
    center: Point
    radius_km: float

    def contains(self, point):
        return distance_km(self.center, point) <= self.radius_km


def load_zones(config):
    """Build zones from config rows {"name", "center": "lat,lon", "radius_km"}."""
    return [Zone(row["name"], parse_point(row["center"]), float(row["radius_km"]))
            for row in config]


def zone_for(order, zones):
    """Return the name of the first zone containing the order, or None.

    `order["location"]` is the geocoded GeoJSON position of the address.
    """
    point = from_geojson(order["location"])
    for zone in zones:
        if zone.contains(point):
            return zone.name
    return None
