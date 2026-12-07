from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from app.domain.exceptions.base import (
    AlreadyExistsError,
    BusinessRuleViolationError,
    ConflictError,
    DomainError,
    DomainValidationError,
    NotFoundError,
)


class RevisionConflictError(DomainError):
    def __init__(self, board_id: UUID, expected: int, actual: int) -> None:
        super().__init__(
            f"Board {board_id} revision conflict: expected {expected}, actual {actual}"
        )
        self.board_id = board_id
        self.expected = expected
        self.actual = actual


class BoardNotFoundError(NotFoundError):
    default_message = "Доска не найдена"
    code = "research_board_not_found"

    def __init__(self, board_id: UUID) -> None:
        super().__init__(board_id=str(board_id))


class ClaimNotFoundError(NotFoundError):
    default_message = "Утверждение не найдено"
    code = "research_claim_not_found"

    def __init__(self, claim_id: UUID) -> None:
        super().__init__(claim_id=str(claim_id))


class EvidenceNotFoundError(NotFoundError):
    default_message = "Связь не найдена"
    code = "research_evidence_not_found"

    def __init__(self, evidence_id: UUID) -> None:
        super().__init__(evidence_id=str(evidence_id))


class SourceNotFoundError(NotFoundError):
    default_message = "Источник не найден"
    code = "research_source_not_found"

    def __init__(self, source_id: UUID) -> None:
        super().__init__(source_id=str(source_id))


class FragmentNotFoundError(NotFoundError):
    default_message = "Фрагмент не найден"
    code = "research_fragment_not_found"

    def __init__(self, fragment_id: UUID) -> None:
        super().__init__(fragment_id=str(fragment_id))


class EvidenceAlreadyLinkedError(AlreadyExistsError):
    default_message = "Этот фрагмент уже привязан к утверждению"
    code = "research_evidence_already_linked"

    def __init__(self, claim_id: UUID, fragment_id: UUID) -> None:
        super().__init__(claim_id=str(claim_id), fragment_id=str(fragment_id))


class BoardFrozenError(ConflictError):
    default_message = "Доска заморожена, изменения недоступны"
    code = "research_board_frozen"

    def __init__(self, board_id: UUID) -> None:
        super().__init__(board_id=str(board_id))


class BoardNotReadyError(ConflictError):
    default_message = "Доска ещё не готова к изменениям"
    code = "research_board_not_ready"

    def __init__(self, board_id: UUID, status: str) -> None:
        super().__init__(board_id=str(board_id), status=str(status))


class ClaimTextEmptyError(DomainValidationError):
    default_message = "Текст утверждения не может быть пустым"
    code = "research_claim_text_empty"


class ClaimTextTooLongError(DomainValidationError):
    default_message = "Текст утверждения слишком длинный"
    code = "research_claim_text_too_long"

    def __init__(self, max_length: int, actual: int) -> None:
        super().__init__(max_length=max_length, actual=actual)


class FragmentNotInBoardError(DomainValidationError):
    default_message = "Фрагмент не относится к источникам этой доски"
    code = "research_fragment_not_in_board"

    def __init__(self, fragment_id: UUID, board_id: UUID) -> None:
        super().__init__(fragment_id=str(fragment_id), board_id=str(board_id))


class ResearchBoardProcessingError(DomainError):
    default_message = "Не удалось обработать доску"
    code = "research_board_processing_error"


class DocumentReadError(ResearchBoardProcessingError):
    default_message = "Не удалось прочитать документ"
    code = "document_read_error"


class UnsupportedDocumentFormatError(DocumentReadError):
    default_message = "Формат файла не поддерживается"
    code = "document_format_unsupported"

    def __init__(self, extension: str) -> None:
        shown = extension or "без расширения"
        super().__init__(f"Формат «{shown}» не поддерживается", extension=extension)


class EmptyDocumentError(DocumentReadError):
    default_message = "В файле не найден текст"
    code = "document_empty"


class StoredFileMissingError(DocumentReadError):
    default_message = "Файл не найден в хранилище"
    code = "document_file_missing"


class MainSourceMissingError(ResearchBoardProcessingError):
    default_message = "Не выбран основной файл для поиска утверждений"
    code = "research_main_source_missing"


@dataclass(frozen=True)
class SourceFailure:
    source_id: UUID
    filename: str
    reason: str


class SourceIngestError(ResearchBoardProcessingError):
    default_message = "Не удалось подготовить файлы"
    code = "research_source_ingest_failed"

    def __init__(self, failures: Sequence[SourceFailure]) -> None:
        self.failures = list(failures)
        message = "; ".join(f"{f.filename}: {f.reason}" for f in self.failures)
        details: list[dict[str, Any]] = [
            {
                "source_id": str(f.source_id),
                "filename": f.filename,
                "reason": f.reason,
            }
            for f in self.failures
        ]
        super().__init__(message or None, failures=details)


class ClaimSpanOutOfRangeError(DomainValidationError):
    default_message = "Границы выделения выходят за пределы фрагмента"
    code = "research_claim_span_out_of_range"

    def __init__(self, fragment_id: UUID, text_length: int, end: int) -> None:
        super().__init__(fragment_id=str(fragment_id), text_length=text_length, end=end)


class EvidenceSelfLinkError(DomainValidationError):
    default_message = (
        "Нельзя использовать фрагмент самого утверждения как подтверждение"
    )
    code = "research_evidence_self_link"

    def __init__(self, claim_id: UUID, fragment_id: UUID) -> None:
        super().__init__(claim_id=str(claim_id), fragment_id=str(fragment_id))


class ClaimSourceError(BusinessRuleViolationError):
    default_message = "Claim fragment must belong to the main source of this board"
    code = "claim_invalid_source"


class ClaimTextMismatchError(DomainValidationError):
    default_message = "Claim text does not match the selected fragment"
    code = "claim_text_mismatch"


class ClaimAlreadyExistsError(AlreadyExistsError):
    default_message = "Claim for this text span already exists"
    code = "claim_already_exists"
