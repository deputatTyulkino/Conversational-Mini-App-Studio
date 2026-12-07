from pathlib import Path
from typing import Annotated

from app.config.settings import get_settings
from app.domain.interfaces.storage.file_storage import IFileStorage
from app.domain.logging.i_logger import ILogger
from app.infrastructure.logging.logger import get_logger
from app.infrastructure.storage.local_file_storage import (
    FileStorageConfig,
    LocalFileStorage,
)
from fastapi import Depends
from taskiq import TaskiqDepends


def get_file_storage(
    logger: Annotated[ILogger, Depends(get_logger)],
) -> IFileStorage:
    settings = get_settings()
    config = FileStorageConfig(root=Path(settings.upload_root))
    return LocalFileStorage(config, logger)


def get_tasks_file_storage(
    logger: Annotated[ILogger, TaskiqDepends(get_logger)],
) -> IFileStorage:
    settings = get_settings()
    config = FileStorageConfig(root=Path(settings.upload_root))
    return LocalFileStorage(config, logger)
