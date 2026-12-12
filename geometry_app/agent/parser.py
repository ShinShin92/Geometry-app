"""Tokenizer for the local, rule-based geometry agent."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

VERBS = {
    "point",
    "segment",
    "line",
    "ray",
    "circle",
    "polygon",
    "midpoint",
    "intersection",
    "distance",
    "angle",
    "area",
    "translate",
    "move",
    "rotate",
    "scale",
    "reflect",
    "delete",
    "list",
    "clear",
    "help",
    "?",
}


class ParseError(ValueError):
    pass


@dataclass
class Command:
    verb: str
    args: list[str] = field(default_factory=list)
    raw: str = ""


def normalize_digits(text: str) -> str:
    return text.translate(PERSIAN_DIGITS)


def normalize_text(text: str) -> str:
    text = normalize_digits(text).strip()
    text = re.sub(r"\(\s*([^()]*?)\s*\)", lambda match: "(" + re.sub(r"\s+", "", match.group(1)) + ")", text)
    return text


def parse_command(line: str) -> Command:
    raw = line.strip()
    normalized = normalize_text(raw)
    if not normalized:
        raise ParseError("Empty command")
    parts = normalized.split()
    verb = parts[0].lower()
    if verb not in VERBS:
        raise ParseError(f"Unknown command '{parts[0]}'. Type 'help' for the command list.")
    return Command(verb=verb, args=parts[1:], raw=raw)


def parse_number(token: str, label: str = "number") -> float:
    try:
        return float(normalize_digits(token).strip())
    except (TypeError, ValueError) as exc:
        raise ParseError(f"Expected {label}, got '{token}'") from exc


def parse_coordinates(token: str) -> tuple[float, float] | None:
    value = normalize_digits(token).strip()
    if value.startswith("(") and value.endswith(")"):
        value = value[1:-1]
    if "," not in value:
        return None
    pieces = value.split(",")
    if len(pieces) != 2:
        return None
    try:
        return (float(pieces[0]), float(pieces[1]))
    except ValueError:
        return None


def looks_like_coordinates(token: str) -> bool:
    return parse_coordinates(token) is not None
