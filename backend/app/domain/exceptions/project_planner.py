from app.domain.exceptions.base import (
    ConflictError,
    DomainValidationError,
    NotFoundError,
)


class InvalidPlanError(DomainValidationError):
    code = "project_planner_invalid_plan"
    default_message = "Некорректные данные плана"


class DependencyCycleError(DomainValidationError):
    code = "project_planner_dependency_cycle"
    default_message = "В зависимостях задач есть цикл"


class PlanTaskNotFoundError(NotFoundError):
    code = "project_planner_task_not_found"
    default_message = "Задача плана не найдена"


class PlanNotFoundError(NotFoundError):
    code = "project_planner_not_found"
    default_message = "План не найден"


class PlanFrozenError(ConflictError):
    code = "project_planner_frozen"
    default_message = "План уже возвращён в чат и доступен только для чтения"
