import math

import pytest

from geometry_app.core import measurements
from geometry_app.core.vector import Vec2


def test_polygon_measurements():
    square = [Vec2(0, 0), Vec2(4, 0), Vec2(4, 3), Vec2(0, 3)]
    assert measurements.polygon_area(square) == pytest.approx(12)
    assert measurements.polygon_perimeter(square) == pytest.approx(14)
    assert measurements.polygon_centroid(square).is_close(Vec2(2, 1.5))


def test_circle_measurements():
    assert measurements.circle_area(2) == pytest.approx(4 * math.pi)
    assert measurements.circle_circumference(2) == pytest.approx(4 * math.pi)


def test_angles():
    assert measurements.angle_degrees(Vec2(1, 0), Vec2(0, 0), Vec2(0, 1)) == pytest.approx(90)
    assert measurements.angle_degrees(Vec2(1, 0), Vec2(0, 0), Vec2(1, 0)) == pytest.approx(0)
    assert measurements.directed_angle(Vec2(1, 0), Vec2(0, 0), Vec2(0, -1)) == pytest.approx(270)


def test_point_line_and_segment_distance():
    assert measurements.point_line_distance(Vec2(0, 3), Vec2(-1, 0), Vec2(1, 0)) == pytest.approx(3)
    assert measurements.point_segment_distance(Vec2(5, 0), Vec2(0, 0), Vec2(3, 0)) == pytest.approx(2)


def test_point_in_polygon_and_edges():
    square = [Vec2(0, 0), Vec2(4, 0), Vec2(4, 4), Vec2(0, 4)]
    assert measurements.point_in_polygon(Vec2(2, 2), square)
    assert measurements.point_in_polygon(Vec2(0, 2), square)
    assert not measurements.point_in_polygon(Vec2(5, 2), square)


def test_slope():
    assert measurements.slope(Vec2(0, 0), Vec2(2, 4)) == pytest.approx(2)
    assert measurements.slope(Vec2(1, 0), Vec2(1, 5)) is None
