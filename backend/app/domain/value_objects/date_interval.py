from dataclasses import dataclass
from datetime import date

from app.domain.exceptions.project_planner import InvalidPlanError


@dataclass(frozen=True)
class DateInterval:
    start: date
    end: date

    def __post_init__(self) -> None:
        if type(self.start) is not date or type(self.end) is not date:
            raise InvalidPlanError("Укажите календарные даты без времени")
        if self.end < self.start:
            raise InvalidPlanError("Конец интервала раньше начала")

    @property
    def end_exclusive(self) -> int:
        return self.end.toordinal() + 1

    @property
    def duration_days(self) -> int:
        return self.end_exclusive - self.start.toordinal()

    def contains(self, other: "DateInterval") -> bool:
        return self.start <= other.start and other.end <= self.end

    def finishes_before(self, other: "DateInterval") -> bool:
        return self.end_exclusive <= other.start.toordinal()
