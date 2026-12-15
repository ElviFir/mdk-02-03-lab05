from __future__ import annotations

import csv
import json
import shutil
import sys
import traceback
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from PyQt5 import QtCore, QtTest

import data_reader
from main_window import MainWindow
from table_window import TableWindow


def check(condition, name: str, checked: list[str]):
    if not condition:
        raise AssertionError(name)
    checked.append(name)


def screenshot(window, path: Path):
    window.repaint()
    QtCore.QCoreApplication.processEvents()
    pixmap = window.grab()
    if pixmap.isNull() or pixmap.width() < 780 or pixmap.height() < 550:
        raise AssertionError(f"Пустой или неполный снимок: {path.name}")
    if not pixmap.save(str(path), "PNG"):
        raise OSError(f"Не удалось сохранить снимок: {path}")


def run(app, output: Path) -> int:
    output.mkdir(parents=True, exist_ok=True)
    tested: list[str] = []
    windows = []
    try:
        check(data_reader.get_data("23,85,800").csv_row() == ("23.0", "85.0", "800"),
              "Пример методички 23,85,800 разбирается как три числа.", tested)
        for bad in ("22,46", "NaN,40,300", "20,101,300", "20,50,12.5", "20,50,inf", "20,,400"):
            try:
                data_reader.get_data(bad)
            except data_reader.DataFormatError:
                continue
            raise AssertionError(f"Не отклонено: {bad}")
        tested.append("Отклонены шесть неверных строк: формат, NaN, бесконечность и диапазоны.")

        with TemporaryDirectory(prefix="isolated-", dir=output) as temporary:
            work = Path(temporary)
            path = work / "data.csv"
            main = MainWindow(path)
            windows.append(main)
            main.show()
            app.processEvents()
            check(main.isVisible() and main.openButton.isEnabled(), "Открывается главное окно с активной кнопкой.", tested)
            screenshot(main, output / "01-main.png")
            QtTest.QTest.mouseClick(main.openButton, QtCore.Qt.LeftButton)
            app.processEvents()
            table = main.table_window
            windows.append(table)
            check(table is not None and table.isVisible() and not main.isVisible(),
                  "Кнопка главного окна открывает отдельное окно с таблицей.", tested)
            check(table.measureTable.columnCount() == 3 and table.measureTable.rowCount() == 0
                  and not table.saveButton.isEnabled(),
                  "В пустом журнале три столбца, кнопка «Сохранить» отключена.", tested)
            for i in range(8):
                QtTest.QTest.mouseClick(table.captureButton, QtCore.Qt.LeftButton)
                app.processEvents()
                if table.measureTable.rowCount() != i + 1:
                    raise AssertionError("Один клик не соответствует одной новой строке.")
            tested.append("Восемь нажатий «Считать данные» создали ровно восемь новых строк.")
            expected = [data_reader.get_data(raw).csv_row() for raw in data_reader.TEST_LINES[:8]]
            actual = [
                tuple(table.measureTable.item(row, col).text().replace(",", ".") for col in range(3))
                for row in range(table.measureTable.rowCount())
            ]
            check(actual == expected and not path.exists(), "Значения таблицы совпали с источником; CSV ещё не создавался.", tested)
            check(table.dirty and table.saveButton.isEnabled(), "Несохранённые строки видны, кнопка сохранения активна.", tested)
            screenshot(table, output / "02-table.png")

            QtTest.QTest.mouseClick(table.backButton, QtCore.Qt.LeftButton)
            app.processEvents()
            check(main.isVisible() and not table.isVisible(), "«К главному окну» возвращает к главной форме.", tested)
            QtTest.QTest.mouseClick(main.openButton, QtCore.Qt.LeftButton)
            app.processEvents()
            check(main.table_window is table and table.measureTable.rowCount() == 8,
                  "Переход между окнами сохраняет несохранённые строки до конца сессии.", tested)
            QtTest.QTest.mouseClick(table.saveButton, QtCore.Qt.LeftButton)
            app.processEvents()
            check(path.is_file() and not table.dirty and not table.saveButton.isEnabled(),
                  "Кнопка «Сохранить» создала data.csv и зафиксировала состояние журнала.", tested)
            with path.open(encoding="utf-8-sig", newline="") as stream:
                raw = list(csv.reader(stream))
            check(len(raw) == 9 and tuple(raw[0]) == data_reader.HEADER
                  and [tuple(row) for row in raw[1:]] == expected,
                  "CSV: заголовок из 3 полей и 8 точных записей.", tested)
            original = path.read_bytes()
            check(table.save_rows() and original == path.read_bytes(), "Повторное сохранение не добавляет дубликаты.", tested)
            screenshot(table, output / "03-saved.png")
            shutil.copyfile(path, output / "data.csv")

            reopened = TableWindow(path)
            windows.append(reopened)
            check(reopened.measureTable.rowCount() == 8 and not reopened.dirty,
                  "Новый экземпляр приложения считывает прежние 8 строк.", tested)
            reopened._read_line = lambda: "20,122,460"
            check(not reopened.capture_row() and reopened.measureTable.rowCount() == 8
                  and reopened.feedbackLabel.property("state") == "error",
                  "Неверная влажность показала ошибку без лишней строки.", tested)
            broken = work / "damaged.csv"
            broken.write_text("invalid\n1,2,3\n", encoding="utf-8")
            faulty = TableWindow(broken)
            windows.append(faulty)
            faulty.capture_row()
            check(not faulty.saveButton.isEnabled() and not faulty.save_rows()
                  and broken.read_text(encoding="utf-8") == "invalid\n1,2,3\n",
                  "CSV с чужим заголовком не перезаписывается.", tested)
            check(not list(work.glob(".microclimate-*.tmp")), "После сохранения нет незакрытых временных CSV.", tested)

            result = {
                "entry": "Windows .exe" if getattr(sys, "frozen", False) else "main.py",
                "qt_platform": app.platformName(),
                "qt_version": QtCore.QT_VERSION_STR,
                "pyqt_version": QtCore.PYQT_VERSION_STR,
                "python": sys.version.split()[0],
                "rows": len(raw) - 1,
                "fields": list(data_reader.HEADER),
                "checks": tested,
                "csv_sha256": sha256(original).hexdigest(),
                "result": "passed",
            }
            verification = json.dumps(result, ensure_ascii=False, indent=2)
            (output / "verification.json").write_text(verification + "\n", encoding="utf-8")
            if sys.stdout is not None:
                print(verification)
            return 0
    except Exception:
        (output / "verification_error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        if sys.stderr is not None:
            traceback.print_exc()
        return 1
    finally:
        for window in reversed(windows):
            if window is not None:
                window.hide()
        app.processEvents()
