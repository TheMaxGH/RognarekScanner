"""PySide6 GUI entry point."""

from __future__ import annotations

import asyncio
import socket
import sys
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QPointF, QRectF, QSettings, Qt, QThread, Signal, Slot
from PySide6.QtGui import QColor, QFontDatabase, QIcon, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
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
    parallel: int
    timeout: float
    source: str | None


@dataclass(slots=True)
class ResultRow:
    operation: str
    host: str
    hop: str
    ip: str | None
    rtt_ms: float | None
    jitter_ms: float | None
    status: str
    details: str
    error: bool = False


class OverviewChart(QWidget):
    """Compact network map and latency chart."""

    def __init__(self, i18n: LocalizationManager) -> None:
        super().__init__()
        self.i18n = i18n
        self.rows: list[ResultRow] = []
        self.setMinimumHeight(260)

    def set_rows(self, rows: list[ResultRow]) -> None:
        self.rows = rows
        self.update()

    def paintEvent(self, event: object) -> None:  # noqa: N802 - Qt API
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(18, 18, -18, -18)
        painter.fillRect(self.rect(), QColor("#11182b"))

        if not self.rows:
            painter.setPen(QColor("#9ea8c3"))
            painter.drawText(rect, Qt.AlignCenter, self.i18n.t("gui.chart.empty"))
            return

        painter.setPen(QColor("#dfe5f7"))
        painter.drawText(
            QRectF(rect.left(), rect.top(), rect.width(), 22),
            Qt.AlignLeft,
            self.i18n.t("gui.chart.map_title"),
        )
        painter.setPen(QColor("#9ea8c3"))
        painter.drawText(
            QRectF(rect.left(), rect.top() + 20, rect.width() * 0.48, 36),
            Qt.TextWordWrap,
            self.i18n.t("gui.chart.map_note"),
        )
        painter.setPen(QColor("#dfe5f7"))
        painter.drawText(
            QRectF(rect.left() + rect.width() * 0.54, rect.top(), rect.width() * 0.44, 22),
            Qt.AlignLeft,
            self.i18n.t("gui.chart.rtt_title"),
        )
        painter.setPen(QColor("#9ea8c3"))
        painter.drawText(
            QRectF(rect.left() + rect.width() * 0.54, rect.top() + 20, rect.width() * 0.44, 36),
            Qt.TextWordWrap,
            self.i18n.t("gui.chart.rtt_note"),
        )
        left = QRectF(rect.left(), rect.top() + 72, rect.width() * 0.48, rect.height() - 90)
        right = QRectF(rect.left() + rect.width() * 0.54, rect.top() + 72, rect.width() * 0.44, rect.height() - 90)
        self._draw_network_map(painter, left)
        self._draw_latency_chart(painter, right)
        self._draw_legend(painter, QRectF(rect.left(), rect.bottom() - 20, rect.width(), 18))

    def _draw_network_map(self, painter: QPainter, rect: QRectF) -> None:
        center = QPointF(rect.left() + 70, rect.center().y())
        local_radius = 28
        remote_radius = 22
        painter.setPen(QPen(QColor("#5ce1e6"), 2))
        painter.setBrush(QColor("#1f2a44"))
        painter.drawEllipse(center, local_radius, local_radius)
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(center.x() - 40, center.y() - 8, 80, 18), Qt.AlignCenter, "LOCAL")

        hosts = list(dict.fromkeys(row.host for row in self.rows))[:6]
        step = rect.height() / max(1, len(hosts))
        for index, host in enumerate(hosts):
            y = rect.top() + step * index + step / 2
            node = QPointF(rect.right() - 95, y)
            related = [row for row in self.rows if row.host == host]
            has_error = any(row.error for row in related)
            color = QColor("#ff6b8a" if has_error else "#6c7cff")
            painter.setPen(QPen(color, 2))
            vector = node - center
            length = (vector.x() ** 2 + vector.y() ** 2) ** 0.5 or 1.0
            unit = QPointF(vector.x() / length, vector.y() / length)
            line_start = QPointF(center.x() + unit.x() * (local_radius + 4), center.y() + unit.y() * (local_radius + 4))
            line_end = QPointF(node.x() - unit.x() * (remote_radius + 4), node.y() - unit.y() * (remote_radius + 4))
            painter.drawLine(line_start, line_end)
            painter.setBrush(QColor("#351b32" if has_error else "#202942"))
            painter.drawEllipse(node, remote_radius, remote_radius)
            painter.setPen(QColor("#dfe5f7"))
            status = self.i18n.t("gui.chart.status.error" if has_error else "gui.chart.status.ok")
            avg = self._avg_rtt(related)
            suffix = f" · {avg:.2f} {self.i18n.t('gui.chart.ms')}" if avg is not None else ""
            painter.drawText(
                QRectF(node.x() + 32, node.y() - 18, 220, 18),
                Qt.AlignLeft,
                host,
            )
            painter.setPen(QColor("#9ea8c3"))
            painter.drawText(
                QRectF(node.x() + 32, node.y() + 2, 220, 18),
                Qt.AlignLeft,
                f"{status}{suffix}",
            )

    def _draw_latency_chart(self, painter: QPainter, rect: QRectF) -> None:
        rtts = [row.rtt_ms for row in self.rows if row.rtt_ms is not None]
        chart = rect.adjusted(42, 12, -12, -34)
        painter.setPen(QPen(QColor("#2a314d"), 1))
        painter.drawLine(chart.bottomLeft(), chart.bottomRight())
        painter.drawLine(chart.bottomLeft(), chart.topLeft())
        if not rtts:
            painter.setPen(QColor("#9ea8c3"))
            painter.drawText(chart, Qt.AlignCenter, self.i18n.t("gui.chart.no_rtt"))
            return
        max_rtt = max(max(rtts), 1.0)
        for i in range(5):
            y = chart.top() + chart.height() * i / 4
            painter.drawLine(QPointF(chart.left(), y), QPointF(chart.right(), y))
            label = max_rtt - max_rtt * i / 4
            painter.setPen(QColor("#9ea8c3"))
            painter.drawText(QRectF(rect.left(), y - 8, 36, 16), Qt.AlignRight, f"{label:.1f}")
            painter.setPen(QPen(QColor("#2a314d"), 1))
        path = QPainterPath()
        points: list[QPointF] = []
        for index, rtt in enumerate(rtts):
            x = chart.left() + chart.width() * index / max(1, len(rtts) - 1)
            y = chart.bottom() - chart.height() * rtt / max_rtt
            points.append(QPointF(x, y))
            if index == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        painter.setPen(QPen(QColor("#5ce1e6"), 3))
        painter.drawPath(path)
        painter.setBrush(QColor("#5ce1e6"))
        painter.setPen(QColor("#0f172a"))
        for index, point in enumerate(points, start=1):
            painter.drawEllipse(point, 4, 4)
            painter.setPen(QColor("#dfe5f7"))
            painter.drawText(QRectF(point.x() - 18, point.y() - 24, 44, 16), Qt.AlignCenter, f"{rtts[index - 1]:.2f}")
            painter.setPen(QColor("#0f172a"))
        painter.setPen(QColor("#9ea8c3"))
        painter.drawText(QRectF(chart.left(), chart.bottom() + 10, chart.width(), 18), Qt.AlignCenter, self.i18n.t("gui.chart.order"))
        painter.drawText(QRectF(rect.left(), chart.top() - 8, 34, 18), Qt.AlignRight, self.i18n.t("gui.chart.ms"))

    def _draw_legend(self, painter: QPainter, rect: QRectF) -> None:
        items = [
            ("#5ce1e6", self.i18n.t("gui.chart.legend.local")),
            ("#6c7cff", self.i18n.t("gui.chart.legend.ok")),
            ("#ff6b8a", self.i18n.t("gui.chart.legend.error")),
        ]
        x = rect.left()
        for color, label in items:
            painter.setBrush(QColor(color))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(x + 8, rect.center().y()), 5, 5)
            painter.setPen(QColor("#b9c4e2"))
            painter.drawText(QRectF(x + 20, rect.top(), 150, rect.height()), Qt.AlignVCenter, label)
            x += 160

    @staticmethod
    def _avg_rtt(rows: list[ResultRow]) -> float | None:
        values = [row.rtt_ms for row in rows if row.rtt_ms is not None]
        if not values:
            return None
        return sum(values) / len(values)


class ScanWorker(QObject):
    """Runs asyncio network operations outside the GUI thread."""

    progress = Signal(int)
    result = Signal(object)
    error = Signal(str)
    finished = Signal()

    def __init__(self, request: ScanRequest) -> None:
        super().__init__()
        self.request = request
        self.scanner = NetworkScanner(
            lang=request.lang,
            parallel=request.parallel,
            timeout=request.timeout,
            source=request.source,
        )
        self.i18n = LocalizationManager(request.lang)

    @Slot()
    def run(self) -> None:
        try:
            asyncio.run(self._run_async())
        except ScannerError as exc:
            self.error.emit(exc.localized(self.i18n))
        except Exception as exc:  # noqa: BLE001 - GUI must show unexpected backend errors
            self.error.emit(str(exc))
        finally:
            self.finished.emit()

    def cancel(self) -> None:
        self.scanner.cancel()

    async def _run_async(self) -> None:
        total_units = len(self.request.hosts) * (2 if self.request.mode == "both" else 1)
        completed = 0
        if self.request.mode in {"ping", "both"}:
            results = await self.scanner.ping_hosts(self.request.hosts)
            for result in results:
                self.result.emit(self._ping_row(result))
                completed += 1
                self.progress.emit(int(completed / max(1, total_units) * 100))
        if self.request.mode in {"traceroute", "both"}:
            for host in self.request.hosts:
                trace = await self.scanner.trace_route(host)
                if trace.hops:
                    for hop in trace.hops:
                        self.result.emit(
                            ResultRow(
                                operation="Traceroute",
                                host=host,
                                hop=str(hop.hop),
                                ip=hop.ip,
                                rtt_ms=hop.rtt_ms,
                                jitter_ms=None,
                                status=hop.status,
                                details=self.i18n.t("gui.trace.hop", hop=hop.hop),
                            ),
                        )
                else:
                    self.result.emit(
                        ResultRow(
                            operation="Traceroute",
                            host=host,
                            hop="-",
                            ip=None,
                            rtt_ms=None,
                            jitter_ms=None,
                            status=trace.status,
                            details=trace.error or self.i18n.t("gui.trace.empty"),
                            error=bool(trace.error),
                        ),
                    )
                completed += 1
                self.progress.emit(int(completed / max(1, total_units) * 100))

    def _ping_row(self, result: PingResult) -> ResultRow:
        return ResultRow(
            operation="Ping",
            host=result.host,
            hop="-",
            ip=result.ip,
            rtt_ms=result.rtt_ms,
            jitter_ms=result.jitter_ms,
            status=result.status,
            details=result.error or "",
            error=bool(result.error),
        )


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()
        self.i18n = LocalizationManager("ru")
        self.thread: QThread | None = None
        self.worker: ScanWorker | None = None
        self.rows: list[ResultRow] = []
        self.total_count = 0
        self.available_count = 0
        self.failed_count = 0
        self.rtt_values: list[float] = []
        self.settings = QSettings("ROGNAROK", "ROGNAROK SCANNER")
        self.app_font_family = self._load_app_font()
        self.setWindowIcon(QIcon(str(self._asset_path("rognarok_icon.png"))))
        self._build_ui()
        self._apply_style()
        self._apply_language()
        self._refresh_interfaces()
        self._restore_state()

    def tr_text(self, key: str, **kwargs: object) -> str:
        return self.i18n.t(key, **kwargs)

    def _load_app_font(self) -> str:
        candidates = [
            Path(getattr(sys, "_MEIPASS", "")) / "fonts" / "Greengoth SHA_0.otf",
            Path(getattr(sys, "_MEIPASS", "")) / "Fonts" / "Greengoth SHA_0.otf",
            Path.cwd() / "fonts" / "Greengoth SHA_0.otf",
            Path.cwd() / "Fonts" / "Greengoth SHA_0.otf",
            Path(__file__).resolve().parents[3] / "fonts" / "Greengoth SHA_0.otf",
            Path(__file__).resolve().parents[3] / "Fonts" / "Greengoth SHA_0.otf",
        ]
        for path in candidates:
            if path.exists():
                font_id = QFontDatabase.addApplicationFont(str(path))
                families = QFontDatabase.applicationFontFamilies(font_id)
                if families:
                    return families[0]
        return "Arial"

    def _asset_path(self, name: str) -> Path:
        candidates = [
            Path(getattr(sys, "_MEIPASS", "")) / "assets" / name,
            Path.cwd() / "assets" / name,
            Path(__file__).resolve().parents[3] / "assets" / name,
        ]
        for path in candidates:
            if path.exists():
                return path
        return candidates[-1]

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        shell = QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(236)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(22, 26, 22, 24)
        sidebar_layout.setSpacing(14)

        self.logo_label = QLabel("ROGNAROK")
        self.logo_label.setObjectName("logoLabel")
        self.logo_caption = QLabel("SCANNER")
        self.logo_caption.setObjectName("logoCaption")
        sidebar_layout.addWidget(self.logo_label)
        sidebar_layout.addWidget(self.logo_caption)

        self.nav_buttons = [
            self._nav_button("⌁", 0),
            self._nav_button("◉", 1),
            self._nav_button("≡", 2),
            self._nav_button("⚙", 3),
        ]
        for button in self.nav_buttons:
            sidebar_layout.addWidget(button)
        sidebar_layout.addStretch()

        content = QWidget()
        content.setObjectName("content")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(18)

        layout.addLayout(self._top_bar())
        self.pages = QStackedWidget()
        self.pages.addWidget(self._overview_page())
        self.pages.addWidget(self._scanner_page())
        self.pages.addWidget(self._logs_page())
        self.pages.addWidget(self._settings_page())
        layout.addWidget(self.pages)

        shell.addWidget(sidebar)
        shell.addWidget(content)
        self.setCentralWidget(root)
        self.resize(1320, 820)
        self._activate_page(1)

    def _nav_button(self, icon: str, page: int) -> QPushButton:
        button = QPushButton()
        button.setObjectName("navButton")
        button.setProperty("page", page)
        button.clicked.connect(lambda: self._activate_page(page))
        button.setMinimumHeight(38)
        button.setCursor(Qt.PointingHandCursor)
        button.icon_prefix = icon  # type: ignore[attr-defined]
        return button

    def _top_bar(self) -> QHBoxLayout:
        top_bar = QHBoxLayout()
        title_block = QVBoxLayout()
        self.title_label = QLabel()
        self.title_label.setObjectName("titleLabel")
        self.subtitle_label = QLabel()
        self.subtitle_label.setObjectName("subtitleLabel")
        title_block.addWidget(self.title_label)
        title_block.addWidget(self.subtitle_label)
        self.language_label = QLabel()
        self.language_label.setObjectName("smallLabel")
        self.language_combo = QComboBox()
        self.language_combo.setFixedWidth(92)
        self.language_combo.addItems(["RU", "EN"])
        self.language_combo.currentTextChanged.connect(self._change_language)
        top_bar.addLayout(title_block)
        top_bar.addStretch()
        top_bar.addWidget(self.language_label)
        top_bar.addWidget(self.language_combo)
        return top_bar

    def _overview_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        self.overview_title = QLabel()
        self.overview_title.setObjectName("sectionTitle")
        self.overview_subtitle = QLabel()
        self.overview_subtitle.setObjectName("subtitleLabel")
        self.overview_chart = OverviewChart(self.i18n)
        self.overview_chart.setObjectName("chartCard")
        layout.addWidget(self.overview_title)
        layout.addWidget(self.overview_subtitle)
        layout.addWidget(self.overview_chart, 1)
        return page

    def _scanner_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        summary = QHBoxLayout()
        summary.setSpacing(14)
        self.targets_card, self.targets_value = self._create_metric_card("⌖", "0")
        self.available_card, self.available_value = self._create_metric_card("✓", "0")
        self.failed_card, self.failed_value = self._create_metric_card("!", "0")
        self.avg_rtt_card, self.avg_rtt_value = self._create_metric_card("↯", "-")
        for card in [self.targets_card, self.available_card, self.failed_card, self.avg_rtt_card]:
            summary.addWidget(card)

        self.hosts_input = QPlainTextEdit()
        self.hosts_input.setObjectName("hostsInput")
        self.hosts_input.setMinimumHeight(132)
        self.hosts_input.setMaximumHeight(170)
        self.hosts_input.setPlainText("google.com\ncloudflare.com\n1.1.1.1")

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self.load_hosts_button = QPushButton()
        self.ping_button = QPushButton("▶ Ping")
        self.trace_button = QPushButton("⌁ Traceroute")
        self.both_button = QPushButton("◈ Ping + Traceroute")
        self.cancel_button = QPushButton("■")
        self.load_hosts_button.setObjectName("secondaryButton")
        self.ping_button.setObjectName("primaryButton")
        self.trace_button.setObjectName("secondaryButton")
        self.both_button.setObjectName("secondaryButton")
        self.cancel_button.setObjectName("dangerButton")
        self.cancel_button.setEnabled(False)
        self.load_hosts_button.clicked.connect(self._load_hosts_file)
        self.ping_button.clicked.connect(lambda: self._start_scan("ping"))
        self.trace_button.clicked.connect(lambda: self._start_scan("traceroute"))
        self.both_button.clicked.connect(lambda: self._start_scan("both"))
        self.cancel_button.clicked.connect(self._cancel_scan)
        for button in [self.load_hosts_button, self.ping_button, self.trace_button, self.both_button, self.cancel_button]:
            buttons.addWidget(button)

        self.table = QTableWidget(0, 8)
        self.table.setObjectName("resultsTable")
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.progress = QProgressBar()
        self.progress.setObjectName("scanProgress")
        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")

        layout.addLayout(summary)
        layout.addWidget(self.hosts_input)
        layout.addLayout(buttons)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.progress)
        layout.addWidget(self.status_label)
        return page

    def _logs_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        self.logs_title = QLabel()
        self.logs_title.setObjectName("sectionTitle")
        self.logs_text = QTextEdit()
        self.logs_text.setObjectName("logsText")
        self.logs_text.setReadOnly(True)
        refresh = QPushButton("↻")
        refresh.setObjectName("secondaryButton")
        refresh.clicked.connect(self._load_logs)
        layout.addWidget(self.logs_title)
        layout.addWidget(refresh)
        layout.addWidget(self.logs_text, 1)
        return page

    def _settings_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        self.settings_title = QLabel()
        self.settings_title.setObjectName("sectionTitle")
        form = QFrame()
        form.setObjectName("settingsCard")
        grid = QGridLayout(form)
        grid.setContentsMargins(20, 18, 20, 18)
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(14)
        self.interface_label = QLabel()
        self.interface_combo = QComboBox()
        self.interface_hint = QLabel()
        self.interface_hint.setObjectName("hintLabel")
        self.timeout_label = QLabel()
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(1, 30)
        self.timeout_spin.setValue(2)
        self.parallel_label = QLabel()
        self.parallel_spin = QSpinBox()
        self.parallel_spin.setRange(1, 256)
        self.parallel_spin.setValue(10)
        grid.addWidget(self.interface_label, 0, 0)
        grid.addWidget(self.interface_combo, 0, 1)
        grid.addWidget(self.interface_hint, 1, 1)
        grid.addWidget(self.timeout_label, 2, 0)
        grid.addWidget(self.timeout_spin, 2, 1)
        grid.addWidget(self.parallel_label, 3, 0)
        grid.addWidget(self.parallel_spin, 3, 1)
        layout.addWidget(self.settings_title)
        layout.addWidget(form)
        layout.addStretch()
        return page

    def _create_metric_card(self, icon: str, value: str) -> tuple[QFrame, QLabel]:
        card = QFrame()
        card.setObjectName("metricCard")
        card.setMinimumHeight(110)
        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(18, 14, 18, 14)
        icon_label = QLabel(icon)
        icon_label.setObjectName("metricIcon")
        text_layout = QVBoxLayout()
        label = QLabel()
        label.setObjectName("metricLabel")
        number = QLabel(value)
        number.setObjectName("metricValue")
        text_layout.addWidget(label)
        text_layout.addWidget(number)
        text_layout.addStretch()
        card_layout.addWidget(icon_label)
        card_layout.addLayout(text_layout)
        card.metric_label = label  # type: ignore[attr-defined]
        return card, number

    def _activate_page(self, page: int) -> None:
        self.pages.setCurrentIndex(page)
        for button in self.nav_buttons:
            button.setObjectName("navButtonActive" if button.property("page") == page else "navButton")
            button.style().unpolish(button)
            button.style().polish(button)
        if page == 2:
            self._load_logs()

    def _apply_language(self) -> None:
        self.setWindowTitle(self.tr_text("app.title"))
        self.title_label.setText(self.tr_text("app.title"))
        self.subtitle_label.setText(self.tr_text("gui.subtitle"))
        self.language_label.setText(self.tr_text("gui.language"))
        nav_labels = [
            self.tr_text("gui.sidebar.overview"),
            self.tr_text("gui.sidebar.scanner"),
            self.tr_text("gui.sidebar.logs"),
            self.tr_text("gui.sidebar.settings"),
        ]
        for button, label in zip(self.nav_buttons, nav_labels, strict=True):
            button.setText(f"{button.icon_prefix}  {label}")  # type: ignore[attr-defined]
        self.overview_title.setText(self.tr_text("gui.overview.title"))
        self.overview_subtitle.setText(self.tr_text("gui.overview.subtitle"))
        self.logs_title.setText(self.tr_text("gui.logs.title"))
        self.settings_title.setText(self.tr_text("gui.settings.title"))
        self.interface_label.setText(self.tr_text("gui.settings.interface"))
        self.interface_hint.setText(self.tr_text("gui.settings.interface.hint"))
        self.timeout_label.setText(self.tr_text("gui.settings.timeout"))
        self.parallel_label.setText(self.tr_text("gui.settings.parallel"))
        self.targets_card.metric_label.setText(self.tr_text("gui.targets.count"))  # type: ignore[attr-defined]
        self.available_card.metric_label.setText(self.tr_text("gui.available.count"))  # type: ignore[attr-defined]
        self.failed_card.metric_label.setText(self.tr_text("gui.failed.count"))  # type: ignore[attr-defined]
        self.avg_rtt_card.metric_label.setText(self.tr_text("gui.avg_rtt"))  # type: ignore[attr-defined]
        self.hosts_input.setPlaceholderText(self.tr_text("gui.hosts.placeholder"))
        self.load_hosts_button.setText(f"[TXT]  {self.tr_text('gui.load_hosts')}")
        self.ping_button.setText(f"▶  {self.tr_text('gui.ping')}")
        self.trace_button.setText(f"⌁  {self.tr_text('gui.traceroute')}")
        self.both_button.setText(f"◈  {self.tr_text('gui.ping_traceroute')}")
        self.cancel_button.setText(f"■  {self.tr_text('gui.cancel')}")
        self.status_label.setText(self.tr_text("gui.ready"))
        self.table.setHorizontalHeaderLabels(
            [
                self.tr_text("gui.operation"),
                self.tr_text("table.host"),
                self.tr_text("gui.hop"),
                self.tr_text("table.ip"),
                self.tr_text("table.rtt"),
                self.tr_text("table.jitter"),
                self.tr_text("table.status"),
                self.tr_text("gui.details"),
            ],
        )
        self.overview_chart.i18n = self.i18n
        self._refresh_interfaces(keep_current=True)

    def _change_language(self, value: str) -> None:
        self.i18n.set_language(value.lower())
        self._apply_language()

    def _refresh_interfaces(self, keep_current: bool = False) -> None:
        current = self.interface_combo.currentData() if keep_current else None
        self.interface_combo.clear()
        self.interface_combo.addItem(self.tr_text("gui.settings.interface.auto"), None)
        for ip in self._local_ipv4_addresses():
            self.interface_combo.addItem(ip, ip)
        if current:
            index = self.interface_combo.findData(current)
            if index >= 0:
                self.interface_combo.setCurrentIndex(index)

    def _local_ipv4_addresses(self) -> list[str]:
        addresses: set[str] = set()
        try:
            hostname = socket.gethostname()
            for item in socket.getaddrinfo(hostname, None, socket.AF_INET):
                ip = item[4][0]
                if not ip.startswith("127."):
                    addresses.add(ip)
        except OSError:
            pass
        return sorted(addresses)

    def _hosts(self) -> list[str]:
        return [line.strip() for line in self.hosts_input.toPlainText().splitlines() if line.strip()]

    def _load_hosts_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            self.tr_text("gui.load_hosts"),
            "",
            self.tr_text("gui.file_filter"),
        )
        if not path:
            return
        hosts = [
            line.strip()
            for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
            if line.strip()
        ]
        self.hosts_input.setPlainText("\n".join(hosts))
        self.total_count = len(hosts)
        self._update_metrics()
        self.status_label.setText(self.tr_text("gui.hosts.loaded", count=len(hosts)))
        self._save_state()

    def _start_scan(self, mode: str) -> None:
        hosts = self._hosts()
        if not hosts:
            return
        self._activate_page(1)
        self.table.setRowCount(0)
        self.rows = []
        self.total_count = len(hosts)
        self.available_count = 0
        self.failed_count = 0
        self.rtt_values = []
        self._update_metrics()
        self.progress.setValue(0)
        self.status_label.setText(self.tr_text("gui.running"))
        self._set_running(True)

        self.thread = QThread(self)
        self.worker = ScanWorker(
            ScanRequest(
                hosts=hosts,
                mode=mode,
                lang=self.i18n.lang,
                parallel=self.parallel_spin.value(),
                timeout=float(self.timeout_spin.value()),
                source=self.interface_combo.currentData(),
            ),
        )
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.result.connect(self._add_result)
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
    def _add_result(self, result: ResultRow) -> None:
        self.rows.append(result)
        row = self.table.rowCount()
        self.table.insertRow(row)
        values = [
            result.operation,
            result.host,
            result.hop,
            result.ip,
            result.rtt_ms,
            result.jitter_ms,
            result.status,
            result.details,
        ]
        for column, value in enumerate(values):
            item = QTableWidgetItem("-" if value is None or value == "" else str(value))
            if result.operation == "Ping":
                item.setForeground(QColor("#5ce1e6"))
            elif result.operation == "Traceroute":
                item.setForeground(QColor("#c7d2fe"))
            if result.error:
                item.setForeground(QColor("#ff9aac"))
            self.table.setItem(row, column, item)
        if result.error:
            self.failed_count += 1
        elif result.operation == "Ping" or result.hop not in {"-", ""}:
            self.available_count += 1
        if result.rtt_ms is not None:
            self.rtt_values.append(result.rtt_ms)
        self._update_metrics()

    @Slot(str)
    def _show_error(self, message: str) -> None:
        QMessageBox.warning(self, self.tr_text("app.title"), message)

    @Slot()
    def _scan_finished(self) -> None:
        self._set_running(False)
        if self.status_label.text() != self.tr_text("gui.cancelled"):
            self.status_label.setText(self.tr_text("gui.completed"))
        self._load_logs()

    def _update_metrics(self) -> None:
        self.targets_value.setText(str(self.total_count))
        self.available_value.setText(str(self.available_count))
        self.failed_value.setText(str(self.failed_count))
        if self.rtt_values:
            avg_rtt = sum(self.rtt_values) / len(self.rtt_values)
            self.avg_rtt_value.setText(f"{avg_rtt:.2f} ms")
        else:
            self.avg_rtt_value.setText("-")
        self.overview_chart.set_rows(self.rows)

    def _load_logs(self) -> None:
        log_path = Path("logs/app.log")
        if log_path.exists():
            self.logs_text.setPlainText(log_path.read_text(encoding="utf-8", errors="replace")[-12000:])
        else:
            self.logs_text.setPlainText(self.tr_text("gui.logs.empty"))

    def _restore_state(self) -> None:
        hosts = self.settings.value("hosts", "", str)
        if hosts:
            self.hosts_input.setPlainText(hosts)
            self.total_count = len(self._hosts())
            self._update_metrics()
        timeout = self.settings.value("timeout", self.timeout_spin.value(), int)
        parallel = self.settings.value("parallel", self.parallel_spin.value(), int)
        self.timeout_spin.setValue(int(timeout))
        self.parallel_spin.setValue(int(parallel))
        source = self.settings.value("source", "", str)
        if source:
            index = self.interface_combo.findData(source)
            if index >= 0:
                self.interface_combo.setCurrentIndex(index)

    def _save_state(self) -> None:
        self.settings.setValue("hosts", self.hosts_input.toPlainText())
        self.settings.setValue("timeout", self.timeout_spin.value())
        self.settings.setValue("parallel", self.parallel_spin.value())
        self.settings.setValue("source", self.interface_combo.currentData() or "")

    def closeEvent(self, event: object) -> None:  # noqa: N802 - Qt API
        self._save_state()
        super().closeEvent(event)

    def _apply_style(self) -> None:
        brand_font = self.app_font_family.replace('"', "")
        self.setStyleSheet(
            f"""
            QWidget#root {{
                background: #090d1a;
                color: #f5f7fb;
                font-family: "Segoe UI";
                font-size: 13px;
            }}
            QFrame#sidebar {{
                background: #121728;
                border-right: 1px solid #252c45;
            }}
            QWidget#content {{
                background: #090d1a;
            }}
            QLabel#logoLabel {{
                color: #ffffff;
                font-family: "{brand_font}";
                font-size: 24px;
                font-weight: 800;
                letter-spacing: 0px;
            }}
            QLabel#logoCaption {{
                color: #5ce1e6;
                font-family: "{brand_font}";
                font-size: 12px;
                font-weight: 800;
            }}
            QPushButton#navButton,
            QPushButton#navButtonActive {{
                text-align: left;
                border-radius: 8px;
                padding: 8px 14px;
                color: #b9c4e2;
                background: transparent;
                border: 1px solid transparent;
            }}
            QPushButton#navButtonActive {{
                background: #242b49;
                color: #ffffff;
                border-left: 3px solid #6c7cff;
            }}
            QLabel#titleLabel {{
                font-family: "{brand_font}";
                font-size: 29px;
                font-weight: 900;
                color: #ffffff;
            }}
            QLabel#sectionTitle {{
                font-size: 20px;
                font-weight: 800;
                color: #ffffff;
            }}
            QLabel#subtitleLabel,
            QLabel#smallLabel,
            QLabel#metricLabel,
            QLabel#statusLabel,
            QLabel#hintLabel {{
                color: #9ea8c3;
            }}
            QFrame#metricCard,
            QFrame#settingsCard,
            QWidget#chartCard {{
                background: #141a2d;
                border: 1px solid #2a3454;
                border-radius: 8px;
            }}
            QLabel#metricIcon {{
                color: #5ce1e6;
                font-size: 25px;
                font-weight: 800;
                min-width: 38px;
            }}
            QLabel#metricValue {{
                color: #ffffff;
                font-size: 26px;
                font-weight: 900;
            }}
            QPlainTextEdit#hostsInput,
            QTextEdit#logsText {{
                background: #11182b;
                border: 1px solid #2a3454;
                border-radius: 8px;
                padding: 12px;
                color: #ffffff;
                selection-background-color: #6c7cff;
            }}
            QPushButton {{
                min-height: 36px;
                border-radius: 8px;
                padding: 8px 14px;
                font-weight: 800;
            }}
            QPushButton#primaryButton {{
                background: #6c7cff;
                color: #ffffff;
                border: 1px solid #8190ff;
            }}
            QPushButton#secondaryButton {{
                background: #202842;
                color: #f5f7fb;
                border: 1px solid #313b60;
            }}
            QPushButton#dangerButton {{
                background: #351b32;
                color: #ffb3c0;
                border: 1px solid #743650;
            }}
            QPushButton:disabled {{
                background: #171d30;
                color: #68728b;
                border: 1px solid #252c45;
            }}
            QComboBox,
            QSpinBox {{
                background: #202842;
                border: 1px solid #313b60;
                border-radius: 8px;
                padding: 7px 10px;
                color: #ffffff;
            }}
            QTableWidget#resultsTable {{
                background: #11182b;
                alternate-background-color: #151d33;
                border: 1px solid #2a3454;
                border-radius: 8px;
                color: #f5f7fb;
                gridline-color: #252c45;
            }}
            QHeaderView::section {{
                background: #202842;
                color: #dfe5f7;
                border: none;
                border-right: 1px solid #313b60;
                padding: 9px;
                font-weight: 800;
            }}
            QProgressBar#scanProgress {{
                background: #141a2d;
                border: 1px solid #2a3454;
                border-radius: 6px;
                height: 11px;
                text-align: center;
                color: transparent;
            }}
            QProgressBar#scanProgress::chunk {{
                border-radius: 6px;
                background: #5ce1e6;
            }}
            """
        )


def main() -> int:
    configure_logging()
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
