from collections.abc import Mapping, Sequence
from uuid import UUID, uuid4

from app.application.services.research_board.command.analyze_research_board import (
    AnalysisConfig,
)
from app.domain.entities.research_board.claim import ClaimDomain
from app.domain.entities.research_board.enums import Origin, ReviewStatus
from app.domain.entities.research_board.evidence import EvidenceDomain
from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.interfaces.evidence_selector.evidence_selector_interface import (
    IEvidenceSelector,
)
from app.domain.interfaces.rank_fusion.rank_fusion_dto import FusedHit
from app.domain.interfaces.rank_fusion.rank_fusion_interface import IRankFusion
from app.domain.interfaces.relation_classifier.relation_classifier_dto import (
    RelationPair,
)
from app.domain.interfaces.relation_classifier.relation_classifier_interface import (
    IRelationClassifier,
)
from app.domain.interfaces.retriever.retriever_interface import IRetriever


class EvidenceFinder:
    def __init__(
        self,
        evidence_selector: IEvidenceSelector,
        relation_classifier: IRelationClassifier,
        retrievers: Sequence[IRetriever],
        rank_fusion: IRankFusion,
        config: AnalysisConfig,
    ):
        self.evidence_selector = evidence_selector
        self.relation_classifier = relation_classifier
        self.retrievers = retrievers
        self.rank_fusion = rank_fusion
        self.config = config

    @property
    def name(self) -> str:
        names = [retriever.name for retriever in self.retrievers]
        return "+".join([*names, "rrf", self.relation_classifier.name])

    def find(
        self,
        board_id: UUID,
        claims: Sequence[ClaimDomain],
        reference_fragments: Sequence[FragmentDomain],
        vectors: Mapping[UUID, list[float]],
        linked: frozenset[tuple[UUID, UUID]] = frozenset(),
    ) -> list[EvidenceDomain]:
        if not claims or not reference_fragments:
            return []
        corpus = self.evidence_selector.select(reference_fragments)
        if not corpus:
            return []
        texts = {fragment.id: fragment.text for fragment in corpus}
        for retriever in self.retrievers:
            retriever.index(corpus, vectors)
        pending: list[tuple[ClaimDomain, FusedHit]] = []
        for claim in claims:
            rankings = {
                retriever.name: retriever.search(claim.text, self.config.retrieve_top_k)
                for retriever in self.retrievers
            }
            for hit in self.rank_fusion.fuse(rankings, self.config.fuse_top_k):
                if (claim.id, hit.fragment_id) not in linked:
                    pending.append((claim, hit))
        if not pending:
            return []
        predictions = self.relation_classifier.classify(
            [
                RelationPair(premise=texts[hit.fragment_id], hypothesis=claim.text)
                for claim, hit in pending
            ]
        )
        evidence: list[EvidenceDomain] = []
        for (claim, hit), prediction in zip(pending, predictions, strict=True):
            if prediction.relation is None:
                continue
            if prediction.confidence < self.config.min_confidence:
                continue
            scores = {**hit.scores, "nli": prediction.confidence}
            for label, value in prediction.probabilities.items():
                scores[f"nli_{label}"] = value
            evidence.append(
                EvidenceDomain(
                    id=uuid4(),
                    board_id=board_id,
                    claim_id=claim.id,
                    fragment_id=hit.fragment_id,
                    relation=prediction.relation,
                    origin=Origin.SUGGESTED,
                    status=ReviewStatus.PROPOSED,
                    confidence=prediction.confidence,
                    scores=scores,
                    produced_by=self.name,
                )
            )
        return evidence
