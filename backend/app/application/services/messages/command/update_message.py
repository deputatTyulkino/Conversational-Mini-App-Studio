import uuid
from uuid import UUID

from app.application.schemas.entities.inspect import InspectPayload
from app.application.schemas.entities.message import (
    MessageUpdate,
    SendMessageResponse,
)
from app.application.schemas.tool_router.tool_router_schema import (
    RouterInput,
)
from app.application.services.messages.assistant_reply import build_assistant_reply
from app.application.services.messages.base_message_services import BaseMessageService
from app.application.services.messages.dataset_followup import dataset_followup
from app.application.services.tool_router.e5 import E5ToolRouter
from app.domain.exceptions.analysis import InvalidAppParamsError
from app.domain.exceptions.attachment import AttachmentNotAvailableError
from app.domain.exceptions.chat import ChatNotFoundError
from app.domain.exceptions.message import MessageChatMismatchError, MessageNotFoundError
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.app_launcher.app_launcher_interface import IAppLauncher
from app.domain.interfaces.storage.file_storage import IFileStorage
from app.domain.interfaces.uow.uow_interface import IUnitOfWork
from app.domain.logging.i_logger import ILogger


class UpdateMessageService(BaseMessageService):
    def __init__(
        self,
        uow: IUnitOfWork,
        logger: ILogger,
        tool_router: E5ToolRouter,
        file_storage: IFileStorage,
        app_launcher: IAppLauncher,
        *additional_launchers: IAppLauncher,
    ):
        super().__init__(uow, logger)
        self.tool_router = tool_router
        self.file_storage = file_storage
        self.launchers = {
            item.app_id: item for item in (app_launcher, *additional_launchers)
        }

    async def __call__(
        self, chat_id: UUID, message_id: UUID, message_data: MessageUpdate
    ) -> SendMessageResponse:
        requested = message_data.attachment_ids
        requested_set = set(requested)
        async with self.uow as uow:
            chat = await uow.chat.get(chat_id)
            if chat is None:
                raise ChatNotFoundError(chat_id)
            message = await uow.message.get(message_id)
            if message is None:
                raise MessageNotFoundError(message_id)
            if message.chat_id != chat_id:
                raise MessageChatMismatchError()
            message.change_content(message_data.content)
            await uow.message.update(message)
            current = {at.id: at for at in message.attachments}
            new_ids = [item for item in requested if item not in current]
            removed_ids = [item for item in current if item not in requested_set]
            attached = await uow.attachment.attach_to_message(
                chat_id, message_id, new_ids
            )
            missing = set(new_ids) - {at.id for at in attached}
            if missing:
                raise AttachmentNotAvailableError(missing)
            for attachment in attached:
                attachment.attach_to_message(chat_id, message_id)
            removed_paths = await uow.attachment.delete_from_message(
                message_id, removed_ids
            )
            by_id = {**current, **{at.id: at for at in attached}}
            final_attachments = [by_id[item] for item in requested]
            message.replace_attachments(final_attachments)
            assistant_message = await dataset_followup(chat, message, uow.message)
            if assistant_message is not None:
                decision = None
            else:
                assistant_message, decision = build_assistant_reply(
                    chat,
                    self.tool_router,
                    RouterInput(
                        chat_id=chat_id,
                        project_id=chat.project_id,
                        text=message.content,
                        attachments=[at.to_value_object() for at in final_attachments],
                    ),
                    self.logger,
                )
            await uow.message.add(assistant_message)
            await uow.chat.update(chat)
            inspect_id = uuid.uuid4()
            instance_id = uuid.uuid4()
            launch_context = LaunchContext(
                inspect_id=inspect_id,
                instance_id=instance_id,
                chat_id=chat_id,
                user_message_id=message.id,
                assistant_message_id=assistant_message.id,
                attachment_ids=[at.id for at in final_attachments],
                app_id=str(decision.app_id)
                if decision and decision.app_id is not None
                else None,
                route_confidence=decision.confidence if decision else None,
            )
            inspect_payload = None
            launcher = (
                self.launchers.get(launch_context.app_id)
                if launch_context.app_id
                else None
            )
            if (
                launcher is not None
                and decision is not None
                and decision.status == "matched"
                and decision.manifest_version is not None
                and decision.app_id is not None
            ):
                try:
                    await launcher.prepare(launch_context)
                except InvalidAppParamsError as exc:
                    self.logger.warning(
                        f"Rejected application parameters: inspect_id={inspect_id}, "
                        f"app_id={decision.app_id if decision else None}, errors={len(exc.errors)}"
                    )
                else:
                    inspect_payload = InspectPayload(
                        inspect_id=inspect_id,
                        instance_id=instance_id,
                        app_id=decision.app_id,
                        manifest_version=decision.manifest_version,
                    )
            await uow.commit()
        await self.file_storage.delete_many(removed_paths)
        self.logger.info(
            f"Updated user message: chat_id={chat_id}, message_id={message_id}, "
            f"assistant_message_id={assistant_message.id}, app_id={decision.app_id if decision else None}, "
            f"inspect_id={inspect_id if launcher else None}, route_status={decision.status.value if decision else 'dataset_followup'}, "
            f"attached={len(attached)}, removed={len(removed_paths)}"
        )
        if inspect_payload is not None and launcher is not None:
            await launcher.start(launch_context)
        return SendMessageResponse.build(
            client_message_id=None,
            user_message=message,
            assistant_message=assistant_message,
            inspect_payload=inspect_payload,
        )
