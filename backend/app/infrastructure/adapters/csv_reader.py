import csv
import math
import re
from collections.abc import Sequence
from io import StringIO

from app.domain.entities.data_explorer.table import Cell, Column, ColumnType, Table
from app.domain.exceptions.data_explorer import InvalidTableError
from app.domain.interfaces.data_explorer.csv_reader import ICsvReader


def _number(text: str) -> int | float | None:
    value = text.strip()
    if re.fullmatch(r"[+-]?0[0-9]+", value):
        return None
    try:
        if re.fullmatch(r"[+-]?[0-9]+", value):
            return int(value)
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


class CsvReader(ICsvReader):
    def read(self, content: bytes) -> Table:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise InvalidTableError("CSV должен использовать кодировку UTF-8") from exc
        if "\x00" in text:
            raise InvalidTableError("В CSV найден нулевой байт")
        reader = csv.reader(StringIO(text, newline=""), strict=True)
        try:
            names = next(reader, [])
            if (
                not names
                or any(not name.strip() for name in names)
                or len(set(names)) != len(names)
            ):
                raise InvalidTableError(
                    "Ожидался заголовок с уникальными непустыми именами"
                )
            records: list[list[str]] = []
            for row in reader:
                if not row:
                    continue
                if len(row) != len(names):
                    raise InvalidTableError(
                        "Длина строки отличается от числа столбцов",
                        line=reader.line_num,
                    )
                records.append(row)
        except csv.Error as exc:
            raise InvalidTableError(
                "Неверный формат CSV", line=reader.line_num
            ) from exc

        columns = []
        values: list[Sequence[Cell]] = []
        for index, name in enumerate(names):
            cells = [row[index] or None for row in records]
            numbers = [_number(cell) if cell is not None else None for cell in cells]
            numeric = any(cell is not None for cell in cells) and all(
                cell is None or number is not None
                for cell, number in zip(cells, numbers, strict=True)
            )
            columns.append(
                Column(name, ColumnType.NUMBER if numeric else ColumnType.TEXT)
            )
            values.append(numbers if numeric else cells)
        return Table(tuple(columns), tuple(zip(*values, strict=True)))
