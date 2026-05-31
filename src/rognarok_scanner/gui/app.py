"""PySide6 GUI entry point."""

from __future__ import annotations

import asyncio
import sys
from dataclasses import dataclass

from PySide6.QtCore import QObject, QThread, Signal, Slot
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from rognarok_scanner.core.exceptions import ScannerError
from rognarok_scanner.core.logging import configure_logging
from rognarok_scanner.core.models import PingResult
from rognarok_scanner.core.scanner import NetworkScanner
from rognarok_scanner.localization import LocalizationManager


@dataclass(slots=True)
class ScanRequest:
    hosts: list[str]
    mode: str
    lang: str


class ScanWorker(QObject):
    """Worker запускает asyncio-операции вне GUI-потока."""

    progress = Signal(int)
    ping_result = Signal(object)
    error = Signal(str)
    finished = Signal()

    def __init__(self, request: ScanRequest) -> None:
        super().__init__()
        self.request = request
        self.scanner = NetworkScanner(lang=request.lang, parallel=10)

    @Slot()
    def run(self) -> None:
        try:
            asyncio.run(self._run_async())
        except ScannerError as exc:
            self.error.emit(exc.localized(LocalizationManager(self.request.lang)))
        except Exception as exc:  # noqa: BLE001 - GUI must show unexpected backend errors
            self.error.emit(str(exc))
        finally:
            self.finished.emit()

    def cancel(self) -> None:
        self.scanner.cancel()

    async def _run_async(self) -> None:
        if self.request.mode in {"ping", "both"}:
            results = await self.scanner.ping_hosts(self.request.hosts)
            for index, result in enumerate(results, start=1):
                self.ping_result.emit(result)
                self.progress.emit(int(index / max(1, len(results)) * 100))
        if self.request.mode in {"traceroute", "both"}:
            for index, host in enumerate(self.request.hosts, start=1):
                trace = await self.scanner.trace_route(host)
                status = trace.status if not trace.error else trace.error
                self.ping_result.emit(
                    PingResult(
                        host=host,
                        ip=trace.hops[-1].ip if trace.hops else None,
                        rtt_ms=trace.hops[-1].rtt_ms if trace.hops else None,
                        jitter_ms=None,
                        status=status,
                        error=trace.error,
                    ),
                )
                self.progress.emit(int(index / max(1, len(self.request.hosts)) * 100))


class MainWindow(QMainWindow):
    """Главное окно ROGNAROK SCANNER."""

    def __init__(self) -> None:
        super().__init__()
        self.i18n = LocalizationManager("ru")
        self.thread: QThread | None = None
        self.worker: ScanWorker | None = None
        self._build_ui()
        self._apply_language()

    def tr_text(self, key: str, **kwargs: object) -> str:
        return self.i18n.t(key, **kwargs)

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)

        top_bar = QHBoxLayout()
        self.language_label = QLabel()
        self.language_combo = QComboBox()
        self.language_combo.addItems(["RU", "EN"])
        self.language_combo.currentTextChanged.connect(self._change_language)
        top_bar.addWidget(self.language_label)
        top_bar.addWidget(self.language_combo)
        top_bar.addStretch()

        self.hosts_input = QPlainTextEdit()
        self.hosts_input.setPlainText("google.com\ncloudflare.com\n1.1.1.1")

        buttons = QHBoxLayout()
        self.ping_button = QPushButton()
        self.trace_button = QPushButton()
        self.both_button = QPushButton()
        self.cancel_button = QPushButton()
        self.cancel_button.setEnabled(False)
        self.ping_button.clicked.connect(lambda: self._start_scan("ping"))
        self.trace_button.clicked.connect(lambda: self._start_scan("traceroute"))
        self.both_button.clicked.connect(lambda: self._start_scan("both"))
        self.cancel_button.clicked.connect(self._cancel_scan)
        for button in [self.ping_button, self.trace_button, self.both_button, self.cancel_button]:
            buttons.addWidget(button)

        self.table = QTableWidget(0, 5)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        self.progress = QProgressBar()
        self.status_label = QLabel()

        layout.addLayout(top_bar)
        layout.addWidget(self.hosts_input)
        layout.addLayout(buttons)
        layout.addWidget(self.table)
        layout.addWidget(self.progress)
        layout.addWidget(self.status_label)

        self.setCentralWidget(root)
        self.resize(920, 620)

    def _apply_language(self) -> None:
        self.setWindowTitle(self.tr_text("app.title"))
        self.language_label.setText(self.tr_text("gui.language"))
        self.hosts_input.setPlaceholderText(self.tr_text("gui.hosts.placeholder"))
        self.ping_button.setText(self.tr_text("gui.ping"))
        self.trace_button.setText(self.tr_text("gui.traceroute"))
        self.both_button.setText(self.tr_text("gui.ping_traceroute"))
        self.cancel_button.setText(self.tr_text("gui.cancel"))
        self.status_label.setText(self.tr_text("gui.ready"))
        self.table.setHorizontalHeaderLabels(
            [
                self.tr_text("table.host"),
                self.tr_text("table.ip"),
                self.tr_text("table.rtt"),
                self.tr_text("table.jitter"),
                self.tr_text("table.status"),
            ],
        )

    def _change_language(self, value: str) -> None:
        self.i18n.set_language(value.lower())
        self._apply_language()

    def _hosts(self) -> list[str]:
        return [line.strip() for line in self.hosts_input.toPlainText().splitlines() if line.strip()]

    def _start_scan(self, mode: str) -> None:
        hosts = self._hosts()
        if not hosts:
            return
        self.table.setRowCount(0)
        self.progress.setValue(0)
        self.status_label.setText(self.tr_text("gui.running"))
        self._set_running(True)

        self.thread = QThread(self)
        self.worker = ScanWorker(ScanRequest(hosts=hosts, mode=mode, lang=self.i18n.lang))
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.ping_result.connect(self._add_result)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.error.connect(self._show_error)
        self.worker.finished.connect(self._scan_finished)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    def _set_running(self, running: bool) -> None:
        self.ping_button.setEnabled(not running)
        self.trace_button.setEnabled(not running)
        self.both_button.setEnabled(not running)
        self.cancel_button.setEnabled(running)

    def _cancel_scan(self) -> None:
        if self.worker:
            self.worker.cancel()
        self.status_label.setText(self.tr_text("gui.cancelled"))

    @Slot(object)
    def _add_result(self, result: PingResult) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        values = [result.host, result.ip, result.rtt_ms, result.jitter_ms, result.status]
        for column, value in enumerate(values):
            self.table.setItem(row, column, QTableWidgetItem("-" if value is None else str(value)))

    @Slot(str)
    def _show_error(self, message: str) -> None:
        QMessageBox.warning(self, self.tr_text("app.title"), message)

    @Slot()
    def _scan_finished(self) -> None:
        self._set_running(False)
        if self.status_label.text() != self.tr_text("gui.cancelled"):
            self.status_label.setText(self.tr_text("gui.completed"))


def main() -> int:
    configure_logging()
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

