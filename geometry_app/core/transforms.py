"""Affine transforms for geometry objects and point collections."""

from __future__ import annotations

from typing import Iterable

from geometry_app.core.shapes import CircleObject, GeometryObject, PointObject
from geometry_app.core.vector import Vec2
from geometry_app.utils import EPSILON


def unique_points(objects: Iterable[GeometryObject]) -> list[PointObject]:
    points: list[PointObject] = []
    for obj in objects:
        for point in obj.point_objects():
            if all(point is not existing for existing in points):
                points.append(point)
    return points


def translate_object(obj: GeometryObject, dx: float, dy: float) -> GeometryObject:
    return translate_objects([obj], dx, dy)[0]


def translate_objects(objects: list[GeometryObject], dx: float, dy: float) -> list[GeometryObject]:
    offset = Vec2(dx, dy)
    for point in unique_points(objects):
        point.pos = point.pos + offset
    return objects


def rotate_object(obj: GeometryObject, degrees: float, center: Vec2 | None = None) -> GeometryObject:
    return rotate_objects([obj], degrees, center)[0]


def rotate_objects(objects: list[GeometryObject], degrees: float, center: Vec2 | None = None) -> list[GeometryObject]:
    pivot = center or Vec2()
    for point in unique_points(objects):
        point.pos = point.pos.rotated(degrees, pivot)
    return objects


def scale_object(obj: GeometryObject, factor: float, center: Vec2 | None = None) -> GeometryObject:
    return scale_objects([obj], factor, center)[0]


def scale_objects(objects: list[GeometryObject], factor: float, center: Vec2 | None = None) -> list[GeometryObject]:
    if abs(factor) < EPSILON:
        raise ValueError("Scale factor must be non-zero")
    pivot = center or Vec2()
    for point in unique_points(objects):
        point.pos = point.pos.scaled(factor, pivot)
    for obj in objects:
        if isinstance(obj, CircleObject):
            obj.radius *= abs(factor)
    return objects


def reflect_object(obj: GeometryObject, axis_start: Vec2, axis_end: Vec2) -> GeometryObject:
    return reflect_objects([obj], axis_start, axis_end)[0]


def reflect_objects(objects: list[GeometryObject], axis_start: Vec2, axis_end: Vec2) -> list[GeometryObject]:
    if axis_start.is_close(axis_end):
        raise ValueError("Reflection axis needs two distinct points")
    for point in unique_points(objects):
        point.pos = point.pos.reflected(axis_start, axis_end)
    return objects


def translate_point(point: Vec2, dx: float, dy: float) -> Vec2:
    return point + Vec2(dx, dy)


def rotate_point(point: Vec2, degrees: float, center: Vec2 | None = None) -> Vec2:
    return point.rotated(degrees, center or Vec2())


def scale_point(point: Vec2, factor: float, center: Vec2 | None = None) -> Vec2:
    return point.scaled(factor, center or Vec2())


def reflect_point(point: Vec2, axis_start: Vec2, axis_end: Vec2) -> Vec2:
    return point.reflected(axis_start, axis_end)
