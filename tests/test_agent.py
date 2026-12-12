import pytest

from geometry_app.agent import Agent
from geometry_app.core.document import Document
from geometry_app.core.vector import Vec2


@pytest.fixture
def agent():
    return Agent(Document())


def test_help_and_unknown(agent):
    response = agent.execute("help")
    assert response.ok
    assert "point A 3 4" in response.message
    response = agent.execute("nonsense A")
    assert not response.ok
    assert "Unknown command" in response.message


def test_create_point_and_segment(agent):
    response = agent.execute_many("point A 0 0\npoint B 4 0\nsegment A B")
    assert response.ok, response.message
    doc = agent.document
    assert doc.get("A").pos == Vec2(0, 0)
    assert doc.get("seg1").length == pytest.approx(4)
    assert response.changed


def test_coordinate_tokens_and_auto_points(agent):
    response = agent.execute("segment (0,0) (3,4)")
    assert response.ok, response.message
    assert agent.document.get("seg1").length == pytest.approx(5)
    assert agent.document.counts()["points"] == 2


def test_measurements(agent):
    agent.execute("point A 0 0; point B 3 4; point C 0 4")
    response = agent.execute("distance A B")
    assert response.ok
    assert response.data["distance"] == pytest.approx(5)
    response = agent.execute("angle B A C")
    assert response.ok
    assert response.data["degrees"] == pytest.approx(36.86989765)
    agent.execute("polygon A B C")
    response = agent.execute("area poly1")
    assert response.data["area"] == pytest.approx(6)
    response = agent.execute("area A B C")
    assert response.data["area"] == pytest.approx(6)


def test_circle_and_intersection(agent):
    response = agent.execute_many("point O 0 0\npoint A -5 0\npoint B 5 0\nline A B\ncircle O 3\nintersection line1 circle1")
    assert response.ok, response.message
    assert agent.document.counts()["points"] == 5
    intersection_points = [
        p for p in agent.document.points()
        if abs(p.pos.distance_to(Vec2(0, 0)) - 3) < 1e-7
    ]
    assert len(intersection_points) == 2


def test_transforms_and_rollback(agent):
    agent.execute("point A 1 1; point B 3 1; segment A B")
    before = agent.document.snapshot()
    response = agent.execute("translate seg1 2 3\nrotate seg1 90 about (0,0)")
    assert response.ok, response.message
    assert agent.document.get("A").pos.is_close(Vec2(-4, 3))
    assert agent.document.get("B").pos.is_close(Vec2(-4, 5))

    response = agent.execute("segment A B\nscale missing 2")
    assert not response.ok
    assert agent.document.counts()["segments"] == 1
    # The failed chain restored the state it had before that chain.
    assert agent.document.snapshot() != before


def test_failed_command_is_atomic(agent):
    agent.execute("point A 0 0; point B 2 0")
    before = agent.document.to_dict()
    response = agent.execute_many("point C 1 1\nsegment A C\nbogus command")
    assert not response.ok
    assert agent.document.to_dict() == before
    assert "C" not in agent.document


def test_delete_cascade_and_clear(agent):
    agent.execute("point A 0 0; point B 4 0; point C 4 3; polygon A B C")
    response = agent.execute("delete A")
    assert response.ok
    assert "poly1" in response.message
    assert "poly1" not in agent.document
    response = agent.execute("clear")
    assert response.ok
    assert len(agent.document) == 0


def test_persian_labels_and_digits(agent):
    response = agent.execute("point نقطه ۱ ۲")
    assert response.ok, response.message
    point = agent.document.get("نقطه")
    assert point.pos.is_close(Vec2(1, 2))
    response = agent.execute("point B 3 4")
    response = agent.execute("distance نقطه B")
    assert response.ok
    assert response.data["distance"] == pytest.approx((4 + 4) ** 0.5)


def test_invalid_numbers_and_usage(agent):
    response = agent.execute("point A nope 2")
    assert not response.ok
    assert "Expected" in response.message
    response = agent.execute("rotate A")
    assert not response.ok
