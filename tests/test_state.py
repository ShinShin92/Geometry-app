from geometry_app.core.document import Document
from geometry_app.core.vector import Vec2
from geometry_app.state import AppState
from geometry_app.state.history import History


def test_history_undo_redo_cycle():
    history = History()
    history.record({"a": 1})
    history.record({"a": 2})
    assert history.can_undo
    previous = history.undo({"a": 3})
    assert previous == {"a": 2}
    assert history.can_redo
    assert history.redo({"a": 2}) == {"a": 3}
    assert history.undo({"a": 3}) == {"a": 2}
    assert history.undo({"a": 2}) == {"a": 1}
    assert not history.can_undo


def test_history_limit():
    history = History(limit=2)
    for index in range(5):
        history.record({"index": index})
    assert history.undo_depth == 2


def test_state_undo_redo_document():
    state = AppState()
    point = state.document.add_point(Vec2(1, 2))
    state.push_undo()
    state.document.add_point(Vec2(3, 4))
    assert state.document.counts()["points"] == 2
    assert state.undo()
    assert state.document.counts()["points"] == 1
    assert "A" in state.document
    assert state.redo()
    assert state.document.counts()["points"] == 2


def test_state_selection_pruned_after_undo():
    state = AppState()
    state.document.add_point(Vec2(1, 2), name="A")
    state.push_undo()
    state.document.add_point(Vec2(3, 4), name="B")
    state.select(["A", "B"])
    assert state.undo()
    assert state.selection == ["A"]
    assert "B" not in state.document


def test_measurements():
    state = AppState()
    state.add_measurement("distance", "5 units", Vec2(1, 1))
    assert len(state.measurements) == 1
    state.clear_measurements()
    assert state.measurements == []
