from __future__ import annotations

from pathlib import Path

from PyQt5 import QtGui, QtWidgets, uic

from table_window import ASSETS, TableWindow


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, csv_path: Path):
        super().__init__()
        uic.loadUi(str(ASSETS / "main_window.ui"), self)
        self.setWindowIcon(QtGui.QIcon(str(ASSETS / "station.svg")))
        self.brandIcon.setPixmap(QtGui.QIcon(str(ASSETS / "station.svg")).pixmap(38, 38))
        self.csv_path = csv_path
        self.table_window: TableWindow | None = None
        self.openButton.clicked.connect(self.open_table)

    def open_table(self) -> None:
        if self.table_window is None:
            self.table_window = TableWindow(self.csv_path, self)
            self.table_window.returned.connect(self.return_to_main)
        position = self.frameGeometry().center()
        self.table_window.move(position - self.table_window.rect().center())
        self.hide()
        self.table_window.show()
        self.table_window.captureButton.setFocus()

    def return_to_main(self) -> None:
        self.show()
        self.openButton.setFocus()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        if self.table_window is None or not self.table_window.dirty:
            event.accept()
            return
        box = QtWidgets.QMessageBox(self)
        box.setWindowTitle("Остались несохранённые строки")
        box.setText("Сохранить журнал перед выходом?")
        write = box.addButton("Сохранить", QtWidgets.QMessageBox.AcceptRole)
        if not self.table_window.saveButton.isEnabled():
            write.setEnabled(False)
        skip = box.addButton("Выйти без сохранения", QtWidgets.QMessageBox.DestructiveRole)
        keep = box.addButton("Остаться", QtWidgets.QMessageBox.RejectRole)
        box.setDefaultButton(keep)
        box.exec_()
        chosen = box.clickedButton()
        if chosen == skip or chosen == write and self.table_window.save_rows():
            event.accept()
        else:
            event.ignore()
            if chosen == write:
                self.open_table()
