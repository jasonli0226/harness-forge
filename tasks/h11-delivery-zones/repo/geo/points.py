"""Geographic points and distances.

The geocoder returns addresses as GeoJSON positions: [longitude, latitude],
optionally followed by an altitude. Our zone configuration writes "lat,lon".
"""

import math
from typing import NamedTuple

EARTH_RADIUS_KM = 6371.0
MAX_LAT = 90.0
MAX_LON = 180.0


class Point(NamedTuple):
    lat: float
    lon: float


def _checked(lat, lon):
    lat, lon = float(lat), float(lon)
    if not -MAX_LAT <= lat <= MAX_LAT or not -MAX_LON <= lon <= MAX_LON:
        raise ValueError(f"coordinates out of range: {lat}, {lon}")
    return Point(lat, lon)


def parse_point(text):
    """Parse "lat,lon" text, as used in our zone configuration."""
    lat, lon = text.split(",")
    return _checked(lat, lon)


def from_geojson(position):
    """Convert a GeoJSON position to a Point."""
    lat, lon = position[0], position[1]
    return _checked(lat, lon)


def distance_km(a, b):
    """Great-circle distance between two Points in kilometres."""
    lat1, lon1, lat2, lon2 = map(math.radians, (a.lat, a.lon, b.lat, b.lon))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))
