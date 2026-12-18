# AGENTS.md

## Scope and workflow

This repository contains the Conversational Mini-App Studio backend (`backend/`) and frontend (`web/`), including chats, projects, attachments, messages, tool routing and research boards.

- Inspect the relevant existing implementation before editing. Prefer established patterns over new abstractions.
- Keep changes scoped to the requested task. Do not migrate to a modular backend, restructure layers, change public contracts, introduce dependencies or perform unrelated refactoring without approval.
- MUST rules are architectural constraints; SHOULD rules are defaults that may be adapted with justification.
- Never expose secrets, edit real environment credentials or run destructive database commands without approval.

## Backend

Python 3.14 (Docker), FastAPI, Pydantic v2, async SQLAlchemy 2, PostgreSQL/asyncpg, Alembic, Redis, Taskiq, structlog. Dependencies are declared in `backend/requirements.txt`, `requirements-dev.txt` and `requirements.lock`.

### Clean Architecture

| Path under `backend/app/` | Responsibility |
| --- | --- |
| `domain/entities/`, `value_objects/`, `events/` | Domain state, invariants, behavior and events |
| `domain/interfaces/`, `domain/logging/` | Abstract contracts for repositories, UoW and external services |
| `domain/exceptions/` | Domain errors |
| `application/services/` | Use cases and orchestration, grouped by business area |
| `application/schemas/` | Pydantic input/output schemas |
| `infrastructure/repositories/`, `db/` | Persistence, ORM, mappings and UoW implementation |
| `infrastructure/adapters/`, `storage/`, `taskiq/` | External integrations and infrastructure |
| `infrastructure/dependencies/` | Dependency factories and composition |
| `presentation/routers/`, `presentation/api/` | HTTP endpoints, response contracts and exception handling |
| `config/`, `main.py` | Configuration and application assembly |

- MUST place repository interfaces in the domain layer and implementations in infrastructure.
- Domain MUST NOT depend on application, infrastructure, presentation, FastAPI or ORM models.
- Application MUST depend on domain abstractions, not concrete repositories or database sessions. Keep HTTP-specific behavior in presentation.
- Infrastructure implements inner-layer contracts. Presentation may import infrastructure dependency factories for composition, as in existing routers.
- Keep the current layered structure; business-area folders are not independently isolated modules.

### Naming and implementation

- Python modules and functions: `snake_case`; classes: `PascalCase`; constants: `UPPER_SNAKE_CASE`.
- Follow nearby naming: `ChatDomain`, `IChatRepo`, `ChatRepo`, `ChatORM`, `CreateChatService`, `BaseChatService`, `ChatCreate`, `ChatRead`, `ChatUpdate`, `ProjectNotFoundError`.
- Use typed asynchronous `__call__` methods for new use-case classes. Inject dependencies through constructors. Reuse an existing base service when appropriate.
- Organize write operations under the existing `command/` or `commands/` directory and reads under `queries/`. Do not rename existing directories as part of unrelated work.
- Use domain methods for invariants and state transitions; follow existing dataclass, aggregate root, UUID and domain-event patterns. Do not bypass invariants with arbitrary field updates.
- Use Pydantic v2 schemas and existing conversion patterns such as `model_validate`. Keep ORM models out of API responses.

### Persistence and transactions

- Repository contracts use ABC/abstractmethod and async methods; implementations map domain and ORM models explicitly (`_to_domain_model`, `_to_orm_model` where appropriate).
- Use `IUnitOfWork` from `domain/interfaces/uow/uow_interface.py`. Concrete `UnitOfWork` lives in `infrastructure/repositories/uow/uow.py`.
- Access persistence through `async with self.uow as uow:` and its repository properties. Repositories share the session owned by the active UoW.
- Explicitly commit successful write operations at the use-case transaction boundary. Repositories may flush but MUST NOT independently commit transactions.
- Do not nest or concurrently reuse an active UoW instance. Preserve rollback and session cleanup behavior. When composing operations, determine transaction ownership explicitly.
- The current shared UoW permits access to several entity repositories in one use case; do not impose fictional cross-module boundaries.
- Add Alembic migrations for schema changes; inspect existing migrations and do not rewrite applied migration history without approval.

### Dependency injection and HTTP

- Define FastAPI factories under `infrastructure/dependencies/`, using `Annotated[..., Depends(...)]`, `get_uow`, `get_logger` and existing adapter providers as appropriate.
- Keep use-case classes independent of FastAPI dependency resolution. Routers inject and await services; they do not implement business logic.
- Follow existing `APIRouter`, response model and HTTP status conventions. Use `SuccessResponse` where the neighboring endpoint uses it; preserve streaming/file response behavior.
- Use typed domain exceptions with stable `code`, `message` and `details`. Extend the appropriate domain error family rather than raising HTTP exceptions in domain/application.
- Central HTTP translation is in `presentation/api/error_handlers.py`; preserve `{ "error": { "code": ..., "message": ..., "details": ... } }`.
- Existing mappings: not found 404, conflict/already exists 409, access denied 403, validation 422, business rule 400, file size 413, unsupported file type/extension 415.
- Use `ILogger` and structured event names/fields (`chat.created`, `chat_id=...`). Do not log secrets or raw sensitive content.

## Frontend

React 19, TypeScript, Vite, Tailwind CSS 4, shadcn/Base UI, TanStack Query, Zustand, Axios, React Hook Form and Zod. See `web/package.json` for actual versions.

### Feature-Sliced Design (FSD)

`web/src/` layers, highest to lowest: `app`, `pages`, `widgets`, `features`, `entities`, `shared`.

- MUST keep dependencies directed toward lower layers. Avoid imports between independent slices on the same layer; do not introduce circular dependencies.
- Use slice public APIs (`index.ts`) for external imports; internal files may use relative imports. Do not expose private internals unnecessarily.
- `app`: initialization, providers, layouts, router and global styles; `pages`: route-level composition; `widgets`: substantial composed UI; `features`: user actions; `entities`: business entity models/API/UI; `shared`: generic infrastructure, UI and utilities.
- Use existing `api`, `model`, `ui` segments as appropriate. Do not create empty segments or move feature-specific logic into shared merely for convenience.
- Use kebab-case file and slice names, PascalCase React components, camelCase functions and `use*` hooks. Follow examples in `entities/chat` and `features/manage-chat`.

### Data, UI and errors

- Reuse the Axios client in `shared/api/client.ts`, entity API functions and query definitions. Do not create a new client per feature.
- Use TanStack Query for server state, mutations and cache updates/invalidation; reuse existing query keys. Use Zustand for client-side state when shared state is needed, not as a duplicate server cache.
- Follow existing `model/types.ts`, `model/schema.ts`, hooks and feature cache patterns. Use React Hook Form/Zod where consistent with nearby forms.
- Reuse `shared/ui` components, existing Tailwind styles and theme tokens. Preserve accessibility, keyboard interaction, loading, empty and error states.
- Use `ApiError`, `getErrorMessage` and cancellation handling in `shared/api`. Preserve existing response parsing unless the task explicitly changes it.
- Known integration issue: backend errors use `error.message`, while the Axios interceptor currently reads top-level `detail`. Do not assume they are already aligned; address deliberately if relevant.

## Development and verification

Run commands from the indicated directory after installing dependencies and configuring required services. These commands are proposed verification steps, not a claim that the current checkout passes them.

```sh
# backend/
python -m pytest
ruff check app tests
ruff format --check app tests
# local server, with required environment configured
uvicorn app.main:app --reload
# inspect migrations before applying to an intended local database
alembic current
```

```sh
# web/ (pnpm follows the Docker build)
pnpm install --frozen-lockfile
pnpm run lint
pnpm run build
pnpm run dev
```

- Root `docker-compose.yml` defines the container setup. Inspect it before starting services. Both npm and pnpm lockfiles exist in `web/`; prefer pnpm for consistency with Docker, pending maintainer confirmation. Do not regenerate unrelated lockfiles.
- Backend tests are under `backend/tests/`. Add focused tests for changed behavior, domain invariants, transaction behavior and API contracts as relevant. Frontend test tooling is declared in package.json; inspect configuration before adding or running tests. Do not assume an existing frontend test script.
- For changes spanning both sides, check request/response types, error handling and query invalidation together.
- Run relevant checks; report what passed, failed or could not be run. Do not claim successful verification without execution.
- Before finishing, review the diff for architectural boundaries, unrelated changes, secrets, compatibility and missing tests. Summarize changed files, behavior and remaining risks.
