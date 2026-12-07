from abc import ABC, abstractmethod
from typing import ClassVar

from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext


class IAppLauncher(ABC):
    app_id: ClassVar[str]
    manifest_version: ClassVar[str]

    @abstractmethod
    async def prepare(self, ctx: LaunchContext) -> None: ...

    @abstractmethod
    async def start(self, ctx: LaunchContext) -> None: ...
