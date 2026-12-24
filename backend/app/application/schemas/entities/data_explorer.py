from uuid import UUID

from pydantic import Field

from app.application.schemas.common import InputSchema, ReadSchema
from app.domain.entities.data_explorer.table import Column
from app.domain.entities.data_explorer.view import (
    ChartAxes,
    NumberRange,
    TableView,
    TextSelection,
    ViewSettings,
)
from app.domain.entities.inspect import InspectStatus


class DataExplorerViewRequest(InputSchema):
    filters: tuple[NumberRange | TextSelection, ...] = ()
    chart: ChartAxes | None = None

    def to_settings(self) -> ViewSettings:
        return ViewSettings(self.filters, self.chart)


class DataExplorerRead(ReadSchema):
    status: InspectStatus
    columns: tuple[Column, ...] = ()
    view: TableView | None = None
    text_options: dict[str, tuple[str, ...]] | None = None
    number_bounds: dict[str, tuple[int | float, int | float] | None] | None = None
    error: str | None = None


class DataExplorerProcessingResult(ReadSchema):
    dataset_id: UUID
    rows: int
    columns: int


class DatasetScenario(DataExplorerViewRequest):
    metric: str | None = None
    group: str | None = None
    discount: int = Field(default=0, ge=0, le=100)


class DatasetResult(ReadSchema):
    dataset_id: UUID
    message_id: UUID
    scenario: DatasetScenario
    rows: int
    total: int | float
    adjusted: float
    groups: dict[str, int | float]
