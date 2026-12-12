import pytest

from geometry_app.core.document import Document
from geometry_app.core.intersections import intersect_circles, intersect_objects
from geometry_app.core.vector import Vec2


def test_segment_intersection():
    doc = Document()
    a = doc.add_point(Vec2(0, 0))
    b = doc.add_point(Vec2(4, 4))
    c = doc.add_point(Vec2(0, 4))
    d = doc.add_point(Vec2(4, 0))
    first = doc.add_segment(a, b)
    second = doc.add_segment(c, d)
    points = intersect_objects(first, second)
    assert len(points) == 1
    assert points[0].is_close(Vec2(2, 2))


def test_segment_intersection_outside_ranges():
    doc = Document()
    a = doc.add_point(Vec2(0, 0))
    b = doc.add_point(Vec2(1, 1))
    c = doc.add_point(Vec2(3, 0))
    d = doc.add_point(Vec2(4, 1))
    first = doc.add_segment(a, b)
    second = doc.add_segment(c, d)
    assert intersect_objects(first, second) == []


def test_line_ray_relationships():
    doc = Document()
    a = doc.add_point(Vec2(0, 0))
    b = doc.add_point(Vec2(4, 0))
    c = doc.add_point(Vec2(2, -3))
    d = doc.add_point(Vec2(2, 3))
    line = doc.add_line(a, b)
    ray = doc.add_ray(c, d)
    points = intersect_objects(line, ray)
    assert len(points) == 1
    assert points[0].is_close(Vec2(2, 0))

    e = doc.add_point(Vec2(2, 5))
    ray_away = doc.add_ray(d, e)  # points upward, away from y=0
    assert intersect_objects(line, ray_away) == []


def test_line_circle_intersection():
    doc = Document()
    a = doc.add_point(Vec2(-5, 0))
    b = doc.add_point(Vec2(5, 0))
    center = doc.add_point(Vec2(0, 0))
    line = doc.add_line(a, b)
    circle = doc.add_circle(center, 3)
    points = intersect_objects(line, circle)
    assert len(points) == 2
    assert any(p.is_close(Vec2(-3, 0)) for p in points)
    assert any(p.is_close(Vec2(3, 0)) for p in points)


def test_circle_circle_intersection():
    points = intersect_circles(Vec2(0, 0), 2, Vec2(3, 0), 2)
    assert len(points) == 2
    assert all(p.x == pytest.approx(1.5) for p in points)
    assert all(abs(p.y) == pytest.approx(1.3228756555) for p in points)


def test_circle_circle_tangent_and_separate():
    assert len(intersect_circles(Vec2(0, 0), 1, Vec2(2, 0), 1)) == 1
    assert intersect_circles(Vec2(0, 0), 1, Vec2(5, 0), 1) == []
    assert intersect_circles(Vec2(0, 0), 5, Vec2(1, 0), 1) == []


def test_polygon_intersections_and_dedupe():
    doc = Document()
    a = doc.add_point(Vec2(0, 0))
    b = doc.add_point(Vec2(4, 0))
    c = doc.add_point(Vec2(4, 4))
    d = doc.add_point(Vec2(0, 4))
    polygon = doc.add_polygon([a, b, c, d])
    p1 = doc.add_point(Vec2(-1, 2))
    p2 = doc.add_point(Vec2(5, 2))
    line = doc.add_line(p1, p2)
    points = intersect_objects(polygon, line)
    assert len(points) == 2
    assert {tuple(round(v, 6) for v in p) for p in points} == {(0.0, 2.0), (4.0, 2.0)}
