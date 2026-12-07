from dataclasses import dataclass


@dataclass(frozen=True)
class AnalysisConfig:
    retrieve_top_k: int = 20
    fuse_top_k: int = 10
    min_confidence: float = 0.7
    max_new_claims: int = 200


@dataclass(frozen=True)
class AnalysisResult:
    claims: int
    evidence: int
