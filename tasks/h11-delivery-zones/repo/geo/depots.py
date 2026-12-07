"""Choosing the depot that serves an order."""

from geo.points import distance_km, from_geojson, parse_point


def nearest_depot(position, depots):
    """Return the name of the depot closest to a GeoJSON `position`.

    `depots` maps depot name to "lat,lon" text. Ties go to the name that
    sorts first.
    """
    point = from_geojson(position)
    return min(sorted(depots), key=lambda name: distance_km(parse_point(depots[name]), point))
