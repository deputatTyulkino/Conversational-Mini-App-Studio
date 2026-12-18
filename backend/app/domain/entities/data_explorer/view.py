from dataclasses import dataclass

from app.domain.entities.data_explorer.table import (
    Cell,
    ColumnType,
    Row,
    Table,
    is_number,
)
from app.domain.exceptions.data_explorer import InvalidViewError


@dataclass(frozen=True)
class NumberRange:
    column: str
    minimum: int | float
    maximum: int | float

    def __post_init__(self) -> None:
        if (
            not is_number(self.minimum)
            or not is_number(self.maximum)
            or self.minimum > self.maximum
        ):
            raise InvalidViewError("Некорректный диапазон", column=self.column)

    def matches(self, value: Cell) -> bool:
        return isinstance(value, (int, float)) and self.minimum <= value <= self.maximum


@dataclass(frozen=True)
class TextSelection:
    column: str
    values: frozenset[str]

    def matches(self, value: Cell) -> bool:
        return isinstance(value, str) and value in self.values


@dataclass(frozen=True)
class ChartAxes:
    x: str
    y: str


@dataclass(frozen=True)
class TableView:
    rows: tuple[Row, ...]
    points: tuple[tuple[str | int | float, int | float], ...]


@dataclass(frozen=True)
class ViewSettings:
    filters: tuple[NumberRange | TextSelection, ...] = ()
    chart: ChartAxes | None = None

    def apply(self, table: Table) -> TableView:
        predicates = [
            (
                table.column_index(
                    f.column,
                    ColumnType.NUMBER
                    if isinstance(f, NumberRange)
                    else ColumnType.TEXT,
                ),
                f,
            )
            for f in self.filters
        ]
        rows = tuple(
            row for row in table.rows if all(f.matches(row[i]) for i, f in predicates)
        )
        if self.chart is None:
            return TableView(rows, ())
        x = table.column_index(self.chart.x)
        y = table.column_index(self.chart.y, ColumnType.NUMBER)
        points = []
        for row in rows:
            label, value = row[x], row[y]
            if label is not None and isinstance(value, (int, float)):
                points.append((label, value))
        return TableView(rows, tuple(points))
