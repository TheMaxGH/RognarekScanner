from __future__ import annotations

import asyncio
from dataclasses import dataclass

import pytest

from rognarok_scanner.core import scanner as scanner_module
from rognarok_scanner.core.scanner import NetworkScanner


@dataclass
class FakePacket:
    time: float


@dataclass
class FakePingResponse:
    address: str
    is_alive: bool
    avg_rtt: float
    packets: list[FakePacket]


@pytest.mark.asyncio
async def test_ping_hosts_returns_localized_results(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_async_ping(host: str, **_: object) -> FakePingResponse:
        return FakePingResponse(
            address="127.0.0.1",
            is_alive=True,
            avg_rtt=1.25,
            packets=[FakePacket(1.0), FakePacket(1.5)],
        )

    monkeypatch.setattr(scanner_module, "async_ping", fake_async_ping)
    result = await NetworkScanner(lang="en", parallel=2).ping_hosts(["localhost"])

    assert result[0].host == "localhost"
    assert result[0].status == "Available"
    assert result[0].jitter_ms == 0.25


@pytest.mark.asyncio
async def test_ping_hosts_limits_parallelism(monkeypatch: pytest.MonkeyPatch) -> None:
    active = 0
    max_active = 0

    async def fake_async_ping(host: str, **_: object) -> FakePingResponse:
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)
        await asyncio.sleep(0.01)
        active -= 1
        return FakePingResponse(address=host, is_alive=True, avg_rtt=1.0, packets=[])

    monkeypatch.setattr(scanner_module, "async_ping", fake_async_ping)
    await NetworkScanner(lang="en", parallel=2).ping_hosts(["a", "b", "c", "d"])

    assert max_active == 2

