import pytest

from uacpy_web.geo import great_circle_points, haversine_distance_m


def test_haversine_distance_for_one_degree_latitude():
    distance = haversine_distance_m((0.0, 0.0), (1.0, 0.0))
    assert distance == pytest.approx(111_195.0, rel=1e-5)


def test_great_circle_points_include_both_endpoints():
    start = (36.0, -5.0)
    end = (36.1, -4.9)
    distance = haversine_distance_m(start, end)
    points = great_circle_points(start, end, [0.0, distance / 2, distance])

    assert points[0] == pytest.approx(start)
    assert points[-1] == pytest.approx(end)
    assert len(points) == 3


def test_great_circle_points_cross_the_antimeridian():
    points = great_circle_points((0.0, 179.9), (0.0, -179.9), [11_000.0])
    assert abs(points[0][1]) == pytest.approx(180.0, abs=0.06)


def test_coincident_points_are_rejected():
    with pytest.raises(ValueError, match="distinct"):
        great_circle_points((36.0, -5.0), (36.0, -5.0), [1.0])
