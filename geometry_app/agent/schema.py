"""Structured request / response types for the local geometry agent."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AgentResponse:
    ok: bool
    message: str
    data: dict = field(default_factory=dict)
    changed: bool = False
