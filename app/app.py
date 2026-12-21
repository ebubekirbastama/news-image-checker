"""News Image Checker — native desktop interface."""
from __future__ import annotations

import asyncio
import logging
import os
import sys
import threading
from pathlib import Path
from urllib.parse import urlsplit

import soupsieve
from PySide6.QtCore import (
    QAbstractTableModel, QModelIndex, QSortFilterProxyModel, QSettings,
    Qt, QThread, QUrl, Signal,
)
from PySide6.QtGui import QColor, QDesktopServices, QFont, QPalette
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QProgressBar, QPushButton, QSpinBox, QTableView, QTextEdit, QVBoxLayout,
    QWidget, QAbstractItemView, QDialog, QMenu,
)

from scanner import COLUMNS, FILTERS, STATUSES, Settings, matches_filter, scan
from exports import export_rows

APP_NAME = "News Image Checker"

STYLE = """
QWidget { font-family: "Segoe UI", "Arial"; font-size: 13px; color: #17273d; }
QMainWindow, QWidget#content { background: #f3f6fa; }
QFrame#header { background: #12253e; }
QLabel#heading { color: #ffffff; font-size: 24px; font-weight: 700; }
QLabel#headingSub { color: #b8c7d8; font-size: 13px; }
QFrame#sidebar { background: #ffffff; border: 1px solid #e0e6ef; border-radius: 12px; }
QLabel#sectionTitle { font-size: 17px; font-weight: 700; }
QLabel#fieldLabel { color: #35465d; font-size: 12px; font-weight: 600; }
QLabel#muted { color: #63748a; font-size: 12px; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
  background: #ffffff; border: 1px solid #cfd9e8; border-radius: 7px;
  padding: 6px 9px; min-height: 19px; selection-background-color: #2463d4;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
  border: 1px solid #2463d4;
}
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
  background: #f0f3f7; color: #78879a;
}
QPushButton {
  background: #ffffff; border: 1px solid #cfd9e8;
  border-radius: 7px; padding: 10px 13px; font-weight: 600;
}
QPushButton:hover { background: #e9eff8; border-color: #91a9cc; }
QPushButton:disabled { color: #a2adbb; background: #f5f7fa; border-color: #e2e7ee; }
QPushButton#primary { background: #245ec9; color: #ffffff; border: 1px solid #245ec9; }
QPushButton#primary:hover { background: #1b50b3; }
QPushButton#primary:disabled { background: #a9b9d6; border-color: #a9b9d6; color: #ffffff; }
QPushButton#stop { color: #ae3039; }
QPushButton#stop:disabled { color: #a2adbb; }
QFrame#metric { background: #ffffff; border: 1px solid #e0e6ef; border-radius: 11px; }
QLabel#metricName { font-size: 12px; color: #63748a; font-weight: 600; }
QLabel#metricValue { font-size: 29px; font-weight: 700; }
QFrame#panel { background: #ffffff; border: 1px solid #e0e6ef; border-radius: 12px; }
QProgressBar { border: none; border-radius: 5px; background: #e5ebf4; height: 10px; }
QProgressBar::chunk { border-radius: 5px; background: #2463d4; }
QTableView {
  background: #ffffff; alternate-background-color: #f6f8fb; border: none;
  gridline-color: #edf0f4; selection-background-color: #dce9ff;
  selection-color: #14294b;
}
QHeaderView::section {
  background: #edf2f8; color: #344962; font-weight: 600; border: none;
  border-bottom: 1px solid #dce4ef; padding: 10px 7px;
}
QTableView::item { padding: 5px 6px; border-bottom: 1px solid #edf0f4; }
QDialog, QMessageBox { background: #ffffff; }
QTextEdit { border: 1px solid #dce4ef; background: #f6f8fb; border-radius: 6px; padding: 6px; }
"""


def label(text: str, obj: str = "") -> QLabel:
    result = QLabel(text)
    result.setTextFormat(Qt.TextFormat.PlainText)
    if obj:
        result.setObjectName(obj)
    return result


class ScanThread(QThread):
    total_found = Signal(int)
    rows_ready = Signal(object)
    warning = Signal(str)
    outcome = Signal(str, str)

    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self._lock = threading.Lock()
        self._stop_requested = False
        self._loop = None
        self._task = None

    def stop(self):
        with self._lock:
            self._stop_requested = True
            if self._loop is not None and self._task is not None:
                self._loop.call_soon_threadsafe(self._task.cancel)

    def run(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        task = loop.create_task(scan(
            self.settings, self.total_found.emit, self.rows_ready.emit, self.warning.emit
        ))
        with self._lock:
            self._loop, self._task = loop, task
            if self._stop_requested:
                task.cancel()
        try:
            count = loop.run_until_complete(task)
            self.outcome.emit("complete" if count else "empty", "")
        except asyncio.CancelledError:
            self.outcome.emit("cancelled", "")
        except Exception as exc:
            logging.exception("Scan error")
            self.outcome.emit("error", str(exc) or type(exc).__name__)
        finally:
            with self._lock:
                self._loop, self._task = None, None
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.close()


class ExportThread(QThread):
    result = Signal(str, str)

    def __init__(self, path, rows, kind, parent=None):
        super().__init__(parent)
        self.path, self.rows, self.kind = path, rows, kind

    def run(self):
        target = Path(self.path)
        temporary = target.with_name(target.stem + ".part" + target.suffix)
        try:
            export_rows(str(temporary), self.rows, self.kind)
            os.replace(temporary, target)
            self.result.emit(str(target), "")
        except Exception as exc:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            self.result.emit(str(target), str(exc) or type(exc).__name__)


class RowsModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows: list[dict] = []

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(COLUMNS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return COLUMNS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        row = self.rows[index.row()]
        value = row[COLUMNS[index.column()]]
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            return value
        if role == Qt.ItemDataRole.ForegroundRole:
            if index.column() in (0, 2) and value:
                return QColor("#1c57bd")
            if index.column() == 3:
                colors = {
                    "Valid": "#14804a", "Missing image": "#ad3038",
                    "Broken image": "#ad3038", "Unverified": "#946000",
                }
                return QColor(colors.get(value, "#17273d"))
        if role == Qt.ItemDataRole.FontRole and (index.column() == 3 or (index.column() in (0, 2) and value)):
            font = QFont("Segoe UI", 10)
            font.setBold(index.column() == 3)
            font.setUnderline(index.column() in (0, 2))
            return font
        return None

    def clear(self):
        self.beginResetModel()
        self.rows.clear()
        self.endResetModel()

    def append(self, rows):
        if not rows:
            return
        start = len(self.rows)
        self.beginInsertRows(QModelIndex(), start, start + len(rows) - 1)
        self.rows.extend(rows)
        self.endInsertRows()


class ResultsProxy(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.mode = FILTERS[0]
        self.setDynamicSortFilter(True)

    def set_mode(self, mode):
        self.mode = mode
        # Use the stable Qt 6 API (compatible with PySide6 6.7+).
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row, source_parent):
        return matches_filter(self.sourceModel().rows[source_row]["Status"], self.mode)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1380, 850)
        self.setMinimumSize(1100, 700)
        self.settings_store = QSettings("ebubekirbastama", "NewsImageChecker")
        self.scan_thread = None
        self.export_thread = None
        self.total = 0
        self.counts = dict.fromkeys(STATUSES, 0)
        self.warnings = []
        self.closing = False
        self.model = RowsModel(self)
        self.proxy = ResultsProxy(self)
        self.proxy.setSourceModel(self.model)
        self._build()
        self._refresh()

    def _build(self):
        root = QWidget(objectName="content")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        header = QFrame(objectName="header")
        header_box = QVBoxLayout(header)
        header_box.setContentsMargins(25, 13, 25, 13)
        header_box.setSpacing(4)
        header_box.addWidget(label(APP_NAME, "heading"))
        header_box.addWidget(label("Audit featured images across your website using its sitemap.", "headingSub"))
        outer.addWidget(header)

        body = QHBoxLayout()
        body.setContentsMargins(20, 20, 20, 20)
        body.setSpacing(16)
        outer.addLayout(body, 1)
        sidebar = QFrame(objectName="sidebar")
        sidebar.setFixedWidth(306)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(17, 15, 17, 15)
        side.setSpacing(5)
        side.addWidget(label("Scan settings", "sectionTitle"))
        side.addSpacing(5)
        defaults = Settings()
        self.sitemap = QLineEdit(self.settings_store.value("sitemap", defaults.sitemap, type=str))
        self.sitemap.setPlaceholderText("https://example.com/sitemap.xml")
        self.sitemap.setToolTip("Sitemap or sitemap index URL")
        self.workers = QSpinBox()
        self.workers.setRange(1, 50)
        self.workers.setValue(self.settings_store.value("workers", defaults.workers, type=int))
        self.delay = QDoubleSpinBox()
        self.delay.setRange(0, 60)
        self.delay.setDecimals(1)
        self.delay.setSingleStep(0.1)
        self.delay.setValue(self.settings_store.value("delay", defaults.delay, type=float))
        self.delay.setSuffix(" sec")
        self.timeout = QSpinBox()
        self.timeout.setRange(5, 90)
        self.timeout.setSuffix(" sec")
        self.timeout.setValue(self.settings_store.value("timeout", defaults.timeout, type=int))
        self.limit = QSpinBox()
        self.limit.setRange(0, 1000000)
        self.limit.setSpecialValueText("Unlimited (0)")
        self.limit.setValue(self.settings_store.value("limit", defaults.limit, type=int))
        self.selector = QLineEdit(self.settings_store.value("selector", defaults.selector, type=str))
        self.selector.setPlaceholderText("Auto-detect (optional)")
        self.selector.setToolTip("Leave blank for automatic image detection, or enter a CSS selector such as .post-image img")
        self.fields = [self.sitemap, self.workers, self.delay, self.timeout, self.limit, self.selector]
        for name, widget in zip((
            "Sitemap URL", "Concurrent workers (1–50)",
            "Request delay per worker", "Request timeout",
            "Maximum pages", "Image selector (optional)",
        ), self.fields):
            field = label(name, "fieldLabel")
            field.setBuddy(widget)
            side.addWidget(field)
            side.addWidget(widget)
            side.addSpacing(2)
        side.addSpacing(2)
        self.start_button = QPushButton("Start scan", objectName="primary")
        self.stop_button = QPushButton("Stop scan", objectName="stop")
        self.start_button.clicked.connect(self.start_scan)
        self.stop_button.clicked.connect(self.stop_scan)
        self.stop_button.setEnabled(False)
        side.addWidget(self.start_button)
        side.addWidget(self.stop_button)
        side.addStretch(1)
        self.warn_button = QPushButton("Sitemap warnings (0)")
        self.warn_button.clicked.connect(self.show_warnings)
        self.warn_button.setEnabled(False)
        side.addWidget(self.warn_button)
        body.addWidget(sidebar)

        right = QVBoxLayout()
        right.setSpacing(14)
        body.addLayout(right, 1)

        stats = QHBoxLayout()
        stats.setSpacing(10)
        self.metrics = []
        for name, color in [
            ("Scanned", "#1a304c"), ("Valid", "#13804a"),
            ("Missing / broken", "#ad3038"), ("Unverified", "#946000"),
        ]:
            frame = QFrame(objectName="metric")
            box = QVBoxLayout(frame)
            box.setContentsMargins(14, 12, 14, 12)
            box.setSpacing(6)
            box.addWidget(label(name, "metricName"))
            number = label("0", "metricValue")
            number.setStyleSheet(f"color: {color};")
            box.addWidget(number)
            self.metrics.append(number)
            stats.addWidget(frame, 1)
        right.addLayout(stats)

        progress_panel = QFrame(objectName="panel")
        p = QVBoxLayout(progress_panel)
        p.setContentsMargins(16, 13, 16, 14)
        p.setSpacing(10)
        status_row = QHBoxLayout()
        self.status_label = label("Ready to scan", "fieldLabel")
        self.progress_label = label("0 / 0 pages", "muted")
        status_row.addWidget(self.status_label, 1)
        status_row.addWidget(self.progress_label)
        p.addLayout(status_row)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        p.addWidget(self.progress)
        right.addWidget(progress_panel)

        panel = QFrame(objectName="panel")
        pan = QVBoxLayout(panel)
        pan.setContentsMargins(14, 13, 14, 12)
        pan.setSpacing(11)
        toolbar = QHBoxLayout()
        toolbar.addWidget(label("Scan results", "sectionTitle"))
        toolbar.addStretch(1)
        toolbar.addWidget(label("Filter", "fieldLabel"))
        self.filter_box = QComboBox()
        self.filter_box.addItems(FILTERS)
        self.filter_box.setMinimumWidth(175)
        self.filter_box.currentTextChanged.connect(self._filter_changed)
        toolbar.addWidget(self.filter_box)
        pan.addLayout(toolbar)

        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(-1, Qt.SortOrder.AscendingOrder)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setWordWrap(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(38)
        h = self.table.horizontalHeader()
        h.setStretchLastSection(True)
        h.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for i, width in enumerate([202, 190, 182, 130, 230]):
            h.resizeSection(i, width)
        self.table.doubleClicked.connect(self._open_cell)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._table_menu)
        pan.addWidget(self.table, 1)

        footer = QHBoxLayout()
        self.visible_label = label("0 results  •  Double-click to open a URL", "muted")
        footer.addWidget(self.visible_label, 1)
        self.csv_button = QPushButton("Export CSV")
        self.excel_button = QPushButton("Export Excel")
        self.csv_button.clicked.connect(lambda: self.save_results("CSV"))
        self.excel_button.clicked.connect(lambda: self.save_results("Excel"))
        footer.addWidget(self.csv_button)
        footer.addWidget(self.excel_button)
        pan.addLayout(footer)
        right.addWidget(panel, 1)

    def start_scan(self):
        url = self.sitemap.text().strip()
        try:
            parts = urlsplit(url)
            if parts.scheme not in ("https", "http") or not parts.netloc or not parts.hostname:
                raise ValueError()
        except ValueError:
            QMessageBox.warning(self, "Invalid URL", "Enter a valid sitemap URL starting with http:// or https://.")
            self.sitemap.setFocus()
            return
        selector = self.selector.text().strip()
        try:
            if selector:
                soupsieve.compile(selector)
        except Exception as exc:
            QMessageBox.warning(self, "Invalid CSS selector", str(exc))
            self.selector.setFocus()
            return
        config = Settings(url, self.workers.value(), self.delay.value(), self.timeout.value(), self.limit.value(), selector)
        for key, value in vars(config).items():
            self.settings_store.setValue(key, value)
        self.settings_store.sync()
        self.model.clear()
        self.counts = dict.fromkeys(STATUSES, 0)
        self.total = 0
        self.warnings.clear()
        self.warn_button.setText("Sitemap warnings (0)")
        self.warn_button.setEnabled(False)
        self._refresh()
        self.progress.setRange(0, 0)
        self.progress_label.setText("Loading URLs…")
        self.status_label.setText("Reading sitemap and nested sitemaps")
        self._set_running(True)
        thread = ScanThread(config, self)
        self.scan_thread = thread
        thread.total_found.connect(self._total_found)
        thread.rows_ready.connect(self._rows_ready)
        thread.warning.connect(self._warning)
        thread.outcome.connect(self._outcome)
        thread.finished.connect(self._scan_finished)
        thread.start()

    def stop_scan(self):
        if self.scan_thread is not None:
            self.stop_button.setEnabled(False)
            self.status_label.setText("Stopping scan…")
            self.scan_thread.stop()

    def _set_running(self, running):
        for item in self.fields:
            item.setEnabled(not running)
        self.start_button.setEnabled(not running)
        self.stop_button.setEnabled(running)

    def _total_found(self, total):
        self.total = total
        self.progress.setRange(0, max(total, 1))
        if self.stop_button.isEnabled():
            self.status_label.setText("Scanning pages" if total else "No page URLs found in the sitemap")
        self._refresh()

    def _rows_ready(self, rows):
        self.model.append(rows)
        for row in rows:
            self.counts[row["Status"]] += 1
        self._refresh()

    def _warning(self, message):
        self.warnings.append(message)
        self.warn_button.setText(f"Sitemap warnings ({len(self.warnings)})")
        self.warn_button.setEnabled(True)

    def show_warnings(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Sitemap warnings")
        dialog.resize(720, 350)
        layout = QVBoxLayout(dialog)
        layout.addWidget(label("Issues encountered while reading sitemaps"))
        details = QTextEdit()
        details.setReadOnly(True)
        details.setPlainText("\n\n".join(self.warnings))
        layout.addWidget(details, 1)
        close = QPushButton("Close")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.exec()

    def _outcome(self, outcome, error):
        self.progress.setRange(0, max(self.total, 1))
        self._refresh()
        if outcome == "complete":
            state = "Scan completed"
        elif outcome == "empty":
            state = "No page URLs found in the sitemap"
        elif outcome == "cancelled":
            state = "Scan stopped · completed results kept"
        else:
            state = "An error occurred during the scan"
            if not self.closing:
                QMessageBox.critical(self, "Scan error", error)
        if self.warnings:
            state += f" · {len(self.warnings)} sitemap warning(s)"
        self.status_label.setText(state)

    def _scan_finished(self):
        thread = self.scan_thread
        self.scan_thread = None
        thread.deleteLater()
        self._set_running(False)
        if self.closing and self.export_thread is None:
            self.close()

    def _filter_changed(self, mode):
        self.proxy.set_mode(mode)
        self._refresh()

    @staticmethod
    def _number(value):
        return f"{value:,}"

    def _refresh(self):
        n = len(self.model.rows)
        values = [n, self.counts["Valid"], self.counts["Missing image"] + self.counts["Broken image"],
                  self.counts["Unverified"]]
        for widget, value in zip(self.metrics, values):
            widget.setText(self._number(value))
        if self.progress.maximum() != 0:
            self.progress.setValue(n)
            self.progress_label.setText(f"{self._number(n)} / {self._number(self.total)} pages")
        visible = self.proxy.rowCount()
        self.visible_label.setText(f"{self._number(visible)} results  •  Double-click to open a URL")
        available = bool(visible) and self.export_thread is None
        self.csv_button.setEnabled(available)
        self.excel_button.setEnabled(available)

    @staticmethod
    def _open_url(value):
        url = QUrl(value)
        if url.isValid() and url.scheme() in ("http", "https"):
            QDesktopServices.openUrl(url)

    def _open_cell(self, index):
        if index.isValid() and index.column() in (0, 2):
            self._open_url(index.data())

    def _table_menu(self, point):
        index = self.table.indexAt(point)
        if not index.isValid():
            return
        row = self.model.rows[self.proxy.mapToSource(index).row()]
        menu = QMenu(self)
        news = menu.addAction("Open article URL")
        img = menu.addAction("Open image URL")
        img.setEnabled(bool(row["Image URL"]))
        copy = menu.addAction("Copy cell")
        news_copy = menu.addAction("Copy article URL")
        img_copy = menu.addAction("Copy image URL")
        img_copy.setEnabled(bool(row["Image URL"]))
        choice = menu.exec(self.table.viewport().mapToGlobal(point))
        if choice == news:
            self._open_url(row["Article URL"])
        elif choice == img:
            self._open_url(row["Image URL"])
        elif choice == copy:
            QApplication.clipboard().setText(str(index.data()))
        elif choice == news_copy:
            QApplication.clipboard().setText(row["Article URL"])
        elif choice == img_copy:
            QApplication.clipboard().setText(row["Image URL"])

    def save_results(self, kind):
        ext = ".csv" if kind == "CSV" else ".xlsx"
        path, _ = QFileDialog.getSaveFileName(
            self, f"Export {kind}", "image_audit_results" + ext,
            "CSV (*.csv)" if kind == "CSV" else "Excel (*.xlsx)",
        )
        if not path:
            return
        if not path.lower().endswith(ext):
            path += ext
        rows = [self.model.rows[self.proxy.mapToSource(self.proxy.index(i, 0)).row()]
                for i in range(self.proxy.rowCount())]
        self.export_thread = ExportThread(path, rows, kind, self)
        self.export_thread.result.connect(self._export_result)
        self.export_thread.finished.connect(self._export_finished)
        self._refresh()
        self.export_thread.start()

    def _export_result(self, path, error):
        if not self.closing:
            if error:
                QMessageBox.critical(self, "Export error", error)
            else:
                QMessageBox.information(self, "File saved", f"Results saved to:\n{path}")

    def _export_finished(self):
        thread = self.export_thread
        self.export_thread = None
        thread.deleteLater()
        self._refresh()
        if self.closing and self.scan_thread is None:
            self.close()

    def closeEvent(self, event):
        if self.scan_thread is not None or self.export_thread is not None:
            if not self.closing:
                answer = QMessageBox.question(
                    self, "Exit", "The current scan will stop. Any active export will finish. Exit?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    event.ignore()
                    return
                self.closing = True
                self.stop_scan()
                self.setEnabled(False)
            event.ignore()
        else:
            event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("ebubekirbastama")
    app.setStyle("Fusion")
    palette = app.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#f3f6fa"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#17273d"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#17273d"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#17273d"))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
