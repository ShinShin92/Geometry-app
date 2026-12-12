"""Scene serialization keeps Persian names and UTF-8 content intact."""

from __future__ import annotations

import json

from geometry_app.core.document import Document
from geometry_app.core.vector import Vec2


def build_scene() -> Document:
    document = Document()
    first = document.add_point(Vec2(0.0, 0.0), name="نقطه آ")
    second = document.add_point(Vec2(4.0, 3.0), name="نقطه ب")
    document.add_segment(first, second, name="پاره خط")
    document.add_circle(first, 2.5, name="دایره")
    document.add_polygon([first, second, document.add_point(Vec2(0.0, 3.0), name="گوشه")], name="مثلث")
    return document


def test_json_round_trip_preserves_persian_names():
    document = build_scene()
    payload = json.dumps(document.to_dict(), ensure_ascii=False)
    assert "نقطه آ" in payload
    assert "\\u" not in payload

    restored = Document.from_dict(json.loads(payload))
    assert set(restored.objects) == set(document.objects)
    assert restored.get_point("نقطه آ").pos == Vec2(0.0, 0.0)
    assert restored.get_point("نقطه ب").pos == Vec2(4.0, 3.0)
    assert restored.get("پاره خط").length == 5.0


def test_json_round_trip_with_escaped_unicode_also_works():
    document = build_scene()
    payload = json.dumps(document.to_dict(), ensure_ascii=True)
    restored = Document.from_dict(json.loads(payload))
    assert "دایره" in restored.objects
    assert restored.get("مثلث").kind == "polygon"


def test_utf8_file_round_trip(tmp_path):
    document = build_scene()
    path = tmp_path / "scene.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(document.to_dict(), handle, ensure_ascii=False, indent=2)

    with open(path, "r", encoding="utf-8-sig") as handle:
        restored = Document.from_dict(json.load(handle))
    assert restored.get_point("گوشه").pos == Vec2(0.0, 3.0)
    assert restored.get("پاره خط").a.name == "نقطه آ"
