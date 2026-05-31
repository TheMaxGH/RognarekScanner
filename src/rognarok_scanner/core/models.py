"""Typed result models for ping and traceroute operations."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class PingResult:
    """Результат проверки доступности одного узла."""

    host: str
    ip: str | None
    rtt_ms: float | None
    jitter_ms: float | None
    status: str
    error: str | None = None


@dataclass(slots=True)
class TraceHop:
    """Один переход маршрута до целевого узла."""

    hop: int
    ip: str | None
    rtt_ms: float | None
    status: str


@dataclass(slots=True)
class TraceRouteResult:
    """Результат трассировки маршрута."""

    host: str
    hops: list[TraceHop] = field(default_factory=list)
    status: str = "unknown"
    error: str | None = None

