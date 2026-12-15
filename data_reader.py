from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import NamedTemporaryFile

HEADER = ("Температура (°C)", "Влажность (%)", "Освещённость (лк)")
TEST_LINES = (
    "22.7,47.8,486",
    "22.8,47.4,512",
    "23.0,46.8,537",
    "23.2,46.5,554",
    "23.1,46.7,531",
    "23.3,46.2,578",
    "23.5,45.9,605",
    "23.4,46.0,583",
    "23.3,46.1,561",
    "23.2,46.3,538",
)


class DataFormatError(ValueError):
    pass


@dataclass(frozen=True)
class Measurement:
    temperature: Decimal
    humidity: Decimal
    light: int

    def csv_row(self) -> tuple[str, str, str]:
        return f"{self.temperature:.1f}", f"{self.humidity:.1f}", str(self.light)


class DemoReader:
    def __init__(self, offset: int = 0):
        self._index = offset % len(TEST_LINES)

    def read_line(self) -> str:
        value = TEST_LINES[self._index]
        self._index = (self._index + 1) % len(TEST_LINES)
        return value


_default_reader = DemoReader()


def get_data(raw: str | None = None) -> Measurement:
    # Для Arduino вместо DemoReader: открыть выбранный COM-порт с тайм-аутом,
    # взять строку port.readline().decode("ascii").strip() и передать её в get_data.
    # Скорость порта должна совпадать с Serial.begin(...) в скетче Arduino.
    line = _default_reader.read_line() if raw is None else raw.strip()
    cells = [part.strip() for part in line.split(",")]
    if len(cells) != 3 or not all(cells):
        raise DataFormatError("Ожидается строка из трёх чисел: температура, влажность, освещённость.")
    try:
        values = tuple(Decimal(cell) for cell in cells)
    except InvalidOperation as exc:
        raise DataFormatError("В строке найдено нечисловое значение.") from exc
    t, h, light = values
    if not all(value.is_finite() for value in values):
        raise DataFormatError("В показаниях недопустимы NaN и бесконечность.")
    if not Decimal("-50") <= t <= Decimal("100"):
        raise DataFormatError("Температура вне диапазона от −50 до 100 °C.")
    if not 0 <= h <= 100:
        raise DataFormatError("Влажность должна быть от 0 до 100 %.")
    if not 0 <= light <= 200_000 or light != light.to_integral_value():
        raise DataFormatError("Освещённость должна быть целым числом от 0 до 200 000 лк.")
    return Measurement(t.quantize(Decimal("0.1")), h.quantize(Decimal("0.1")), int(light))


def load_csv(path: Path) -> list[Measurement]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, None)
        if header is None:
            return []
        if tuple(header) != HEADER:
            raise DataFormatError("В data.csv ожидался заголовок из трёх столбцов.")
        output = []
        for number, row in enumerate(reader, 2):
            if len(row) != 3:
                raise DataFormatError(f"В строке {number} data.csv не три поля.")
            try:
                output.append(get_data(",".join(row)))
            except DataFormatError as exc:
                raise DataFormatError(f"Строка {number} data.csv: {exc}") from exc
        return output


def save_csv(path: Path, rows: list[Measurement]) -> None:
    if path.exists() and not path.is_file():
        raise OSError("По адресу data.csv находится папка.")
    part: Path | None = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8-sig", newline="", dir=path.parent,
            prefix=".microclimate-", suffix=".tmp", delete=False,
        ) as stream:
            part = Path(stream.name)
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(HEADER)
            writer.writerows(row.csv_row() for row in rows)
            stream.flush()
            os.fsync(stream.fileno())
        part.replace(path)
    finally:
        if part is not None and part.exists():
            part.unlink()
