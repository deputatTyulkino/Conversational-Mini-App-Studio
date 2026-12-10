from app.config.settings import get_settings
from app.infrastructure.logging.logger import get_logger
from app.infrastructure.storage.local_file_storage import (
    FileStorageConfig,
    LocalFileStorage,
)
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from taskiq import SimpleRetryMiddleware, TaskiqEvents, TaskiqState
from taskiq_redis import RedisAsyncResultBackend, RedisStreamBroker

settings = get_settings()

broker = (
    RedisStreamBroker(url=settings.redis_broker_url)
    .with_result_backend(
        RedisAsyncResultBackend(
            redis_url=settings.redis_result_url,
            result_ex_time=settings.taskiq_result_ttl_seconds,
        )
    )
    .with_middlewares(SimpleRetryMiddleware(default_retry_count=3))
)


@broker.on_event(TaskiqEvents.WORKER_STARTUP)
async def on_worker_startup(state: TaskiqState) -> None:
    engine = create_async_engine(settings.database_dsn)
    state.engine = engine
    state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    logger = get_logger()
    state.logger = logger
    state.storage = LocalFileStorage(
        FileStorageConfig(root=settings.upload_root), logger
    )


@broker.on_event(TaskiqEvents.WORKER_SHUTDOWN)
async def on_worker_shutdown(state: TaskiqState) -> None:
    await state.engine.dispose()
