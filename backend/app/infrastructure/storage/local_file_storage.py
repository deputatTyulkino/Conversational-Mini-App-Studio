import re
import uuid
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import aiofiles
import aiofiles.os
from app.domain.exceptions.file import (
    FileContentTypeNotAllowedError,
    FileEmptyError,
    FileExtensionNotAllowedError,
    FileNameMissingError,
    FileTooLargeError,
    InvalidStoragePathError,
    StoredFileNotFoundError,
    TooManyFilesError,
)
from app.domain.interfaces.storage.file_storage import IFileStorage
from app.domain.logging.i_logger import ILogger
from app.domain.value_objects.file import IncomingFile, StoredFile

MIB = 1024 * 1024
NAMESPACE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
MAX_ORIGINAL_NAME_LENGTH = 255
TEMP_SUFFIX = ".part"


@dataclass(frozen=True, slots=True)
class FileStorageConfig:
    root: Path
    max_file_size: int = 10 * MIB
    max_files_per_request: int = 10
    allowed_extensions: frozenset[str] = frozenset(
        {
            ".pdf",
            ".txt",
            ".md",
            ".csv",
            ".json",
            ".docx",
            ".xlsx",
        }
    )
    allowed_content_types: frozenset[str] | None = None
    chunk_size: int = MIB


class LocalFileStorage(IFileStorage):
    def __init__(self, config: FileStorageConfig, logger: ILogger) -> None:
        self.config = config
        self.logger = logger
        self._root = config.root.resolve()

    @staticmethod
    def _original_name(file: IncomingFile) -> str:
        if not file.filename:
            raise FileNameMissingError()
        return PurePosixPath(file.filename.replace("\\", "/")).name

    def _extension(self, file: IncomingFile) -> str:
        return PurePosixPath(self._original_name(file)).suffix.lower()

    @staticmethod
    def _normalize_content_type(content_type: str | None) -> str:
        return (content_type or "").split(";")[0].strip().lower()

    def _validate_extension(self, extension: str) -> None:
        if extension not in self.config.allowed_extensions:
            raise FileExtensionNotAllowedError(
                extension, self.config.allowed_extensions
            )

    def _validate_content_type(self, content_type: str | None) -> None:
        allowed = self.config.allowed_content_types
        if allowed is None:
            return
        normalized = self._normalize_content_type(content_type)
        if normalized not in allowed:
            raise FileContentTypeNotAllowedError(normalized, allowed)

    def _validate_count(self, files: Sequence[IncomingFile]) -> None:
        if len(files) > self.config.max_files_per_request:
            raise TooManyFilesError(self.config.max_files_per_request)

    def validate(self, file: IncomingFile) -> None:
        self._validate_extension(self._extension(file))
        self._validate_content_type(file.content_type)

    def _namespace_dir(self, namespace: str | None) -> Path:
        if namespace is None:
            return self._root
        if not NAMESPACE_PATTERN.fullmatch(namespace):
            raise InvalidStoragePathError()
        return self._root / namespace

    def _safe_path(self, relative_path: str) -> Path:
        candidate = (self._root / relative_path).resolve()
        if candidate == self._root or not candidate.is_relative_to(self._root):
            raise InvalidStoragePathError()
        return candidate

    async def _remove_quietly(self, path: Path) -> None:
        try:
            await aiofiles.os.remove(path)
        except FileNotFoundError:
            return
        except OSError:
            self.logger.warning("file_storage.cleanup_failed", path=path.name)

    async def _write(self, file: IncomingFile, namespace: str | None) -> StoredFile:
        extension = self._extension(file)
        directory = self._namespace_dir(namespace)
        await aiofiles.os.makedirs(directory, exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}{extension}"
        final_path = directory / stored_name
        temp_path = directory / f"{stored_name}{TEMP_SUFFIX}"
        size = 0
        try:
            async with aiofiles.open(temp_path, "wb") as target:
                while chunk := await file.read(self.config.chunk_size):
                    size += len(chunk)
                    if size > self.config.max_file_size:
                        raise FileTooLargeError(self.config.max_file_size)
                    await target.write(chunk)
            if size == 0:
                raise FileEmptyError()
            await aiofiles.os.replace(temp_path, final_path)
        except BaseException:
            await self._remove_quietly(temp_path)
            raise
        content_type = self._normalize_content_type(file.content_type) or None
        stored = StoredFile(
            relative_path=final_path.relative_to(self._root).as_posix(),
            stored_name=stored_name,
            original_name=self._original_name(file)[:MAX_ORIGINAL_NAME_LENGTH],
            extension=extension,
            content_type=content_type,
            size=size,
        )
        self.logger.info(
            "file_storage.saved",
            stored_name=stored_name,
            namespace=namespace,
            extension=extension,
            size=size,
        )
        return stored

    async def save(
        self, file: IncomingFile, *, namespace: str | None = None
    ) -> StoredFile:
        self.validate(file)
        return await self._write(file, namespace)

    async def save_many(
        self, files: Sequence[IncomingFile], *, namespace: str | None = None
    ) -> list[StoredFile]:
        self._validate_count(files)
        for file in files:
            self.validate(file)
        saved: list[StoredFile] = []
        try:
            for file in files:
                saved.append(await self._write(file, namespace))
        except BaseException:
            await self.delete_many([item.relative_path for item in saved])
            raise
        return saved

    async def delete(self, relative_path: str) -> bool:
        path = self._safe_path(relative_path)
        try:
            await aiofiles.os.remove(path)
        except FileNotFoundError:
            self.logger.warning(
                "file_storage.delete_missing", relative_path=relative_path
            )
            return False
        self.logger.info("file_storage.deleted", relative_path=relative_path)
        return True

    async def delete_many(self, relative_paths: Sequence[str]) -> None:
        for relative_path in relative_paths:
            try:
                await self.delete(relative_path)
            except Exception:
                self.logger.exception(
                    "file_storage.delete_failed", relative_path=relative_path
                )

    async def exists(self, relative_path: str) -> bool:
        return await aiofiles.os.path.isfile(self._safe_path(relative_path))

    async def open_stream(self, relative_path: str) -> AsyncIterator[bytes]:
        path = self._safe_path(relative_path)
        if not await aiofiles.os.path.isfile(path):
            raise StoredFileNotFoundError(relative_path)
        return self._iter_file(path)

    async def _iter_file(self, path: Path) -> AsyncIterator[bytes]:
        async with aiofiles.open(path, "rb") as source:
            while chunk := await source.read(self.config.chunk_size):
                yield chunk
