from abc import ABC, abstractmethod

from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext


class IDataExplorerFileProcess(ABC):
    @abstractmethod
    async def execute(self, ctx: LaunchContext) -> None: ...
