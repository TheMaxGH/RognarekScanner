"""Asynchronous ICMP scanner implementation."""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from statistics import pstdev
from typing import Any

from loguru import logger

from rognarok_scanner.core.exceptions import OperationCancelledError, PermissionRequiredError
from rognarok_scanner.core.models import PingResult, TraceHop, TraceRouteResult
from rognarok_scanner.localization import LocalizationManager

try:
    from icmplib import async_ping
except ImportError:  # pragma: no cover - covered in environments without optional deps
    async_ping = None

try:
    from icmplib import traceroute
except ImportError:  # pragma: no cover - covered in environments without optional deps
    traceroute = None


class NetworkScanner:
    """Выполняет параллельный ping и traceroute через asyncio."""

    def __init__(
        self,
        lang: str = "ru",
        parallel: int = 10,
        timeout: float = 2.0,
        source: str | None = None,
    ) -> None:
        self.i18n = LocalizationManager(lang)
        self.parallel = max(1, parallel)
        self.timeout = timeout
        self.source = source or None
        self._cancel_event = asyncio.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def reset(self) -> None:
        self._cancel_event.clear()

    async def ping_hosts(self, hosts: list[str]) -> list[PingResult]:
        self.reset()
        semaphore = asyncio.Semaphore(self.parallel)

        async def run(host: str) -> PingResult:
            async with semaphore:
                if self._cancel_event.is_set():
                    raise OperationCancelledError()
                return await self._ping_one(host)

        tasks = [asyncio.create_task(run(host)) for host in hosts]
        try:
            return await asyncio.gather(*tasks)
        except OperationCancelledError:
            for task in tasks:
                task.cancel()
            logger.info("Ping operation was cancelled by user")
            return [
                PingResult(
                    host=host,
                    ip=None,
                    rtt_ms=None,
                    jitter_ms=None,
                    status=self.i18n.t("status.cancelled"),
                    error=self.i18n.t("error.operation_cancelled"),
                )
                for host in hosts
            ]

    async def trace_route(self, host: str) -> TraceRouteResult:
        if traceroute is None:
            raise PermissionRequiredError(details="icmplib is not installed")
        if self._cancel_event.is_set():
            raise OperationCancelledError()

        try:
            logger.info("Starting traceroute for {}", host)
            hops = await asyncio.to_thread(
                traceroute,
                host,
                count=2,
                interval=0.05,
                timeout=self.timeout,
                source=self.source,
            )
        except PermissionError as exc:
            logger.exception("Permission denied while running traceroute")
            raise PermissionRequiredError(details=str(exc)) from exc
        except OSError as exc:
            logger.exception("Traceroute failed due to OS error")
            raise PermissionRequiredError(details=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001 - network backends raise platform-specific errors
            logger.exception("Traceroute failed for {}", host)
            return TraceRouteResult(
                host=host,
                status=self.i18n.t("status.error"),
                error=f"{self.i18n.t('error.traceroute_failed')}: {exc}",
            )

        trace_hops = [
            TraceHop(
                hop=int(getattr(hop, "distance", index)),
                ip=getattr(hop, "address", None),
                rtt_ms=self._round_or_none(getattr(hop, "avg_rtt", None)),
                status=self.i18n.t("status.alive"),
            )
            for index, hop in enumerate(hops, start=1)
        ]
        return TraceRouteResult(host=host, hops=trace_hops, status=self.i18n.t("status.alive"))

    async def ping_and_trace(self, hosts: list[str]) -> tuple[list[PingResult], list[TraceRouteResult]]:
        ping_results = await self.ping_hosts(hosts)
        traces = await asyncio.gather(*(self.trace_route(host) for host in hosts))
        return ping_results, list(traces)

    async def _ping_one(self, host: str) -> PingResult:
        if async_ping is None:
            raise PermissionRequiredError(details="icmplib is not installed")

        try:
            logger.info("Starting ping for {}", host)
            result = await async_ping(
                host,
                count=4,
                interval=0.2,
                timeout=self.timeout,
                source=self.source,
                privileged=True,
            )
        except PermissionError as exc:
            logger.exception("Permission denied while pinging {}", host)
            raise PermissionRequiredError(details=str(exc)) from exc
        except OSError as exc:
            logger.exception("OS error while pinging {}", host)
            raise PermissionRequiredError(details=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001 - host resolution and ICMP errors are backend-specific
            logger.exception("Ping failed for {}", host)
            return PingResult(
                host=host,
                ip=None,
                rtt_ms=None,
                jitter_ms=None,
                status=self.i18n.t("status.error"),
                error=str(exc),
            )

        is_alive = bool(getattr(result, "is_alive", False))
        rtts = self._extract_rtts(result)
        return PingResult(
            host=host,
            ip=getattr(result, "address", None),
            rtt_ms=self._round_or_none(getattr(result, "avg_rtt", None)),
            jitter_ms=self._round_or_none(pstdev(rtts) if len(rtts) > 1 else 0.0),
            status=self.i18n.t("status.alive" if is_alive else "status.unavailable"),
            error=None if is_alive else self.i18n.t("error.host_unavailable"),
        )

    @staticmethod
    def _extract_rtts(result: Any) -> list[float]:
        packets: Iterable[Any] = getattr(result, "packets", []) or []
        rtts = [float(getattr(packet, "time", 0.0)) for packet in packets if getattr(packet, "time", None)]
        if rtts:
            return rtts
        avg_rtt = getattr(result, "avg_rtt", None)
        return [float(avg_rtt)] if avg_rtt is not None else []

    @staticmethod
    def _round_or_none(value: Any) -> float | None:
        if value is None:
            return None
        return round(float(value), 2)
