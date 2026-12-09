from collections.abc import Mapping
from typing import Any
from uuid import UUID

from app.domain.entities.attachment import AttachmentDomain
from app.domain.entities.inspect import InspectDomain, InspectStatus
from app.domain.entities.research_board.board import BoardDomain
from app.domain.entities.research_board.enums import SourceKind, SourceRole
from app.domain.entities.research_board.source import SourceDomain
from app.domain.exceptions.analysis import InvalidAppParamsError
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class RunResearchBoard:
    """
    Проверяет параметры, создаёт доску и источники, записывает запуск
    и замораживает прошлые доски чата. Работает внутри транзакции вызывающего
    кода: сам не коммитит и не открывает контекст UoW
    """

    def __init__(self, uow: IUnitOfWork, logger: ILogger):
        self.uow = uow
        self.logger = logger

    async def __call__(self, ctx: LaunchContext) -> None:
        attachments = {
            attachment.id: attachment
            for attachment in await self.uow.attachment.get_many(ctx.attachment_ids)
        }
        errors = self._validate(ctx, attachments)
        inspect = self._start_inspect(ctx, errors)
        if errors:
            inspect.fail({"message": "Параметры запуска не прошли проверку"})
            await self.uow.inspect.start(inspect)
            await self.uow.flush()
            raise InvalidAppParamsError(errors)
        main_id, *reference_ids = ctx.attachment_ids
        sources = [
            SourceDomain.create(
                board_id=ctx.instance_id,
                role=SourceRole.MAIN,
                kind=SourceKind.FILE,
                name=attachments[main_id].original_name,
                attachment_id=main_id,
            ),
            *[
                SourceDomain.create(
                    board_id=ctx.instance_id,
                    role=SourceRole.REFERENCE,
                    kind=SourceKind.FILE,
                    name=attachments[attachment_id].original_name,
                    attachment_id=attachment_id,
                )
                for attachment_id in reference_ids
            ],
        ]
        await self.uow.research_board.add_board(
            BoardDomain.create(
                id=ctx.instance_id,
                chat_id=ctx.chat_id,
                message_id=ctx.assistant_message_id,
            )
        )
        await self.uow.research_board.add_sources(sources)
        await self.uow.inspect.start(inspect)
        await self.uow.research_board.freeze_chat_boards(
            chat_id=ctx.chat_id, except_board_id=ctx.instance_id
        )
        await self.uow.flush()

    @staticmethod
    def _validate(
        ctx: LaunchContext, attachments: Mapping[UUID, AttachmentDomain]
    ) -> list[dict[str, Any]]:
        ids = ctx.attachment_ids
        if not ids:
            return [{"field": "attachment_ids", "message": "Нужен хотя бы один файл"}]
        if len(set(ids)) != len(ids):
            return [{"field": "attachment_ids", "message": "Файл указан дважды"}]
        errors: list[dict[str, Any]] = []
        missing = [str(i) for i in ids if i not in attachments]
        if missing:
            errors.append(
                {
                    "field": "attachment_ids",
                    "message": "Файл не найден",
                    "attachment_ids": missing,
                }
            )
        foreign = [
            str(item.id)
            for item in attachments.values()
            if item.chat_id not in (None, ctx.chat_id)
        ]
        if foreign:
            errors.append(
                {
                    "field": "attachment_ids",
                    "message": "Файл принадлежит другому чату",
                    "attachment_ids": foreign,
                }
            )
        return errors

    def _start_inspect(
        self, ctx: LaunchContext, errors: list[dict[str, Any]]
    ) -> InspectDomain:
        inspect = InspectDomain.start_process(
            id=ctx.inspect_id,
            chat_id=ctx.chat_id,
            message_id=ctx.assistant_message_id,
            status=InspectStatus.STARTED,
            route_method=ctx.route_method,
            route_confidence=ctx.route_confidence,
            app_id=ctx.app_id,
            instance_id=ctx.instance_id,
        )
        inspect.params = {
            "main_attachment_id": str(ctx.attachment_ids[0])
            if ctx.attachment_ids
            else None,
            "reference_attachment_ids": [str(i) for i in ctx.attachment_ids[1:]],
        }
        inspect.record_validation(errors)
        self.logger.info(
            f"Create inspect for message: chat_id={ctx.chat_id}, message_id={ctx.assistant_message_id}, status={inspect.status.value}, app_id={ctx.app_id}, instance_id={ctx.instance_id}"
        )
        return inspect
