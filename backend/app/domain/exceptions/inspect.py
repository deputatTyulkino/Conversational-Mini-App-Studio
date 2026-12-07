from app.domain.exceptions.base import AlreadyExistsError, ConflictError, NotFoundError


class InspectNotFoundError(NotFoundError):
    default_message = "Inspect not found"
    code = "inspect_not_found"


class InspectAlreadyExistsError(AlreadyExistsError):
    default_message = "Inspect for this message already exists"
    code = "inspect_already_exists"


class InspectStateError(ConflictError):
    default_message = "Operation is not allowed in the current inspect status"
    code = "inspect_invalid_state"
