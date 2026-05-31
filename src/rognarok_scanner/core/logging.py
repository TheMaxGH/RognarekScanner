"""Loguru configuration for developer diagnostics."""

from __future__ import annotations

from pathlib import Path

from loguru import logger


def configure_logging(log_dir: str | Path = "logs") -> None:
    """Настраивает англоязычные системные логи для разработчика."""

    path = Path(log_dir)
    path.mkdir(parents=True, exist_ok=True)
    logger.remove()
    logger.add(
        path / "app.log",
        level="INFO",
        rotation="1 MB",
        retention=5,
        enqueue=True,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
    )

