import pytest

from geometry_app.core.document import Document, DocumentError
from geometry_app.core.shapes import AngleObject, CircleObject, PointObject, PolygonObject, SegmentObject
from geometry_app.core.vector import Vec2


def build_point_line():
    doc = Document()
    a = doc.add_point(Vec2(0, 0))
    b = doc.add_point(Vec2(4, 0))
    segment = doc.add_segment(a, b)
    return doc, a, b, segment


def test_auto_names_and_creation():
    doc, a, b, segment = build_point_line()
    assert a.name == "A"
    assert b.name == "B"
    assert segment.name == "seg1"
    assert doc.counts()["points"] == 2
    assert doc.counts()["segments"] == 1


def test_duplicate_names_rejected():
    doc = Document()
    doc.add_point(Vec2(0, 0), name="A")
    with pytest.raises(DocumentError):
        doc.add_point(Vec2(1, 1), name="A")


def test_degenerate_shapes_rejected():
    doc = Document()
    a = doc.add_point(Vec2(0, 0))
    with pytest.raises(DocumentError):
        doc.add_segment(a, a)
    with pytest.raises(DocumentError):
        doc.add_circle(a, 0)
    with pytest.raises(DocumentError):
        doc.add_polygon([a, a, a])


def test_moving_shared_point_moves_segment():
    doc, a, b, segment = build_point_line()
    a.pos = Vec2(0, 3)
    assert segment.positions() == [Vec2(0, 3), Vec2(4, 0)]


def test_pick_prefers_points():
    doc, a, b, segment = build_point_line()
    hit = doc.pick(Vec2(2, 0), 0.1)
    assert hit is segment
    hit_point = doc.pick(Vec2(0.01, 0.01), 0.1)
    assert hit_point is a


def test_hit_test_circle_and_polygon():
    doc = Document()
    center = doc.add_point(Vec2(0, 0))
    circle = doc.add_circle(center, 2)
    assert circle.hit_test(Vec2(2, 0), 0.01)
    assert not circle.hit_test(Vec2(0, 0), 0.01)

    a = doc.add_point(Vec2(0, 0))
    b = doc.add_point(Vec2(4, 0))
    c = doc.add_point(Vec2(4, 3))
    polygon = doc.add_polygon([a, b, c])
    assert polygon.hit_test(Vec2(2, 1), 0.01)
    assert not polygon.hit_test(Vec2(1, 2), 0.01)
    assert polygon.area == pytest.approx(6)


def test_cascade_delete():
    doc, a, b, segment = build_point_line()
    removed = doc.remove("A")
    assert set(removed) == {"A", "seg1"}
    assert "A" not in doc
    assert "seg1" not in doc
    assert "B" in doc


def test_serialization_roundtrip():
    doc = Document()
    a = doc.add_point(Vec2(0, 0), name="A")
    b = doc.add_point(Vec2(4, 0), name="B")
    c = doc.add_point(Vec2(0, 3), name="C")
    doc.add_segment(a, b)
    doc.add_circle(a, 2)
    doc.add_polygon([a, b, c])
    doc.add_angle(b, a, c)
    data = doc.to_dict()
    loaded = Document.from_dict(data)
    assert loaded.counts() == doc.counts()
    assert loaded.get("seg1").b.name == "B"
    assert isinstance(loaded.get("circle1"), CircleObject)
    assert isinstance(loaded.get("poly1"), PolygonObject)
    assert isinstance(loaded.get("angle1"), AngleObject)


def test_restore_rebuilds_document():
    doc, a, b, segment = build_point_line()
    snapshot = doc.snapshot()
    a.pos = Vec2(10, 10)
    segment.b.pos = Vec2(12, 12)
    doc.restore(snapshot)
    assert doc.get("A").pos == Vec2(0, 0)
    assert doc.get("B").pos == Vec2(4, 0)


def test_invalid_scene_rejected():
    with pytest.raises(DocumentError):
        Document.from_dict({"format": "wrong"})
    with pytest.raises(DocumentError):
        Document.from_dict({"objects": [{"kind": "segment", "a": "A", "b": "B"}]})


def test_point_near_ignores_auxiliary():
    doc = Document()
    doc.add_point(Vec2(1, 1), name="A")
    doc.add_point(Vec2(2, 2), name="H", auxiliary=True)
    assert doc.point_near(Vec2(1.01, 1), 0.1).name == "A"
    assert doc.point_near(Vec2(2.01, 2), 0.1) is None
    assert doc.point_near(Vec2(2.01, 2), 0.1, include_auxiliary=True).name == "H"
