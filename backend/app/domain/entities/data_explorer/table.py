from dataclasses import dataclass
from enum import StrEnum
from math import isfinite

from app.domain.exceptions.data_explorer import InvalidTableError, InvalidViewError


class ColumnType(StrEnum):
    NUMBER = "number"
    TEXT = "text"


type Cell = str | int | float | None
type Row = tuple[Cell, ...]


def is_number(value: object) -> bool:
    return type(value) is int or (type(value) is float and isfinite(value))


@dataclass(frozen=True)
class Column:
    name: str
    kind: ColumnType


@dataclass(frozen=True)
class Table:
    columns: tuple[Column, ...]
    rows: tuple[Row, ...]

    def __post_init__(self) -> None:
        names = {column.name for column in self.columns}
        if (
            not names
            or len(names) != len(self.columns)
            or any(not name.strip() for name in names)
        ):
            raise InvalidTableError("Таблице нужны уникальные непустые имена столбцов")
        for row in self.rows:
            if len(row) != len(self.columns):
                raise InvalidTableError("Длина строки отличается от числа столбцов")
            for column, value in zip(self.columns, row, strict=True):
                if value is None:
                    continue
                valid = (
                    is_number(value)
                    if column.kind == ColumnType.NUMBER
                    else isinstance(value, str)
                )
                if not valid:
                    raise InvalidTableError(
                        "Тип ячейки не совпадает с типом столбца", column=column.name
                    )

    def column_index(self, name: str, kind: ColumnType | None = None) -> int:
        for index, column in enumerate(self.columns):
            if column.name == name:
                if kind is not None and column.kind != kind:
                    raise InvalidViewError("Неподходящий тип столбца", column=name)
                return index
        raise InvalidViewError("Столбец не найден", column=name)

    def text_options(self, name: str) -> tuple[str, ...]:
        index = self.column_index(name, ColumnType.TEXT)
        return tuple(
            dict.fromkeys(
                value for row in self.rows if isinstance(value := row[index], str)
            )
        )

    def number_bounds(self, name: str) -> tuple[int | float, int | float] | None:
        index = self.column_index(name, ColumnType.NUMBER)
        values = [
            value for row in self.rows if isinstance(value := row[index], (int, float))
        ]
        return (min(values), max(values)) if values else None
