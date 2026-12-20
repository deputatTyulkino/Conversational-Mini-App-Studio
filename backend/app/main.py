from contextlib import asynccontextmanager

from app.application.services.tool_router.e5 import build_e5_router
from app.config.logging import configure_logging
from app.config.settings import get_settings
from app.infrastructure.db.config import engine, session_factory
from app.infrastructure.taskiq.broker import broker
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.schemas.responses import (
    ErrorResponse,
    ValidationErrorResponse,
)
from app.presentation.routers.attachment import router as attachment_router
from app.presentation.routers.chat import router as chats_router
from app.presentation.routers.data_explorer import router as data_explorer_router
from app.presentation.routers.message import router as messages_router
from app.presentation.routers.project import router as projects_router
from app.presentation.routers.project_planner import router as planner_router
from app.presentation.routers.research_board import router as board_router
from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.session_factory = session_factory
    app.state.tool_router = build_e5_router()
    setting = get_settings()
    configure_logging(setting)
    if not broker.is_worker_process:
        await broker.startup()
    yield
    if not broker.is_worker_process:
        await broker.shutdown()
    await engine.dispose()


app = FastAPI(
    title="Conversational-Mini-App-Studio",
    version="1.0",
    lifespan=lifespan,
    responses={422: {"model": ValidationErrorResponse}, 404: {"model": ErrorResponse}},
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

register_error_handlers(app)

api_router = APIRouter(prefix="/api")

messages_router.include_router(board_router)
messages_router.include_router(planner_router)
messages_router.include_router(data_explorer_router)
chats_router.include_router(messages_router)
api_router.include_router(projects_router)
api_router.include_router(chats_router)
api_router.include_router(attachment_router)

app.include_router(api_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
