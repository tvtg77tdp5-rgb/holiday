import math
from collections.abc import Iterable

EARTH_RADIUS_M = 6_371_008.8
Coordinate = tuple[float, float]


def haversine_distance_m(start: Coordinate, end: Coordinate) -> float:
    lat1, lon1 = map(math.radians, start)
    lat2, lon2 = map(math.radians, end)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(h)))


def great_circle_points(
    start: Coordinate, end: Coordinate, ranges_m: Iterable[float]
) -> list[Coordinate]:
    distance_m = haversine_distance_m(start, end)
    if distance_m <= 0:
        raise ValueError("Source and receiver must be distinct")

    lat1, lon1 = map(math.radians, start)
    lat2, lon2 = map(math.radians, end)
    dlon = lon2 - lon1
    bearing = math.atan2(
        math.sin(dlon) * math.cos(lat2),
        math.cos(lat1) * math.sin(lat2)
        - math.sin(lat1) * math.cos(lat2) * math.cos(dlon),
    )

    points = []
    for range_m in ranges_m:
        angular = float(range_m) / EARTH_RADIUS_M
        lat = math.asin(
            math.sin(lat1) * math.cos(angular)
            + math.cos(lat1) * math.sin(angular) * math.cos(bearing)
        )
        lon = lon1 + math.atan2(
            math.sin(bearing) * math.sin(angular) * math.cos(lat1),
            math.cos(angular) - math.sin(lat1) * math.sin(lat),
        )
        points.append(
            (math.degrees(lat), (math.degrees(lon) + 540) % 360 - 180)
        )
    return points
