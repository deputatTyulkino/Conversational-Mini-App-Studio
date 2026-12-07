from app.domain.exceptions.base import BusinessRuleViolationError, DomainValidationError


class AuditValidationError(DomainValidationError):
    default_message = "Audit entry is invalid"
    code = "audit_validation_error"


class ConfirmationRequiredError(BusinessRuleViolationError):
    default_message = "Action requires confirmation"
    code = "confirmation_required"
