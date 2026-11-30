from enum import StrEnum


class BoardStatus(StrEnum):
    ANALYZING = "analyzing"
    READY = "ready"
    FAILED = "failed"


class SourceRole(StrEnum):
    MAIN = "main"
    REFERENCE = "reference"


class SourceKind(StrEnum):
    FILE = "file"
    WEB = "web"


class Origin(StrEnum):
    MANUAL = "manual"
    SUGGESTED = "suggested"


class ReviewStatus(StrEnum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class EvidenceRelation(StrEnum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
