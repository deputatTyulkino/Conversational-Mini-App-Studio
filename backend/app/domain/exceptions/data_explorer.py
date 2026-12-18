from app.domain.exceptions.base import DomainValidationError


class InvalidTableError(DomainValidationError):
    code = "data_explorer_invalid_table"
    default_message = "Некорректная структура таблицы"


class InvalidViewError(DomainValidationError):
    code = "data_explorer_invalid_view"
    default_message = "Некорректные параметры представления таблицы"
