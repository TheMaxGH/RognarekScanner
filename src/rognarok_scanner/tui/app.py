"""Textual based terminal interface for ROGNAROK SCANNER."""

from __future__ import annotations

import asyncio
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, DataTable, Footer, Header, Input, ListItem, ListView, RichLog, Static, TextArea

from rognarok_scanner.core.exceptions import ScannerError
from rognarok_scanner.core.logging import configure_logging
from rognarok_scanner.core.models import PingResult, TraceRouteResult
from rognarok_scanner.core.scanner import NetworkScanner


@dataclass(slots=True)
class TuiSettings:
    hosts: str = "google.com\ncloudflare.com\n1.1.1.1"
    path: str = "examples/hosts.txt"
    parallel: str = "10"
    timeout: str = "2"
    source: str = ""
    lang: str = "ru"


class RognarokTui(App[None]):
    """Full-screen terminal application with keyboard navigation."""

    CSS = """
    Screen {
        background: #090d1a;
        color: #f5f7fb;
    }
    #shell {
        height: 1fr;
    }
    #sidebar {
        width: 28;
        padding: 1 1;
        background: #121728;
        border-right: solid #2a3454;
    }
    #logo {
        color: #5ce1e6;
        text-style: bold;
        margin-bottom: 1;
    }
    ListView {
        height: auto;
    }
    ListItem {
        padding: 0 1;
        height: 3;
    }
    ListItem.--highlight {
        background: #242b49;
    }
    #main {
        padding: 1 2;
        width: 1fr;
    }
    .page {
        display: none;
        height: 1fr;
    }
    .page.active {
        display: block;
    }
    .card {
        border: round #2a3454;
        background: #11182b;
        padding: 1 2;
        margin-bottom: 1;
    }
    TextArea {
        height: 9;
        border: round #2a3454;
        background: #11182b;
    }
    Input {
        border: round #2a3454;
        background: #11182b;
    }
    Button {
        margin-right: 1;
    }
    DataTable {
        height: 1fr;
        border: round #2a3454;
        background: #11182b;
    }
    RichLog {
        height: 1fr;
        border: round #2a3454;
        background: #11182b;
    }
    """

    BINDINGS = [
        ("q", "quit", "Выход"),
        ("tab", "focus_next", "Следующее поле"),
        ("shift+tab", "focus_previous", "Предыдущее поле"),
        ("up", "nav_up", "Вверх"),
        ("down", "nav_down", "Вниз"),
        ("enter", "open_page", "Открыть"),
        ("f5", "run_ping", "Ping"),
        ("f6", "run_trace", "Traceroute"),
        ("f7", "run_both", "Ping+Trace"),
        ("ctrl+s", "save_settings", "Сохранить"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.settings_path = Path.home() / ".rognarok_scanner" / "tui_settings.json"
        self.settings = self._load_settings()
        self.page_index = 1
        self.results: list[dict[str, object]] = []

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="shell"):
            with Vertical(id="sidebar"):
                yield Static("ROGNAROK\nSCANNER", id="logo")
                yield ListView(
                    ListItem(Static("⌁  Обзор")),
                    ListItem(Static("◉  Сканер")),
                    ListItem(Static("≡  Логи")),
                    ListItem(Static("⚙  Настройки")),
                    id="nav",
                )
            with Vertical(id="main"):
                with Vertical(id="page-overview", classes="page"):
                    yield Static("", id="overview-body", classes="card")
                with Vertical(id="page-scanner", classes="page active"):
                    yield Static(
                        "Введите цели по одной на строку или загрузите TXT.\n"
                        "Tab — переход по полям, Shift+Tab — назад, Enter — нажать кнопку, Ctrl+S — сохранить.",
                        classes="card",
                    )
                    yield TextArea(text=self.settings.hosts, id="hosts-area")
                    with Horizontal():
                        yield Input(value=self.settings.path, placeholder="Путь к hosts.txt", id="hosts-path")
                        yield Button("[TXT] Загрузить", id="load-hosts", variant="primary")
                    with Horizontal():
                        yield Button("Ping [F5]", id="run-ping", variant="success")
                        yield Button("Traceroute [F6]", id="run-trace")
                        yield Button("Ping + Traceroute [F7]", id="run-both", variant="primary")
                        yield Button("Сохранить [Ctrl+S]", id="save")
                    table = DataTable(id="results-table")
                    table.add_columns("Операция", "Узел", "Hop", "IP", "RTT", "Jitter", "Статус", "Детали")
                    yield table
                with Vertical(id="page-logs", classes="page"):
                    yield RichLog(id="logs-view", wrap=True, highlight=True)
                with Vertical(id="page-settings", classes="page"):
                    yield Static("source IP можно оставить пустым для автоматического выбора интерфейса.", classes="card")
                    yield Input(value=self.settings.parallel, placeholder="Параллельные задачи", id="parallel-input")
                    yield Input(value=self.settings.timeout, placeholder="Тайм-аут ICMP, сек", id="timeout-input")
                    yield Input(value=self.settings.source, placeholder="source IP, например 192.168.1.10", id="source-input")
                    yield Input(value=self.settings.lang, placeholder="Язык: ru или en", id="lang-input")
                    yield Button("Сохранить настройки", id="save-settings", variant="primary")
        yield Footer()

    def _overview_page(self) -> Vertical:
        page = Vertical(id="page-overview", classes="page")
        page.border_title = "Обзор"
        page.mount(Static("", id="overview-body", classes="card"))
        return page

    def _scanner_page(self) -> Vertical:
        page = Vertical(id="page-scanner", classes="page active")
        page.border_title = "Сканер"
        page.mount(Static("Введите цели по одной на строку или загрузите TXT.", classes="card"))
        page.mount(TextArea(text=self.settings.hosts, id="hosts-area"))
        with Horizontal():
            path = Input(value=self.settings.path, placeholder="Путь к hosts.txt", id="hosts-path")
            page.mount(path)
            page.mount(Button("[TXT] Загрузить", id="load-hosts", variant="primary"))
        with Horizontal():
            page.mount(Button("Ping [F5]", id="run-ping", variant="success"))
            page.mount(Button("Traceroute [F6]", id="run-trace"))
            page.mount(Button("Ping + Traceroute [F7]", id="run-both", variant="primary"))
            page.mount(Button("Сохранить [Ctrl+S]", id="save"))
        table = DataTable(id="results-table")
        table.add_columns("Операция", "Узел", "Hop", "IP", "RTT", "Jitter", "Статус", "Детали")
        page.mount(table)
        return page

    def _logs_page(self) -> Vertical:
        page = Vertical(id="page-logs", classes="page")
        page.border_title = "Логи"
        page.mount(RichLog(id="logs-view", wrap=True, highlight=True))
        return page

    def _settings_page(self) -> Vertical:
        page = Vertical(id="page-settings", classes="page")
        page.border_title = "Настройки"
        page.mount(Static("source IP можно оставить пустым для автоматического выбора интерфейса.", classes="card"))
        page.mount(Input(value=self.settings.parallel, placeholder="Параллельные задачи", id="parallel-input"))
        page.mount(Input(value=self.settings.timeout, placeholder="Тайм-аут ICMP, сек", id="timeout-input"))
        page.mount(Input(value=self.settings.source, placeholder="source IP, например 192.168.1.10", id="source-input"))
        page.mount(Input(value=self.settings.lang, placeholder="Язык: ru или en", id="lang-input"))
        page.mount(Button("Сохранить настройки", id="save-settings", variant="primary"))
        return page

    def on_mount(self) -> None:
        self.title = "ROGNAROK SCANNER"
        self.query_one("#nav", ListView).index = self.page_index
        self.query_one("#nav", ListView).focus()
        self._switch_page(self.page_index)
        self._render_overview()
        self._load_logs()

    @on(ListView.Selected, "#nav")
    def on_nav_selected(self, event: ListView.Selected) -> None:
        self._switch_page(event.list_view.index or 0)

    @on(Button.Pressed, "#load-hosts")
    def load_hosts_pressed(self) -> None:
        path = Path(self.query_one("#hosts-path", Input).value.strip())
        if not path.exists():
            self.notify(f"Файл не найден: {path}", severity="error")
            return
        hosts = [line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
        self.query_one("#hosts-area", TextArea).text = "\n".join(hosts)
        self.notify(f"Загружено целей: {len(hosts)}")
        self._save_settings()

    @on(Button.Pressed, "#run-ping")
    def run_ping_pressed(self) -> None:
        self.run_worker(self._scan("ping"), exclusive=True)

    @on(Button.Pressed, "#run-trace")
    def run_trace_pressed(self) -> None:
        self.run_worker(self._scan("traceroute"), exclusive=True)

    @on(Button.Pressed, "#run-both")
    def run_both_pressed(self) -> None:
        self.run_worker(self._scan("both"), exclusive=True)

    @on(Button.Pressed, "#save")
    @on(Button.Pressed, "#save-settings")
    def save_pressed(self) -> None:
        self._save_settings()
        self.notify("Настройки сохранены")

    def action_nav_up(self) -> None:
        nav = self.query_one("#nav", ListView)
        nav.index = max(0, (nav.index or 0) - 1)

    def action_nav_down(self) -> None:
        nav = self.query_one("#nav", ListView)
        nav.index = min(3, (nav.index or 0) + 1)

    def action_focus_next(self) -> None:
        self.screen.focus_next()

    def action_focus_previous(self) -> None:
        self.screen.focus_previous()

    def action_open_page(self) -> None:
        self._switch_page(self.query_one("#nav", ListView).index or 0)

    def action_run_ping(self) -> None:
        self.run_worker(self._scan("ping"), exclusive=True)

    def action_run_trace(self) -> None:
        self.run_worker(self._scan("traceroute"), exclusive=True)

    def action_run_both(self) -> None:
        self.run_worker(self._scan("both"), exclusive=True)

    def action_save_settings(self) -> None:
        self._save_settings()
        self.notify("Настройки сохранены")

    def action_quit(self) -> None:
        self._save_settings()
        self.exit()

    async def _scan(self, mode: str) -> None:
        self._save_settings()
        hosts = self._hosts()
        if not hosts:
            self.notify("Список целей пуст", severity="warning")
            return
        table = self.query_one("#results-table", DataTable)
        table.clear()
        self.results = []
        scanner = NetworkScanner(
            lang=self._lang(),
            parallel=self._int_setting("#parallel-input", 10),
            timeout=float(self._int_setting("#timeout-input", 2)),
            source=self.query_one("#source-input", Input).value.strip() or None,
        )
        try:
            if mode in {"ping", "both"}:
                for result in await scanner.ping_hosts(hosts):
                    self._add_ping(result)
            if mode in {"traceroute", "both"}:
                traces = await asyncio.gather(*(scanner.trace_route(host) for host in hosts))
                for trace in traces:
                    self._add_trace(trace)
        except ScannerError as exc:
            self.notify(str(exc), severity="error")
        self._render_overview()
        self._load_logs()

    def _add_ping(self, result: PingResult) -> None:
        row = {
            "operation": "Ping",
            "host": result.host,
            "hop": "-",
            "ip": result.ip or "-",
            "rtt": result.rtt_ms,
            "jitter": result.jitter_ms,
            "status": result.status,
            "details": result.error or "",
        }
        self.results.append(row)
        self._append_table(row)

    def _add_trace(self, trace: TraceRouteResult) -> None:
        if not trace.hops:
            row = {
                "operation": "Traceroute",
                "host": trace.host,
                "hop": "-",
                "ip": "-",
                "rtt": None,
                "jitter": None,
                "status": trace.status,
                "details": trace.error or "Нет hop-данных",
            }
            self.results.append(row)
            self._append_table(row)
            return
        for hop in trace.hops:
            row = {
                "operation": "Traceroute",
                "host": trace.host,
                "hop": hop.hop,
                "ip": hop.ip or "-",
                "rtt": hop.rtt_ms,
                "jitter": None,
                "status": hop.status,
                "details": f"Переход {hop.hop}",
            }
            self.results.append(row)
            self._append_table(row)

    def _append_table(self, row: dict[str, object]) -> None:
        self.query_one("#results-table", DataTable).add_row(
            str(row["operation"]),
            str(row["host"]),
            str(row["hop"]),
            str(row["ip"]),
            "-" if row["rtt"] is None else str(row["rtt"]),
            "-" if row["jitter"] is None else str(row["jitter"]),
            str(row["status"]),
            str(row["details"]),
        )

    def _render_overview(self) -> None:
        if not self.results:
            body = (
                "[b]ROGNAROK SCANNER[/b]\n\n"
                "Обзор пуст. Запустите Ping, Traceroute или загрузите TXT со списком целей.\n\n"
                "Управление: ↑/↓ выбирают раздел, Enter открывает, F5/F6/F7 запускают диагностику."
            )
            self.query_one("#overview-body", Static).update(body)
            return
        hosts = sorted({str(row["host"]) for row in self.results})
        lines = [
            "[b]Карта доступности в терминале[/b]",
            "LOCAL -> host показывает факт проверки цели, а RTT — среднюю задержку ответов этого host.",
            "",
        ]
        for host in hosts:
            related = [row for row in self.results if row["host"] == host]
            rtts = [float(row["rtt"]) for row in related if row["rtt"] is not None]
            avg = sum(rtts) / len(rtts) if rtts else 0.0
            failed = any("Ошибка" in str(row["status"]) or "Error" in str(row["status"]) for row in related)
            marker = "!" if failed else "+"
            lines.append(f"LOCAL --[{marker}]--> {host:<28} avg RTT: {avg:.2f} ms  samples: {len(related)}")
        self.query_one("#overview-body", Static).update("\n".join(lines))

    def _load_logs(self) -> None:
        log = self.query_one("#logs-view", RichLog)
        log.clear()
        path = Path("logs/app.log")
        if not path.exists():
            log.write("Логи пока не созданы.")
            return
        log.write(path.read_text(encoding="utf-8", errors="replace")[-12000:])

    def _switch_page(self, index: int) -> None:
        self.page_index = index
        ids = ["#page-overview", "#page-scanner", "#page-logs", "#page-settings"]
        for page_id in ids:
            self.query_one(page_id).remove_class("active")
        self.query_one(ids[index]).add_class("active")
        if index == 2:
            self._load_logs()

    def _hosts(self) -> list[str]:
        return [line.strip() for line in self.query_one("#hosts-area", TextArea).text.splitlines() if line.strip()]

    def _lang(self) -> str:
        lang = self.query_one("#lang-input", Input).value.strip().lower()
        return lang if lang in {"ru", "en"} else "ru"

    def _int_setting(self, selector: str, default: int) -> int:
        try:
            return max(1, int(self.query_one(selector, Input).value.strip()))
        except ValueError:
            return default

    def _load_settings(self) -> TuiSettings:
        if not self.settings_path.exists():
            return TuiSettings()
        try:
            data = json.loads(self.settings_path.read_text(encoding="utf-8"))
            defaults = asdict(TuiSettings())
            return TuiSettings(**{**defaults, **data})
        except (OSError, TypeError, json.JSONDecodeError):
            return TuiSettings()

    def _save_settings(self) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "hosts": self.query_one("#hosts-area", TextArea).text,
            "path": self.query_one("#hosts-path", Input).value,
            "parallel": self.query_one("#parallel-input", Input).value,
            "timeout": self.query_one("#timeout-input", Input).value,
            "source": self.query_one("#source-input", Input).value,
            "lang": self.query_one("#lang-input", Input).value,
        }
        self.settings_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def on_exit(self) -> None:
        self._save_settings()


def main() -> int:
    configure_logging()
    RognarokTui().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
