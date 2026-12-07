from collections.abc import Sequence
from dataclasses import asdict
from typing import Any

from app.application.services.research_board.command.analyze_research_board import (
    AnalysisResult,
    AnalyzeResearchBoard,
)
from app.application.services.research_board.command.fail_research_board import (
    FailResearchBoard,
)
from app.application.services.research_board.command.ingest_research_board import (
    IngestedSource,
    IngestResearchSources,
)
from app.domain.exceptions.analysis import AnalysisError
from app.domain.exceptions.document_reader import SourceIngestError
from app.domain.exceptions.inspect import InspectNotFoundError
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class ProcessResearchBoard:
    """
    Фоновый оркестратор, вызывает IngestResearchSources и AnalyzeResearchBoard
    и ставит статус ready или failed
    """

    def __init__(
        self,
        uow: IUnitOfWork,
        ingest_sources: IngestResearchSources,
        analyze_board: AnalyzeResearchBoard,
        fail_board: FailResearchBoard,
        logger: ILogger,
    ):
        self.uow = uow
        self.ingest_sources = ingest_sources
        self.analyze_board = analyze_board
        self.fail_board = fail_board
        self.logger = logger

    async def __call__(self, ctx: LaunchContext) -> None:
        try:
            ingested = await self.ingest_sources(ctx.instance_id)
            analysis = await self.analyze_board(ctx.instance_id)
        except SourceIngestError as exc:
            details = [
                {
                    "source_id": str(failure.source_id),
                    "filename": failure.filename,
                    "reason": failure.reason,
                }
                for failure in exc.failures
            ]
            await self._fail(ctx, str(exc), details)
            return
        except AnalysisError as exc:
            await self._fail(ctx, str(exc))
            return
        except Exception:
            await self._fail(ctx, "Не удалось обработать файлы")
            return
        await self._complete(ctx, ingested, analysis)

    async def _complete(
        self,
        ctx: LaunchContext,
        ingested: list[IngestedSource],
        analysis: AnalysisResult,
    ) -> None:
        result: dict[str, Any] = {
            "board_id": str(ctx.instance_id),
            "sources": len(ingested),
            "fragments": sum(item.fragments for item in ingested),
            **asdict(analysis),
        }
        async with self.uow as uow:
            board = await uow.research_board.get_board(ctx.instance_id)
            if board is None:
                self.logger.warning(
                    "research_board_missing", board_id=str(ctx.instance_id)
                )
            else:
                board.mark_ready()
                await uow.research_board.update_board(board)
            inspect = await uow.inspect.get(ctx.inspect_id)
            if inspect is None:
                self.logger.warning("inspect_missing", inspect_id=str(ctx.inspect_id))
                raise InspectNotFoundError()
            inspect.complete(result)
            await uow.inspect.update(inspect)
            await uow.commit()
        self.logger.info("research_board_ready", **result)

    async def _fail(
        self, ctx: LaunchContext, reason: str, details: Sequence[dict[str, Any]] = ()
    ) -> None:
        self.logger.exception(
            "research_board_failed",
            inspect_id=str(ctx.inspect_id),
            board_id=str(ctx.instance_id),
        )
        await self.fail_board(ctx, reason, details)
        async with self.uow as uow:
            inspect = await uow.inspect.get(ctx.inspect_id)
            if inspect is None:
                self.logger.warning("inspect_missing", inspect_id=str(ctx.inspect_id))
                raise InspectNotFoundError()
            inspect.fail({"message": reason, "details": details})
            await uow.inspect.update(inspect)
            await uow.commit()
