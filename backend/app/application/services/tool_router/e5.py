import json
from collections.abc import Mapping
from pathlib import Path
from pickle import UnpicklingError

from app.application.schemas.tool_router.tool_router_schema import (
    RouteCandidate,
    RouteDecision,
    RouteFallbackReason,
    RouterInput,
    RouteStatus,
)
from app.application.services.tool_router.constants import (
    E5_MODEL_DIR,
    MANIFESTS_DIR,
    NONE_CLASS,
)
from app.application.services.tool_router.tool_router_service import (
    load_app_versions,
    rank,
)
from app.domain.entities.common import APP_IDS

ASK_PAIRS: dict[str, tuple[APP_IDS, APP_IDS]] = {
    "ask:data_explorer+project_planner": (
        APP_IDS.DATA_EXPLORER,
        APP_IDS.PROJECT_PLANNER,
    ),
    "ask:data_explorer+research_board": (APP_IDS.DATA_EXPLORER, APP_IDS.RESEARCH_BOARD),
    "ask:project_planner+research_board": (
        APP_IDS.PROJECT_PLANNER,
        APP_IDS.RESEARCH_BOARD,
    ),
}
E5_ACTIONS = frozenset((*APP_IDS, NONE_CLASS, *ASK_PAIRS))
E5_AUTO_OPEN_THRESHOLD = 0.90


def build_e5_decision(
    scores: Mapping[str, float], app_versions: Mapping[str, str]
) -> RouteDecision:
    """Выбирает действие среди доступных, сохраняя исходные оценки softmax."""
    if scores.keys() != E5_ACTIONS:
        raise ValueError("Для решения E5 нужны оценки всех семи известных действий")

    app_scores: dict[APP_IDS, float] = {
        app: scores[app] for app in APP_IDS if app in scores and app in app_versions
    }
    eligible = {
        action: score
        for action, score in scores.items()
        if action == NONE_CLASS
        or action in app_scores
        or (action in ASK_PAIRS and all(app in app_scores for app in ASK_PAIRS[action]))
    }
    ranked = rank(eligible)
    action, confidence = ranked[0]
    # При единственном доступном действии (none) сравнивать его не с чем.
    margin = confidence - ranked[1][1] if len(ranked) > 1 else 0.0
    pair = ASK_PAIRS.get(action)
    if pair is not None:
        # Участники ASK получают оценки своих одиночных классов.
        app_scores = {app: app_scores[app] for app in pair}
    candidates = [
        RouteCandidate(app_id=app, score=score) for app, score in rank(app_scores)
    ]

    if action == NONE_CLASS:
        return RouteDecision(
            status=RouteStatus.NONE,
            confidence=confidence,
            margin=margin,
            candidates=candidates,
            fallback_reason=RouteFallbackReason.NO_MATCH,
        )
    if pair is not None:
        return RouteDecision(
            status=RouteStatus.AMBIGUOUS,
            confidence=confidence,
            margin=margin,
            candidates=candidates,
        )
    status = RouteStatus.MATCHED
    if confidence <= E5_AUTO_OPEN_THRESHOLD:
        status = RouteStatus.CONFIRMATION_REQUIRED
        candidates = [RouteCandidate(app_id=APP_IDS(action), score=confidence)]
    return RouteDecision(
        status=status,
        app_id=APP_IDS(action),
        manifest_version=app_versions[action],
        confidence=confidence,
        margin=margin,
        candidates=candidates,
    )


class E5Scorer:
    """Загружает локальный комплект E5 и оценивает исходный текст сообщения."""

    def __init__(self, model_dir: Path | str) -> None:
        folder = Path(model_dir).resolve()
        meta_path = folder / "router.json"
        head_path = folder / "head.pt"
        encoder_dir = folder / "encoder"
        for path in (meta_path, head_path, encoder_dir / "config.json"):
            if not path.is_file():
                raise FileNotFoundError(f"Файл модели E5 не найден: {path}")

        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError(
                f"Не удалось прочитать метаданные E5: {meta_path}"
            ) from exc
        if not isinstance(meta, dict):
            raise TypeError(f"Ожидался JSON-объект в {meta_path}")
        actions = meta.get("actions")
        if (
            not isinstance(actions, list)
            or not all(isinstance(action, str) for action in actions)
            or len(actions) != len(E5_ACTIONS)
            or set(actions) != E5_ACTIONS
        ):
            raise ValueError(f"Неизвестная схема классов E5 в {meta_path}")
        prefix = meta.get("prefix")
        max_length = meta.get("max_length")
        if (
            not isinstance(prefix, str)
            or type(max_length) is not int
            or max_length <= 0
            or meta.get("pooling") != "masked_mean"
        ):
            raise ValueError(f"Неверные prefix, max_length или pooling в {meta_path}")

        # Импорт отложен: правила и преобразование оценок работают без ML-пакетов.
        try:
            import torch
            from transformers import AutoModel, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError("Для инференса E5 нужны torch и transformers") from exc

        try:
            tokenizer = AutoTokenizer.from_pretrained(
                encoder_dir, local_files_only=True
            )
            encoder = AutoModel.from_pretrained(encoder_dir, local_files_only=True)
            encoder = encoder.to("cpu").eval()
        except (OSError, RuntimeError, ValueError) as exc:
            raise RuntimeError(
                f"Не удалось загрузить локальный encoder E5: {encoder_dir}: {exc}"
            ) from exc
        head = torch.nn.Linear(encoder.config.hidden_size, len(actions), device="cpu")
        try:
            head.load_state_dict(
                torch.load(head_path, map_location="cpu", weights_only=True)
            )
        except (OSError, RuntimeError, TypeError, ValueError, UnpicklingError) as exc:
            raise RuntimeError(
                f"Не удалось загрузить совместимую голову E5: {head_path}: {exc}"
            ) from exc

        self._inference_mode = torch.inference_mode
        self._tokenizer = tokenizer
        self._encoder = encoder
        self._head = head.eval()
        self._actions = tuple(actions)
        self._prefix = prefix
        self._max_length = max_length

    def __call__(self, text: str) -> dict[str, float]:
        with self._inference_mode():
            tokens = self._tokenizer(
                self._prefix + text,
                return_tensors="pt",
                truncation=True,
                max_length=self._max_length,
            ).to("cpu")
            vectors = self._encoder(**tokens).last_hidden_state
            mask = tokens["attention_mask"].unsqueeze(-1)
            pooled = (vectors * mask).sum(dim=1) / mask.sum(dim=1)
            scores = self._head(pooled)[0].softmax(dim=0).tolist()
        return dict(zip(self._actions, scores, strict=True))


class E5ToolRouter:
    """Вызывается с RouterInput так же, как роутер на правилах."""

    def __init__(self, model_dir: Path | str, app_versions: Mapping[str, str]) -> None:
        self.scorer = E5Scorer(model_dir)
        self._app_versions = dict(app_versions)

    def __call__(self, data: RouterInput) -> RouteDecision:
        return build_e5_decision(self.scorer(data.text), self._app_versions)


def build_e5_router() -> E5ToolRouter:
    app_versions = load_app_versions(MANIFESTS_DIR)
    return E5ToolRouter(E5_MODEL_DIR, app_versions)
