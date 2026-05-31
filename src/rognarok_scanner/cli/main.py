"""Click based command line interface."""

from __future__ import annotations

import asyncio
from pathlib import Path

import click

from rognarok_scanner.core.exceptions import ScannerError
from rognarok_scanner.core.logging import configure_logging
from rognarok_scanner.core.scanner import NetworkScanner
from rognarok_scanner.localization import LocalizationManager
from rognarok_scanner.tui.app import main as tui_main


def _read_hosts(target: str) -> list[str]:
    path = Path(target)
    if path.exists() and path.is_file():
        return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [target]


def _format_value(value: object) -> str:
    return "-" if value is None else str(value)


def _print_ping_table(results: list[object], i18n: LocalizationManager) -> None:
    headers = [
        i18n.t("table.host"),
        i18n.t("table.ip"),
        i18n.t("table.rtt"),
        i18n.t("table.jitter"),
        i18n.t("table.status"),
    ]
    click.echo(" | ".join(headers))
    click.echo("-" * 72)
    for item in results:
        click.echo(
            " | ".join(
                [
                    _format_value(getattr(item, "host", None)),
                    _format_value(getattr(item, "ip", None)),
                    _format_value(getattr(item, "rtt_ms", None)),
                    _format_value(getattr(item, "jitter_ms", None)),
                    _format_value(getattr(item, "status", None)),
                ],
            ),
        )


@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx: click.Context) -> None:
    """ROGNAROK SCANNER network utility."""

    configure_logging()
    if ctx.invoked_subcommand is None:
        tui_main()


@cli.command("tui")
def tui_command() -> None:
    """Open the full-screen terminal interface."""

    tui_main()


@cli.command("ping")
@click.argument("target")
@click.option("--parallel", default=10, show_default=True, type=int)
@click.option("--lang", default="ru", show_default=True, type=click.Choice(["ru", "en"]))
def ping_command(target: str, parallel: int, lang: str) -> None:
    """Run parallel ping for a host or a file with hosts."""

    i18n = LocalizationManager(lang)
    hosts = _read_hosts(target)
    scanner = NetworkScanner(lang=lang, parallel=parallel)
    click.echo(i18n.t("cli.ping.start", count=len(hosts)))
    try:
        results = asyncio.run(scanner.ping_hosts(hosts))
    except ScannerError as exc:
        raise click.ClickException(i18n.t("cli.error", message=exc.localized(i18n))) from exc
    _print_ping_table(results, i18n)
    click.echo(i18n.t("cli.done"))


@cli.command("traceroute")
@click.argument("host")
@click.option("--lang", default="ru", show_default=True, type=click.Choice(["ru", "en"]))
def traceroute_command(host: str, lang: str) -> None:
    """Run traceroute for a host."""

    i18n = LocalizationManager(lang)
    scanner = NetworkScanner(lang=lang)
    click.echo(i18n.t("cli.traceroute.start", host=host))
    try:
        result = asyncio.run(scanner.trace_route(host))
    except ScannerError as exc:
        raise click.ClickException(i18n.t("cli.error", message=exc.localized(i18n))) from exc

    for hop in result.hops:
        click.echo(f"{hop.hop:>2} | {_format_value(hop.ip):<40} | {_format_value(hop.rtt_ms)} ms")
    if result.error:
        raise click.ClickException(result.error)
    click.echo(i18n.t("cli.done"))


if __name__ == "__main__":
    cli()
