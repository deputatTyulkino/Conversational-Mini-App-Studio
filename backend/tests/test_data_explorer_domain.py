import pytest
from app.domain.entities.data_explorer.table import Column, ColumnType, Table
from app.domain.entities.data_explorer.view import (
    ChartAxes,
    NumberRange,
    TextSelection,
    ViewSettings,
)
from app.domain.exceptions.data_explorer import InvalidTableError, InvalidViewError

COLUMNS = (Column("region", ColumnType.TEXT), Column("sales", ColumnType.NUMBER))
TABLE = Table(COLUMNS, (("Урал", 0), ("Юг", 5), ("Урал", 10), ("Урал", None)))


def test_open_and_filter_table_with_chart():
    assert ViewSettings().apply(TABLE).rows == TABLE.rows
    assert TABLE.text_options("region") == ("Урал", "Юг")
    assert TABLE.number_bounds("sales") == (0, 10)
    settings = ViewSettings(
        (NumberRange("sales", 0, 10), TextSelection("region", frozenset({"Урал"}))),
        ChartAxes("region", "sales"),
    )
    view = settings.apply(TABLE)
    assert view.rows == view.points == (("Урал", 0), ("Урал", 10))
    assert settings.apply(TABLE) == view


@pytest.mark.parametrize("row", [("Юг",), ("Юг", True), ("Юг", float("nan")), (1, 2)])
def test_invalid_row(row):
    with pytest.raises(InvalidTableError):
        Table(COLUMNS, (row,))


@pytest.mark.parametrize("name", ["missing", "region"])
def test_invalid_numeric_column(name):
    with pytest.raises(InvalidViewError):
        ViewSettings(filters=(NumberRange(name, 0, 1),)).apply(TABLE)


def test_inverted_range():
    with pytest.raises(InvalidViewError):
        NumberRange("sales", 2, 1)
