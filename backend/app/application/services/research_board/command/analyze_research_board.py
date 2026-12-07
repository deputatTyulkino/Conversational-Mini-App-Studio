import asyncio
from dataclasses import dataclass
from uuid import UUID, uuid4

from app.application.services.research_board.command.evidence_finder import (
    EvidenceFinder,
)
from app.domain.entities.research_board.claim import ClaimDomain
from app.domain.entities.research_board.enums import Origin, SourceRole
from app.domain.entities.research_board.evidence import EvidenceDomain
from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.exceptions.analysis import AnalysisError
from app.domain.interfaces.claim_detector.claim_detector_dto import ClaimCandidate
from app.domain.interfaces.claim_detector.claim_detector_interface import IClaimDetector
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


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


@dataclass(frozen=True)
class _Snapshot:
    main_fragments: list[FragmentDomain]
    reference_fragments: list[FragmentDomain]
    vectors: dict[UUID, list[float]]
    claims: list[ClaimDomain]
    linked: frozenset[tuple[UUID, UUID]]


class AnalyzeResearchBoard:
    """
    Извлекает утверждения из основного файла, ищет кандидатов в справочных,
    оценивает связь и сохраняет всё со статусом proposed
    """

    def __init__(
        self,
        uow: IUnitOfWork,
        claim_detector: IClaimDetector,
        finder: EvidenceFinder,
        logger: ILogger,
        config: AnalysisConfig | None = None,
    ):
        self.uow = uow
        self.claim_detector = claim_detector
        self.finder = finder
        self.logger = logger
        self.config = config or AnalysisConfig()

    async def __call__(self, board_id: UUID) -> AnalysisResult:
        snapshot = await self._load(board_id)
        new_claims = await asyncio.to_thread(self._extract_claims, board_id, snapshot)
        active = snapshot.claims
        active.extend(new_claims)
        new_evidence = await asyncio.to_thread(
            self.finder.find,
            board_id,
            active,
            snapshot.reference_fragments,
            snapshot.vectors,
            snapshot.linked,
        )
        await self._save(new_claims, new_evidence)
        self.logger.info(
            "research_board_analyzed",
            board_id=str(board_id),
            new_claims=len(new_claims),
            new_evidence=len(new_evidence),
            claims_searched=len(active),
        )
        return AnalysisResult(claims=len(new_claims), evidence=len(new_evidence))

    async def _load(self, board_id: UUID) -> _Snapshot:
        async with self.uow:
            sources = await self.uow.research_board.list_sources(board_id)
            main_ids = [s.id for s in sources if s.role == SourceRole.MAIN]
            reference_ids = [s.id for s in sources if s.role == SourceRole.REFERENCE]
            if not main_ids:
                raise AnalysisError("Не выбран основной файл для поиска утверждений")
            main_fragments = await self.uow.fragment.list_by_sources(main_ids)
            reference_fragments: list[FragmentDomain] = []
            vectors: dict[UUID, list[float]] = {}
            if reference_ids:
                reference_fragments = await self.uow.fragment.list_by_sources(
                    reference_ids
                )
                vectors = await self.uow.fragment.get_embeddings(reference_ids)
            claims = await self.uow.research_board.list_claims(board_id)
            evidence = await self.uow.research_board.list_evidence(board_id)
        return _Snapshot(
            main_fragments=main_fragments,
            reference_fragments=reference_fragments,
            vectors=vectors,
            claims=claims,
            linked=frozenset((item.claim_id, item.fragment_id) for item in evidence),
        )

    def _extract_claims(self, board_id: UUID, snapshot: _Snapshot) -> list[ClaimDomain]:
        known = {
            claim.fragment_id
            for claim in snapshot.claims
            if claim.fragment_id is not None
        }
        candidates = [
            candidate
            for candidate in self.claim_detector.detect(snapshot.main_fragments)
            if candidate.fragment.id not in known
        ]
        limit = self.config.max_new_claims
        if len(candidates) > limit:
            best = sorted(candidates, key=lambda c: c.confidence, reverse=True)[:limit]
            keep = {candidate.fragment.id for candidate in best}
            self.logger.warning(
                "research_claims_truncated",
                board_id=str(board_id),
                found=len(candidates),
                kept=limit,
            )
            candidates = [c for c in candidates if c.fragment.id in keep]
        return [self._build_claim(board_id, candidate) for candidate in candidates]

    async def _save(
        self, claims: list[ClaimDomain], evidence: list[EvidenceDomain]
    ) -> None:
        async with self.uow:
            if claims:
                await self.uow.research_board.add_claims(claims)
            if evidence:
                await self.uow.research_board.add_evidence_many(evidence)
            await self.uow.commit()

    def _build_claim(self, board_id: UUID, candidate: ClaimCandidate) -> ClaimDomain:
        fragment = candidate.fragment
        return ClaimDomain(
            id=uuid4(),
            board_id=board_id,
            text=fragment.text,
            origin=Origin.SUGGESTED,
            fragment_id=fragment.id,
            start=fragment.start,
            end=fragment.end,
            confidence=candidate.confidence,
            produced_by=self.claim_detector.name,
        )
