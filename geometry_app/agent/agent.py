"""Deterministic, offline geometry command agent.

This is intentionally *not* an AI/LLM integration. It is a local command
interpreter with a documented grammar. All changes go through the same
Document/geometry engine as the mouse tools, and a failed multi-line command is
rolled back atomically.
"""

from __future__ import annotations

import re

from geometry_app.agent.parser import Command, ParseError, looks_like_coordinates, parse_command, parse_coordinates, parse_number
from geometry_app.agent.schema import AgentResponse
from geometry_app.core.document import Document, DocumentError
from geometry_app.core.intersections import intersect_objects
from geometry_app.core.measurements import angle_degrees, distance, polygon_area, polygon_perimeter
from geometry_app.core.shapes import CircleObject, LinearObject, PointObject, PolygonObject
from geometry_app.core.transforms import (
    reflect_objects,
    rotate_objects,
    scale_objects,
    translate_objects,
)
from geometry_app.core.vector import Vec2
from geometry_app.utils import format_number

HELP_TEXT = """LOCAL GEOMETRY AGENT
Offline rule engine. Type one command per line (or separate with ';').

Points and shapes
  point A 3 4
  point 3 4
  segment A B [as base]
  segment (0,0) (4,3)
  line A B [as axis]
  ray A B
  circle O 5 [as c1]
  circle O through B
  polygon A B C D [as quad]
  midpoint M A B
  intersection seg1 c1 [as X]

Measurements
  distance A B
  angle A B C
  area poly1
  area A B C

Transforms (about defaults to the origin)
  translate A 2 1
  rotate A 45
  rotate A 45 about B
  scale A 2 about O
  reflect A across O X

Document
  delete A
  list
  clear
  help

Coordinates can be written as (x,y) or x,y. Persian/Arabic digits are
accepted, and object names may use Persian letters."""


class AgentError(ValueError):
    pass


class Agent:
    def __init__(self, document: Document) -> None:
        self.document = document

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    @property
    def help_text(self) -> str:
        return HELP_TEXT

    def execute(self, text: str) -> AgentResponse:
        return self.execute_many(text)

    def execute_many(self, text: str) -> AgentResponse:
        text = (text or "").strip()
        if not text:
            return AgentResponse(False, "Type a command. Try 'help'.", changed=False)

        lines = [line.strip() for line in re.split(r"[\n;]+", text) if line.strip()]
        if not lines:
            return AgentResponse(False, "Type a command. Try 'help'.", changed=False)

        before = self.document.to_dict()
        messages: list[str] = []
        results: list[dict] = []
        current_line = ""
        try:
            for line in lines:
                current_line = line
                command = parse_command(line)
                message, data = self._run(command)
                messages.append(message)
                results.append({"command": line, "message": message, "data": data})
        except (AgentError, ParseError, DocumentError, ValueError, KeyError) as exc:
            self.document.restore(before)
            return AgentResponse(
                False,
                f"{current_line}\nCommand failed: {exc}\nNo changes were applied.",
                data={"error": str(exc)},
                changed=False,
            )

        after = self.document.to_dict()
        changed = after != before
        data: dict = {"results": results, "counts": self.document.counts()}
        if len(results) == 1 and isinstance(results[0].get("data"), dict):
            data.update(results[0]["data"])
        return AgentResponse(True, "\n".join(messages), data=data, changed=changed)

    # ------------------------------------------------------------------
    # Dispatch
    # ------------------------------------------------------------------
    def _run(self, command: Command) -> tuple[str, dict]:
        verb = command.verb
        if verb == "move":
            verb = "translate"
        if verb in ("?", "help"):
            self._expect(command.args, 0, "help")
            return HELP_TEXT, {"commands": sorted(["point", "segment", "line", "ray", "circle", "polygon", "midpoint", "intersection", "distance", "angle", "area", "translate", "rotate", "scale", "reflect", "delete", "list", "clear"])}

        handler = getattr(self, f"_cmd_{verb}", None)
        if handler is None:
            raise AgentError(f"Unknown command '{command.verb}'")
        return handler(command.args)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _expect(args: list[str], minimum: int, usage: str) -> None:
        if len(args) < minimum:
            raise AgentError(f"Usage: {usage}")

    @staticmethod
    def _split_as(args: list[str]) -> tuple[list[str], str | None]:
        lowered = [item.lower() for item in args]
        if "as" not in lowered:
            return args, None
        index = lowered.index("as")
        if index != len(args) - 2:
            raise AgentError("The optional name must be written as: ... as <name>")
        name = args[index + 1].strip()
        if not name:
            raise AgentError("The optional name cannot be empty")
        return args[:index], name

    def _object(self, token: str):
        try:
            return self.document.get(token)
        except DocumentError:
            raise AgentError(f"Unknown object '{token}'. Use 'list' to see names.")

    def _position(self, token: str) -> Vec2:
        if token in self.document:
            obj = self.document.get(token)
            if not isinstance(obj, PointObject):
                raise AgentError(f"'{token}' is not a point")
            return obj.pos
        coordinates = parse_coordinates(token)
        if coordinates is None:
            raise AgentError(
                f"Unknown point '{token}'. Use an existing point name or coordinates like (2,3)."
            )
        return Vec2(*coordinates)

    def _point_or_create(self, token: str) -> PointObject:
        if token in self.document:
            obj = self.document.get(token)
            if not isinstance(obj, PointObject):
                raise AgentError(f"'{token}' is not a point")
            return obj
        coordinates = parse_coordinates(token)
        if coordinates is None:
            raise AgentError(
                f"Unknown point '{token}'. Use an existing point name or coordinates like (2,3)."
            )
        return self.document.get_or_create_point(Vec2(*coordinates))

    # ------------------------------------------------------------------
    # Geometry construction
    # ------------------------------------------------------------------
    def _cmd_point(self, args: list[str]) -> tuple[str, dict]:
        main, name = self._split_as(args)
        if len(main) == 3:
            name = name or main[0]
            x = parse_number(main[1], "x")
            y = parse_number(main[2], "y")
        elif len(main) == 2:
            x = parse_number(main[0], "x")
            y = parse_number(main[1], "y")
        else:
            raise AgentError("Usage: point <name> <x> <y>  or  point <x> <y>")
        point = self.document.add_point(Vec2(x, y), name=name)
        message = f"Created point {point.name} at ({format_number(x)}, {format_number(y)})."
        return message, {"name": point.name, "x": x, "y": y}

    def _create_linear(self, verb: str, args: list[str]) -> tuple[str, dict]:
        main, name = self._split_as(args)
        self._expect(main, 2, f"{verb} <point-a> <point-b> [as <name>]")
        if len(main) != 2:
            raise AgentError(f"Usage: {verb} <point-a> <point-b> [as <name>]")
        a = self._point_or_create(main[0])
        b = self._point_or_create(main[1])
        if a.pos.is_close(b.pos):
            raise AgentError(f"A {verb} needs two distinct points")
        creator = {
            "segment": self.document.add_segment,
            "line": self.document.add_line,
            "ray": self.document.add_ray,
        }[verb]
        obj = creator(a, b, name=name)
        return f"Created {verb} {obj.name} through {a.name} and {b.name}.", {"name": obj.name}

    def _cmd_segment(self, args: list[str]) -> tuple[str, dict]:
        return self._create_linear("segment", args)

    def _cmd_line(self, args: list[str]) -> tuple[str, dict]:
        return self._create_linear("line", args)

    def _cmd_ray(self, args: list[str]) -> tuple[str, dict]:
        return self._create_linear("ray", args)

    def _cmd_circle(self, args: list[str]) -> tuple[str, dict]:
        main, name = self._split_as(args)
        self._expect(main, 2, "circle <center> <radius> [as <name>]  or  circle <center> through <point>")
        center = self._point_or_create(main[0])
        if main[1].lower() == "through":
            if len(main) != 3:
                raise AgentError("Usage: circle <center> through <point>")
            rim = self._point_or_create(main[2])
            radius = center.pos.distance_to(rim.pos)
        else:
            if len(main) != 2:
                raise AgentError("Usage: circle <center> <radius> [as <name>]")
            radius = parse_number(main[1], "radius")
        circle = self.document.add_circle(center, radius, name=name)
        return (
            f"Created circle {circle.name} centered at {center.name} with radius {format_number(radius)}.",
            {"name": circle.name, "radius": radius},
        )

    def _cmd_polygon(self, args: list[str]) -> tuple[str, dict]:
        main, name = self._split_as(args)
        self._expect(main, 3, "polygon <point-a> <point-b> <point-c> [...] [as <name>]")
        points = []
        for token in main:
            point = self._point_or_create(token)
            if not points or points[-1] is not point:
                points.append(point)
        if len(points) > 1 and points[0] is points[-1]:
            points.pop()
        polygon = self.document.add_polygon(points, name=name)
        return (
            f"Created polygon {polygon.name} with {len(polygon.vertices)} vertices.",
            {"name": polygon.name, "vertices": [p.name for p in polygon.vertices]},
        )

    def _cmd_midpoint(self, args: list[str]) -> tuple[str, dict]:
        main, explicit = self._split_as(args)
        if len(main) == 2:
            name = explicit
            first_token, second_token = main
        elif len(main) == 3:
            name = explicit or main[0]
            first_token, second_token = main[1], main[2]
        else:
            raise AgentError("Usage: midpoint <new> <a> <b>  or  midpoint <a> <b>")
        first = self._position(first_token)
        second = self._position(second_token)
        if first.is_close(second):
            raise AgentError("Midpoint needs two distinct points")
        point = self.document.add_point((first + second) / 2.0, name=name)
        return (
            f"Created midpoint {point.name} at ({format_number(point.pos.x)}, {format_number(point.pos.y)}).",
            {"name": point.name, "x": point.pos.x, "y": point.pos.y},
        )

    def _cmd_intersection(self, args: list[str]) -> tuple[str, dict]:
        main, name = self._split_as(args)
        self._expect(main, 2, "intersection <object-a> <object-b> [as <name>]")
        if len(main) != 2:
            raise AgentError("Usage: intersection <object-a> <object-b> [as <name>]")
        first = self._object(main[0])
        second = self._object(main[1])
        points = intersect_objects(first, second)
        if not points:
            raise AgentError(f"{first.name} and {second.name} do not intersect")
        if name and len(points) != 1:
            raise AgentError("Multiple intersections were found; omit 'as <name>'")
        created = []
        for position in points:
            if name:
                point = self.document.add_point(position, name=name)
            else:
                existing = self.document.point_near(position, 1e-7)
                point = existing or self.document.add_point(position)
            created.append(point)
        names = ", ".join(point.name for point in created)
        return (
            f"Created intersection point{'s' if len(created) > 1 else ''}: {names}.",
            {"points": [{"name": point.name, "x": point.pos.x, "y": point.pos.y} for point in created]},
        )

    # ------------------------------------------------------------------
    # Measurements
    # ------------------------------------------------------------------
    def _cmd_distance(self, args: list[str]) -> tuple[str, dict]:
        self._expect(args, 2, "distance <point-a> <point-b>")
        if len(args) != 2:
            raise AgentError("Usage: distance <point-a> <point-b>")
        first = self._position(args[0])
        second = self._position(args[1])
        value = distance(first, second)
        return f"Distance = {format_number(value, 6)}", {"distance": value}

    def _cmd_angle(self, args: list[str]) -> tuple[str, dict]:
        main, name = self._split_as(args)
        self._expect(main, 3, "angle <point-a> <vertex> <point-b> [as <name>]")
        if len(main) != 3:
            raise AgentError("Usage: angle <point-a> <vertex> <point-b> [as <name>]")
        if name:
            first = self._point_or_create(main[0])
            vertex = self._point_or_create(main[1])
            second = self._point_or_create(main[2])
            angle = self.document.add_angle(first, vertex, second, name=name)
            value = angle.degrees
            return (
                f"Created angle {angle.name} = {format_number(value)} deg.",
                {"name": angle.name, "degrees": value},
            )
        first = self._position(main[0])
        vertex = self._position(main[1])
        second = self._position(main[2])
        value = angle_degrees(first, vertex, second)
        return f"Angle = {format_number(value)} deg", {"degrees": value}

    def _cmd_area(self, args: list[str]) -> tuple[str, dict]:
        self._expect(args, 1, "area <polygon-or-circle>  or  area <a> <b> <c> [...]")
        if len(args) == 1:
            obj = self._object(args[0])
            if isinstance(obj, PolygonObject):
                value = obj.area
                return (
                    f"Area of {obj.name} = {format_number(value, 6)}; perimeter = {format_number(obj.perimeter, 6)}.",
                    {"area": value, "perimeter": obj.perimeter},
                )
            if isinstance(obj, CircleObject):
                value = obj.area
                return (
                    f"Area of {obj.name} = {format_number(value, 6)}; circumference = {format_number(obj.circumference, 6)}.",
                    {"area": value, "circumference": obj.circumference},
                )
            raise AgentError(f"Area is not defined for {obj.name} ({obj.kind})")
        if len(args) < 3:
            raise AgentError("Area needs a polygon object or at least three points")
        positions = [self._position(token) for token in args]
        value = polygon_area(positions)
        perimeter = polygon_perimeter(positions)
        return (
            f"Area = {format_number(value, 6)}; perimeter = {format_number(perimeter, 6)}.",
            {"area": value, "perimeter": perimeter},
        )

    # ------------------------------------------------------------------
    # Transforms
    # ------------------------------------------------------------------
    def _cmd_translate(self, args: list[str]) -> tuple[str, dict]:
        self._expect(args, 3, "translate <object> <dx> <dy>")
        if len(args) != 3:
            raise AgentError("Usage: translate <object> <dx> <dy>")
        obj = self._object(args[0])
        dx = parse_number(args[1], "dx")
        dy = parse_number(args[2], "dy")
        translate_objects([obj], dx, dy)
        return f"Moved {obj.name} by ({format_number(dx)}, {format_number(dy)}).", {"name": obj.name}

    def _cmd_rotate(self, args: list[str]) -> tuple[str, dict]:
        self._expect(args, 2, "rotate <object> <degrees> [about <point>]")
        obj = self._object(args[0])
        degrees = parse_number(args[1], "degrees")
        center = Vec2()
        if len(args) > 2:
            if len(args) != 4 or args[2].lower() != "about":
                raise AgentError("Usage: rotate <object> <degrees> [about <point>]")
            center = self._position(args[3])
        rotate_objects([obj], degrees, center)
        return f"Rotated {obj.name} by {format_number(degrees)} deg about ({format_number(center.x)}, {format_number(center.y)}).", {"name": obj.name}

    def _cmd_scale(self, args: list[str]) -> tuple[str, dict]:
        self._expect(args, 2, "scale <object> <factor> [about <point>]")
        obj = self._object(args[0])
        factor = parse_number(args[1], "factor")
        if abs(factor) < 1e-12:
            raise AgentError("Scale factor must be non-zero")
        center = Vec2()
        if len(args) > 2:
            if len(args) != 4 or args[2].lower() != "about":
                raise AgentError("Usage: scale <object> <factor> [about <point>]")
            center = self._position(args[3])
        scale_objects([obj], factor, center)
        return f"Scaled {obj.name} by {format_number(factor)} about ({format_number(center.x)}, {format_number(center.y)}).", {"name": obj.name}

    def _cmd_reflect(self, args: list[str]) -> tuple[str, dict]:
        self._expect(args, 4, "reflect <object> across <point-a> <point-b>")
        if len(args) != 4 or args[1].lower() != "across":
            raise AgentError("Usage: reflect <object> across <point-a> <point-b>")
        obj = self._object(args[0])
        axis_start = self._position(args[2])
        axis_end = self._position(args[3])
        if axis_start.is_close(axis_end):
            raise AgentError("Reflection axis needs two distinct points")
        reflect_objects([obj], axis_start, axis_end)
        return f"Reflected {obj.name} across the line through the axis points.", {"name": obj.name}

    # ------------------------------------------------------------------
    # Document commands
    # ------------------------------------------------------------------
    def _cmd_delete(self, args: list[str]) -> tuple[str, dict]:
        self._expect(args, 1, "delete <object> [<object> ...]")
        removed = self.document.remove_many(list(args))
        return f"Removed {len(removed)} object(s): {', '.join(removed)}.", {"removed": removed}

    def _cmd_list(self, args: list[str]) -> tuple[str, dict]:
        self._expect(args, 0, "list")
        return "\n".join(self.document.summary_lines()), {"counts": self.document.counts()}

    def _cmd_clear(self, args: list[str]) -> tuple[str, dict]:
        self._expect(args, 0, "clear")
        count = len(self.document)
        self.document.clear()
        return f"Cleared the scene ({count} object(s) removed).", {"removed": count}
