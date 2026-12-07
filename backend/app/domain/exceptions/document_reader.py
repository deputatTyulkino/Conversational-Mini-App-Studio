from dataclasses import dataclass
from uuid import UUID


class DocumentReadError(Exception):
    pass


@dataclass(frozen=True)
class SourceFailure:
    source_id: UUID
    filename: str
    reason: str


class SourceIngestError(Exception):
    def __init__(self, failures: list[SourceFailure]):
        self.failures = failures
        super().__init__("; ".join(f"{f.filename}: {f.reason}" for f in failures))
