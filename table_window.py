from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Callable

from PyQt5 import QtCore, QtGui, QtWidgets, uic

import data_reader

ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


class TableWindow(QtWidgets.QMainWindow):
    returned = QtCore.pyqtSignal()

    def __init__(
        self, csv_path: Path, parent=None, read_line: Callable[[], str] | None = None,
    ):
        super().__init__(parent, QtCore.Qt.Window)
        uic.loadUi(str(ASSETS / "table_window.ui"), self)
        self.csv_path = csv_path
        self.setWindowIcon(QtGui.QIcon(str(ASSETS / "station.svg")))
        self._file_problem = False
        self.rows: list[data_reader.Measurement] = []
        try:
            self.rows = data_reader.load_csv(csv_path)
        except (OSError, UnicodeError, csv.Error, data_reader.DataFormatError) as exc:
            self._file_problem = True
            self._status(f"Файл не загружен. Сохранение отключено. {exc}", "error")
        self.saved_count = len(self.rows)
        self._read_line = read_line or data_reader.DemoReader(len(self.rows)).read_line

        self.measureTable.setHorizontalHeaderLabels(
            ["Температура, °C", "Влажность, %", "Освещённость, лк"]
        )
        self.measureTable.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.measureTable.horizontalHeader().setMinimumHeight(40)
        self.measureTable.verticalHeader().setDefaultSectionSize(34)
        self.measureTable.verticalHeader().setDefaultAlignment(QtCore.Qt.AlignCenter)
        self.measureTable.verticalHeader().setMinimumWidth(44)
        self.measureTable.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.measureTable.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.measureTable.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.measureTable.setAlternatingRowColors(True)
        self.measureTable.setShowGrid(False)
        mono = QtGui.QFont("Consolas")
        if not QtGui.QFontInfo(mono).exactMatch():
            mono = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.FixedFont)
        mono.setPointSize(10)
        self.measureTable.setFont(mono)
        self.csvPathLabel.setToolTip(str(csv_path))

        self.captureButton.clicked.connect(self.capture_row)
        self.saveButton.clicked.connect(self.save_rows)
        self.backButton.clicked.connect(self.close)
        self.captureButton.setToolTip("Считать одну тестовую строку (Ctrl+D)")
        self.saveButton.setToolTip("Сохранить журнал в data.csv (Ctrl+S)")
        self.backButton.setToolTip("Вернуться (Esc). Несохранённые строки останутся в этой сессии.")
        self.captureButton.setShortcut(QtGui.QKeySequence("Ctrl+D"))
        self.saveButton.setShortcut(QtGui.QKeySequence.Save)
        self.backButton.setShortcut(QtGui.QKeySequence("Esc"))
        self.setTabOrder(self.backButton, self.captureButton)
        self.setTabOrder(self.captureButton, self.saveButton)
        self.setTabOrder(self.saveButton, self.measureTable)

        for sample in self.rows:
            self._append_visible(sample)
        if not self._file_problem:
            if self.rows:
                self._status(f"Из data.csv загружено строк: {len(self.rows)}.", "normal")
            else:
                self._status("Журнал пуст. Нажмите «Считать данные», чтобы добавить первую строку.", "normal")
        self._refresh()

    @property
    def dirty(self) -> bool:
        return len(self.rows) != self.saved_count

    def _status(self, message: str, kind: str) -> None:
        self.feedbackLabel.setProperty("state", kind)
        self.feedbackLabel.style().unpolish(self.feedbackLabel)
        self.feedbackLabel.style().polish(self.feedbackLabel)
        self.feedbackLabel.setText(message)

    def _refresh(self) -> None:
        self.countLabel.setText(str(len(self.rows)))
        self.savedLabel.setText(f"Сохранено • {self.saved_count}")
        unsaved = len(self.rows) - self.saved_count
        self.pendingLabel.setText(f"Не сохранено • {unsaved}")
        self.saveButton.setEnabled(self.dirty and not self._file_problem)
        if self.rows:
            t, h, light = self.rows[-1].csv_row()
            for label, value in ((self.tempValue, t), (self.humidityValue, h), (self.lightValue, light)):
                label.setText(value.replace(".", ","))

    def _append_visible(self, sample: data_reader.Measurement) -> None:
        pos = self.measureTable.rowCount()
        self.measureTable.insertRow(pos)
        self.measureTable.setVerticalHeaderItem(pos, QtWidgets.QTableWidgetItem(f"{pos + 1:02d}"))
        for column, value in enumerate(sample.csv_row()):
            item = QtWidgets.QTableWidgetItem(value.replace(".", ","))
            item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            self.measureTable.setItem(pos, column, item)

    def capture_row(self) -> bool:
        try:
            sample = data_reader.get_data(self._read_line())
        except (data_reader.DataFormatError, OSError) as exc:
            self._status(f"Строка не добавлена. {exc}", "error")
            return False
        self.rows.append(sample)
        self._append_visible(sample)
        self.measureTable.scrollToBottom()
        self._refresh()
        if self._file_problem:
            self._status(f"Строка {len(self.rows)} добавлена. Исправьте существующий data.csv для сохранения.", "error")
        else:
            self._status(f"Строка {len(self.rows)} добавлена. Чтобы записать её в CSV, нажмите «Сохранить».", "normal")
        return True

    def save_rows(self) -> bool:
        if not self.dirty:
            return True
        if self._file_problem:
            self._status("Исходный data.csv не читается. Файл не перезаписан.", "error")
            return False
        try:
            data_reader.save_csv(self.csv_path, self.rows)
        except OSError as exc:
            self._status(f"Не удалось сохранить data.csv. Строки остались в журнале. {exc.strerror or exc}", "error")
            return False
        self.saved_count = len(self.rows)
        self._refresh()
        self._status(f"Сохранено в data.csv. Строк: {self.saved_count}.", "success")
        return True

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        event.ignore()
        self.hide()
        self.returned.emit()
