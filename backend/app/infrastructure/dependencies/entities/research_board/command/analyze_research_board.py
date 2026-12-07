from typing import Annotated

from app.application.services.research_board.command.analyze_research_board import (
    AnalyzeResearchBoard,
)
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger
from app.infrastructure.adapters.claim_detector import ClaimDetector
from app.infrastructure.adapters.evidence_selector import RuleBasedEvidenceSelector
from app.infrastructure.adapters.relation_classifier import RubertNliClassifier
from app.infrastructure.adapters.retrieval.bm25_retriever import Bm25Retriever
from app.infrastructure.adapters.retrieval.dense_retriever import DenseRetriever
from app.infrastructure.adapters.retrieval.reciprocal_rank_fusion import (
    ReciprocalRankFusion,
)
from app.infrastructure.adapters.text_embedder import RubertTinyEmbedder
from app.infrastructure.dependencies.uow.uow_depends import get_tasks_uow, get_uow
from app.infrastructure.logging.logger import get_logger
from fastapi import Depends
from taskiq import TaskiqDepends


def get_analyze_research_board(
    uow: Annotated[IUnitOfWork, Depends(get_uow)],
    logger: Annotated[ILogger, Depends(get_logger)],
) -> AnalyzeResearchBoard:
    bm25_retrivier = Bm25Retriever()
    dense_retrivier = DenseRetriever(RubertTinyEmbedder())
    return AnalyzeResearchBoard(
        uow,
        ClaimDetector(),
        RuleBasedEvidenceSelector(),
        RubertNliClassifier(),
        [bm25_retrivier, dense_retrivier],
        ReciprocalRankFusion(),
        logger,
    )


def get_tasks_analyze_research_board(
    uow: Annotated[IUnitOfWork, TaskiqDepends(get_tasks_uow)],
    logger: Annotated[ILogger, TaskiqDepends(get_logger)],
) -> AnalyzeResearchBoard:
    bm25_retrivier = Bm25Retriever()
    dense_retrivier = DenseRetriever(RubertTinyEmbedder())
    return AnalyzeResearchBoard(
        uow,
        ClaimDetector(),
        RuleBasedEvidenceSelector(),
        RubertNliClassifier(),
        [bm25_retrivier, dense_retrivier],
        ReciprocalRankFusion(),
        logger,
    )
