import math

import pytest

from geometry_app.core.vector import (
    Vec2,
    angle_at_points,
    directed_angle_degrees,
    distance,
    midpoint,
    smallest_angle_degrees,
)


def test_vector_arithmetic_and_products():
    a = Vec2(3, 4)
    b = Vec2(-1, 2)
    assert a + b == Vec2(2, 6)
    assert a - b == Vec2(4, 2)
    assert a * 2 == Vec2(6, 8)
    assert 2 * a == Vec2(6, 8)
    assert a / 2 == Vec2(1.5, 2)
    assert a.dot(b) == 5
    assert a.cross(b) == 10
    assert a.length == pytest.approx(5)
    assert a.normalized().length == pytest.approx(1)


def test_vector_angles():
    assert smallest_angle_degrees(Vec2(1, 0), Vec2(0, 1)) == pytest.approx(90)
    assert directed_angle_degrees(Vec2(1, 0), Vec2(0, 1)) == pytest.approx(90)
    assert directed_angle_degrees(Vec2(1, 0), Vec2(0, -1)) == pytest.approx(270)
    assert angle_at_points(Vec2(1, 0), Vec2(0, 0), Vec2(0, 1)) == pytest.approx(90)


def test_midpoint_and_distance():
    assert midpoint(Vec2(-2, 2), Vec2(4, 6)) == Vec2(1, 4)
    assert distance(Vec2(1, 1), Vec2(4, 5)) == pytest.approx(5)


def test_rotation_and_reflection():
    rotated = Vec2(1, 0).rotated(90)
    assert rotated.x == pytest.approx(0, abs=1e-12)
    assert rotated.y == pytest.approx(1)
    reflected = Vec2(2, 3).reflected(Vec2(0, 0), Vec2(1, 0))
    assert reflected.x == pytest.approx(2)
    assert reflected.y == pytest.approx(-3)


def test_scaling_about_center():
    scaled = Vec2(4, 2).scaled(2, Vec2(1, 1))
    assert scaled == Vec2(7, 3)


def test_zero_vector_operations_are_safe():
    assert Vec2(0, 0).normalized() == Vec2(0, 0)
    assert smallest_angle_degrees(Vec2(0, 0), Vec2(1, 0)) == 0.0
    assert Vec2(1, 0).is_close(Vec2(1, 1e-10))
