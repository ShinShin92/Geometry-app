"""Tests for the Liang-Barsky style line clipping used by the canvas."""

from __future__ import annotations

import pytest

from geometry_app.render.clip import clip_parametric


def test_horizontal_segment_crosses_rectangle():
    result = clip_parametric((-10.0, 50.0), (1.0, 0.0), 0.0, 120.0, 100.0, 100.0)
    assert result == ((0.0, 50.0), (100.0, 50.0))


def test_segment_fully_inside_is_unchanged():
    result = clip_parametric((20.0, 20.0), (1.0, 1.0), 0.0, 10.0, 100.0, 100.0)
    assert result is not None
    assert result[0] == pytest.approx((20.0, 20.0))
    assert result[1] == pytest.approx((30.0, 30.0))


def test_segment_outside_returns_none():
    assert clip_parametric((-10.0, 50.0), (1.0, 0.0), 0.0, 5.0, 100.0, 100.0) is None
    assert clip_parametric((150.0, 50.0), (-1.0, 0.0), 0.0, 10.0, 100.0, 100.0) is None


def test_vertical_line_is_clipped():
    result = clip_parametric((50.0, -10.0), (0.0, 1.0), 0.0, 200.0, 100.0, 100.0)
    assert result == ((50.0, 0.0), (50.0, 100.0))


def test_infinite_line_parameters_are_supported():
    result = clip_parametric((-10.0, 50.0), (1.0, 0.0), float("-inf"), float("inf"), 100.0, 100.0)
    assert result == ((0.0, 50.0), (100.0, 50.0))


def test_ray_origin_outside_is_clipped_to_rectangle():
    result = clip_parametric((-25.0, 50.0), (1.0, 0.0), 0.0, float("inf"), 100.0, 100.0)
    assert result == ((0.0, 50.0), (100.0, 50.0))


def test_degenerate_direction_inside_and_outside():
    # zero-length direction inside the rectangle: not drawable
    assert clip_parametric((50.0, 50.0), (0.0, 0.0), 0.0, 1.0, 100.0, 100.0) is None
    # zero-length direction outside the rectangle
    assert clip_parametric((-5.0, 50.0), (0.0, 0.0), 0.0, 1.0, 100.0, 100.0) is None


def test_tangent_corner_touch_is_kept():
    result = clip_parametric((-5.0, -5.0), (1.0, 1.0), 0.0, 10.0, 100.0, 100.0)
    assert result == ((0.0, 0.0), (5.0, 5.0))


def test_diagonal_crosses_two_edges():
    result = clip_parametric((-10.0, 50.0), (1.0, -1.0), 0.0, 200.0, 100.0, 100.0)
    assert result is not None
    start, end = result
    assert start == pytest.approx((0.0, 40.0))
    assert end == pytest.approx((40.0, 0.0))
