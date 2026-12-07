from app.application.services.research_board.command.analyze_research_board import (
    AnalysisConfig,
)
from app.application.services.research_board.command.evidence_finder import (
    EvidenceFinder,
)
from app.infrastructure.adapters.evidence_selector import RuleBasedEvidenceSelector
from app.infrastructure.adapters.relation_classifier import RubertNliClassifier
from app.infrastructure.adapters.retrieval.bm25_retriever import Bm25Retriever
from app.infrastructure.adapters.retrieval.dense_retriever import DenseRetriever
from app.infrastructure.adapters.retrieval.reciprocal_rank_fusion import (
    ReciprocalRankFusion,
)
from app.infrastructure.adapters.text_embedder import RubertTinyEmbedder


def get_evidence_finder() -> EvidenceFinder:
    bm25_retrivier = Bm25Retriever()
    dense_retrivier = DenseRetriever(RubertTinyEmbedder())
    return EvidenceFinder(
        RuleBasedEvidenceSelector(),
        RubertNliClassifier(),
        [bm25_retrivier, dense_retrivier],
        ReciprocalRankFusion(),
        AnalysisConfig(),
    )
