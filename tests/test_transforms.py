import pytest

from geometry_app.core.document import Document
from geometry_app.core.transforms import (
    reflect_objects,
    rotate_objects,
    scale_objects,
    translate_objects,
    unique_points,
)
from geometry_app.core.vector import Vec2


def test_translate_shared_points_once():
    doc = Document()
    a = doc.add_point(Vec2(0, 0))
    b = doc.add_point(Vec2(1, 0))
    first = doc.add_segment(a, b)
    second = doc.add_segment(a, b)
    translate_objects([first, second], 2, 3)
    assert a.pos == Vec2(2, 3)
    assert b.pos == Vec2(3, 3)
    assert len(unique_points([first, second])) == 2


def test_rotate_and_scale_circle_radius():
    doc = Document()
    center = doc.add_point(Vec2(1, 1))
    circle = doc.add_circle(center, 2)
    rotate_objects([circle], 90, Vec2(0, 0))
    assert center.pos.is_close(Vec2(-1, 1))
    assert circle.radius == pytest.approx(2)
    scale_objects([circle], 2, Vec2(0, 0))
    assert circle.radius == pytest.approx(4)
    assert center.pos.is_close(Vec2(-2, 2))


def test_reflection_across_line():
    doc = Document()
    a = doc.add_point(Vec2(1, 3))
    b = doc.add_point(Vec2(2, 5))
    segment = doc.add_segment(a, b)
    reflect_objects([segment], Vec2(0, 0), Vec2(1, 0))
    assert a.pos == Vec2(1, -3)
    assert b.pos == Vec2(2, -5)


def test_scale_rejects_zero():
    doc = Document()
    point = doc.add_point(Vec2(1, 1))
    with pytest.raises(ValueError):
        scale_objects([point], 0)


def test_reflect_rejects_degenerate_axis():
    doc = Document()
    point = doc.add_point(Vec2(1, 1))
    with pytest.raises(ValueError):
        reflect_objects([point], Vec2(0, 0), Vec2(0, 0))
