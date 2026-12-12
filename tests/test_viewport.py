import math

import pytest

from geometry_app.core.vector import Vec2
from geometry_app.core.viewport import Viewport, format_tick, grid_steps, nice_step


def test_world_screen_inverse():
    viewport = Viewport(scale=40, center=Vec2(2, -1))
    size = (800, 600)
    world = Vec2(5.5, 3.25)
    screen = viewport.world_to_screen(world, size)
    restored = viewport.screen_to_world(*screen, size)
    assert restored.is_close(world, 1e-9)
    assert screen[0] > 0 and screen[1] > 0


def test_zoom_keeps_anchor_fixed():
    viewport = Viewport(scale=40, center=Vec2())
    size = (800, 600)
    anchor_screen = (120, 420)
    world_before = viewport.screen_to_world(*anchor_screen, size)
    viewport.zoom_at(2.0, anchor_screen, size)
    world_after = viewport.screen_to_world(*anchor_screen, size)
    assert world_after.is_close(world_before, 1e-9)
    assert viewport.scale == pytest.approx(80)


def test_zoom_limits():
    viewport = Viewport(scale=40)
    size = (100, 100)
    for _ in range(100):
        viewport.zoom_at(2, (50, 50), size)
    assert viewport.scale <= viewport.max_scale
    for _ in range(200):
        viewport.zoom_at(0.5, (50, 50), size)
    assert viewport.scale >= viewport.min_scale


def test_pan_pixels_and_fit():
    viewport = Viewport(scale=10, center=Vec2())
    viewport.pan_pixels(20, 10)
    assert viewport.center.is_close(Vec2(-2, -1))
    viewport.fit((0, 0, 10, 5), (800, 600), padding=50)
    assert viewport.center.is_close(Vec2(5, 2.5))
    assert viewport.scale > 10


def test_grid_steps_and_formatting():
    minor, major = grid_steps(48)
    assert minor > 0
    assert major > minor
    assert minor * 48 >= 60
    assert nice_step(0.03) == 0.05
    assert nice_step(3) == 5
    assert format_tick(2.0, 1) == "2"
    assert format_tick(0.5, 0.2) == "0.5"
    assert format_tick(0, 1) == "0"


def test_viewport_snapshot_restore():
    viewport = Viewport(scale=32, center=Vec2(3, 4))
    data = viewport.snapshot()
    viewport.reset()
    viewport.restore(data)
    assert viewport.scale == pytest.approx(32)
    assert viewport.center.is_close(Vec2(3, 4))
