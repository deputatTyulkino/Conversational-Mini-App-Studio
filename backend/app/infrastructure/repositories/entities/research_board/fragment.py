from collections.abc import Sequence
from uuid import UUID

from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.interfaces.entities.research_board.fragment import IResearchFragmentRepo
from app.domain.logging.i_logger import ILogger
from app.infrastructure.db.models.research_board.fragment import ResearchFragmentORM
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only


class ResearchFragmentRepo(IResearchFragmentRepo):
    def __init__(self, session: AsyncSession, logger: ILogger):
        self.session = session
        self.logger = logger

    @staticmethod
    def _to_domain_model(fragment: ResearchFragmentORM) -> FragmentDomain:
        return FragmentDomain(
            id=fragment.id,
            source_id=fragment.source_id,
            order=fragment.order,
            paragraph_index=fragment.paragraph_index,
            heading=fragment.heading,
            start=fragment.start,
            end=fragment.end,
            text=fragment.text,
            page=fragment.page,
        )

    @staticmethod
    def _to_orm_model(fragment: FragmentDomain) -> ResearchFragmentORM:
        return ResearchFragmentORM(
            id=fragment.id,
            source_id=fragment.source_id,
            order=fragment.order,
            paragraph_index=fragment.paragraph_index,
            heading=fragment.heading,
            start=fragment.start,
            end=fragment.end,
            text=fragment.text,
            page=fragment.page,
        )

    async def add_many(self, fragments: Sequence[FragmentDomain]) -> None:
        if not fragments:
            self.logger.debug("add_many fragments: empty input, skipped")
            return
        self.session.add_all([self._to_orm_model(f) for f in fragments])
        await self.session.flush()
        self.logger.debug(f"Fragments added: count={len(fragments)}")

    async def get_many(self, fragment_ids: Sequence[UUID]) -> list[FragmentDomain]:
        if not fragment_ids:
            self.logger.debug("get_many fragments: empty input, skipped")
            return []
        query = select(ResearchFragmentORM).filter(
            ResearchFragmentORM.id.in_(fragment_ids)
        )
        fragments = (await self.session.scalars(query)).all()
        self.logger.debug(
            f"Fragments fetched: requested={len(fragment_ids)}, found={len(fragments)}"
        )
        return [self._to_domain_model(f) for f in fragments]

    async def list_by_source(
        self, source_id: UUID, offset: int, limit: int
    ) -> list[FragmentDomain]:
        query = (
            select(ResearchFragmentORM)
            .filter(ResearchFragmentORM.source_id == source_id)
            .order_by(ResearchFragmentORM.order)
            .offset(offset)
            .limit(limit)
        )
        fragments = (await self.session.scalars(query)).all()
        self.logger.debug(
            f"Fragments listed by source: source_id={source_id}, "
            f"offset={offset}, limit={limit}, count={len(fragments)}"
        )
        return [self._to_domain_model(f) for f in fragments]

    async def list_by_sources(self, source_ids: Sequence[UUID]) -> list[FragmentDomain]:
        if not source_ids:
            self.logger.debug("list_by_sources fragments: empty input, skipped")
            return []
        query = (
            select(ResearchFragmentORM)
            .filter(ResearchFragmentORM.source_id.in_(source_ids))
            .order_by(ResearchFragmentORM.source_id, ResearchFragmentORM.order)
        )
        fragments = (await self.session.scalars(query)).all()
        self.logger.debug(
            f"Fragments listed by sources: sources={len(source_ids)}, count={len(fragments)}"
        )
        return [self._to_domain_model(f) for f in fragments]

    async def count_by_source(self, source_id: UUID) -> int:
        query = select(func.count(ResearchFragmentORM.id)).filter(
            ResearchFragmentORM.source_id == source_id
        )
        count_fragments = (await self.session.execute(query)).scalar_one()
        self.logger.debug(
            f"Fragments counted: source_id={source_id}, count={count_fragments}"
        )
        return count_fragments

    async def save_embeddings(
        self, items: Sequence[tuple[UUID, list[float]]], model: str
    ) -> None:
        if not items:
            self.logger.debug("save_embeddings: empty input, skipped")
            return
        payload = [
            {"id": fragment_id, "embedding": emb, "embedding_model": model}
            for fragment_id, emb in items
        ]
        await self.session.execute(update(ResearchFragmentORM), payload)
        self.logger.debug(f"Embeddings saved: count={len(payload)}, model={model}")

    async def get_embeddings(
        self, source_ids: Sequence[UUID]
    ) -> dict[UUID, list[float]]:
        if not source_ids:
            self.logger.debug("get_embeddings: empty input, skipped")
            return {}
        query = (
            select(ResearchFragmentORM)
            .filter(ResearchFragmentORM.source_id.in_(source_ids))
            .options(load_only(ResearchFragmentORM.id, ResearchFragmentORM.embedding))
        )
        fragments = (await self.session.scalars(query)).all()
        result = {
            f.id: list(f.embedding) if f.embedding is not None else []
            for f in fragments
        }
        missing = sum(1 for emb in result.values() if not emb)
        self.logger.debug(
            f"Embeddings fetched: sources={len(source_ids)}, "
            f"fragments={len(result)}, without_embedding={missing}"
        )
        return result
