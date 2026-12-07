import asyncio
from dataclasses import dataclass
from pathlib import PurePath
from uuid import UUID

from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.exceptions.document_reader import (
    DocumentReadError,
    SourceFailure,
    SourceIngestError,
)
from app.domain.exceptions.file import InvalidStoragePathError, StoredFileNotFoundError
from app.domain.interfaces.documents.document_reader_interface import IDocumentReader
from app.domain.interfaces.documents.splitter_interface import IFragmentSplitter
from app.domain.interfaces.storage.file_storage import IFileStorage
from app.domain.interfaces.text_embedder.text_embedder_interface import ITextEmbedder
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


@dataclass(frozen=True)
class IngestedSource:
    source_id: UUID
    fragments: int


@dataclass(frozen=True)
class _SourceInput:
    source_id: UUID
    filename: str
    relative_path: str


@dataclass(frozen=True)
class _Prepared:
    source_id: UUID
    fragments: list[FragmentDomain]
    vectors: list[list[float]]


class IngestResearchSources:
    """
    Читает файлы, режет на предложения, сохраняет фрагменты и эмбеддинги
    """

    def __init__(
        self,
        uow: IUnitOfWork,
        doc_reader: IDocumentReader,
        splitter: IFragmentSplitter,
        text_embedder: ITextEmbedder,
        storage: IFileStorage,
        logger: ILogger,
    ):
        self.uow = uow
        self.doc_reader = doc_reader
        self.splitter = splitter
        self.text_embedder = text_embedder
        self.storage = storage
        self.logger = logger

    async def __call__(self, board_id: UUID) -> list[IngestedSource]:
        inputs = await self._load_inputs(board_id)

        prepared: list[_Prepared] = []
        failures: list[SourceFailure] = []
        for item in inputs:
            try:
                prepared.append(await self._prepare(item))
            except DocumentReadError as exc:
                failures.append(SourceFailure(item.source_id, item.filename, str(exc)))
        if failures:
            raise SourceIngestError(failures)

        await self._save(prepared)

        result = [IngestedSource(p.source_id, len(p.fragments)) for p in prepared]
        self.logger.info(
            "research_sources_ingested",
            board_id=str(board_id),
            sources=len(result),
            fragments=sum(item.fragments for item in result),
        )
        return result

    async def _load_inputs(self, board_id: UUID) -> list[_SourceInput]:
        async with self.uow:
            sources = await self.uow.research_board.list_sources(board_id)
            pending = []
            for source in sources:
                if await self.uow.fragment.count_by_source(source.id) == 0:
                    pending.append(source)
            attachment_ids = [
                source.attachment_id
                for source in pending
                if source.attachment_id is not None
            ]
            attachments = await self.uow.attachment.get_many(attachment_ids)

        by_id = {attachment.id: attachment for attachment in attachments}
        inputs: list[_SourceInput] = []
        failures: list[SourceFailure] = []
        for source in pending:
            attachment_id = source.attachment_id
            attachment = by_id.get(attachment_id) if attachment_id is not None else None
            if attachment is None:
                failures.append(
                    SourceFailure(
                        source.id, "неизвестный файл", "Файл источника не найден"
                    )
                )
                continue
            inputs.append(
                _SourceInput(
                    source.id, attachment.stored_name, attachment.relative_path
                )
            )
        if failures:
            raise SourceIngestError(failures)
        return inputs

    async def _prepare(self, item: _SourceInput) -> _Prepared:
        extension = PurePath(item.filename).suffix
        if not self.doc_reader.supports(extension):
            raise DocumentReadError(
                f"Формат «{extension or 'без расширения'}» не поддерживается"
            )

        content = await self._read_bytes(item.relative_path)
        blocks = await asyncio.to_thread(self.doc_reader.read, content)
        fragments = await asyncio.to_thread(self.splitter.split, item.source_id, blocks)
        if not fragments:
            raise DocumentReadError("В файле не найден текст")

        vectors = await asyncio.to_thread(
            self.text_embedder.embed, [fragment.text for fragment in fragments]
        )
        return _Prepared(item.source_id, fragments, vectors)

    async def _read_bytes(self, relative_path: str) -> bytes:
        try:
            stream = await self.storage.open_stream(relative_path)
            buffer = bytearray()
            async for chunk in stream:
                buffer.extend(chunk)
        except (StoredFileNotFoundError, InvalidStoragePathError) as exc:
            raise DocumentReadError("Файл не найден в хранилище") from exc
        return bytes(buffer)

    async def _save(self, prepared: list[_Prepared]) -> None:
        async with self.uow:
            for item in prepared:
                await self.uow.fragment.add_many(item.fragments)
                await self.uow.fragment.save_embeddings(
                    [
                        (fragment.id, vector)
                        for fragment, vector in zip(
                            item.fragments, item.vectors, strict=True
                        )
                    ],
                    self.text_embedder.name,
                )
            await self.uow.commit()
