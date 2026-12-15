from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PyQt5 import QtCore, QtGui, QtWidgets

from main_window import MainWindow
from table_window import ASSETS


def csv_location() -> Path:
    origin = sys.executable if getattr(sys, "frozen", False) else __file__
    return Path(origin).resolve().parent / "data.csv"


def create_application() -> QtWidgets.QApplication:
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps)
    app = QtWidgets.QApplication([sys.argv[0]])
    app.setApplicationName("Микроклимат")
    app.setApplicationVersion("1.0")
    app.setStyle("Fusion")
    app.setFont(QtGui.QFont("Segoe UI", 10))
    app.setStyleSheet((ASSETS / "theme.qss").read_text(encoding="utf-8"))
    return app


def main() -> int:
    cli = argparse.ArgumentParser(description="Учебный журнал показаний микроклимата")
    cli.add_argument("--verify", type=Path, help="Запустить воспроизводимую проверку и снять окна в указанную папку")
    settings = cli.parse_args()
    if settings.verify is not None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from verification import run
        return run(create_application(), settings.verify.resolve())
    app = create_application()
    window = MainWindow(csv_location())
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
