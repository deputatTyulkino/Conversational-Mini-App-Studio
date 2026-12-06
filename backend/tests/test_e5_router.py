import sys
from pathlib import Path
from uuid import uuid4

import pytest
from app.application.schemas.tool_router.tool_router_schema import (
    RouteDecision,
    RouteFallbackReason,
    RouterInput,
    RouteStatus,
)
from app.application.services.tool_router import e5
from pydantic import ValidationError
from scripts import try_e5

VERSIONS = {
    "data_explorer": "2.0.0",
    "project_planner": "3.1.0",
    "research_board": "1.0.0",
}


def action_scores(overrides: dict[str, float]) -> dict[str, float]:
    return dict.fromkeys(e5.E5_ACTIONS, 0.0) | overrides


def test_e5_matched_uses_manifest_version() -> None:
    decision = e5.build_e5_decision(
        action_scores({"data_explorer": 0.92, "none": 0.08}), VERSIONS
    )
    assert decision.status is RouteStatus.MATCHED
    assert decision.app_id == "data_explorer"
    assert decision.manifest_version == "2.0.0"
    assert decision.confidence == 0.92
    assert decision.margin == pytest.approx(0.84)


def test_e5_ask_uses_exact_pair_and_single_app_scores() -> None:
    decision = e5.build_e5_decision(
        action_scores(
            {
                "ask:data_explorer+research_board": 0.45,
                "project_planner": 0.27,
                "research_board": 0.14,
                "data_explorer": 0.10,
                "none": 0.04,
            }
        ),
        VERSIONS,
    )
    assert decision.status is RouteStatus.AMBIGUOUS
    assert decision.app_id is None
    assert decision.confidence == 0.45
    assert decision.margin == pytest.approx(0.18)
    assert [
        (candidate.app_id, candidate.score) for candidate in decision.candidates
    ] == [
        ("research_board", 0.14),
        ("data_explorer", 0.10),
    ]


def test_e5_high_confidence_ask_still_offers_the_exact_pair() -> None:
    decision = e5.build_e5_decision(
        action_scores(
            {
                "ask:project_planner+research_board": 0.95,
                "data_explorer": 0.03,
                "project_planner": 0.015,
                "research_board": 0.005,
            }
        ),
        VERSIONS,
    )
    assert decision.status is RouteStatus.AMBIGUOUS
    assert decision.confidence == 0.95
    assert [candidate.app_id for candidate in decision.candidates] == [
        "project_planner",
        "research_board",
    ]


def test_e5_weak_none_is_no_match() -> None:
    decision = e5.build_e5_decision(
        action_scores(
            {
                "none": 0.24,
                "project_planner": 0.23,
                "research_board": 0.20,
                "data_explorer": 0.18,
                "ask:data_explorer+project_planner": 0.15,
            }
        ),
        VERSIONS,
    )
    assert decision.status is RouteStatus.NONE
    assert decision.fallback_reason is RouteFallbackReason.NO_MATCH
    assert decision.confidence == 0.24
    assert decision.margin == pytest.approx(0.01)


def test_e5_filters_disabled_app_and_its_pairs_before_argmax() -> None:
    decision = e5.build_e5_decision(
        action_scores(
            {
                "project_planner": 0.33,
                "ask:data_explorer+project_planner": 0.30,
                "data_explorer": 0.19,
                "ask:data_explorer+research_board": 0.12,
                "none": 0.06,
            }
        ),
        {"data_explorer": "2.0.0", "research_board": "1.0.0"},
    )
    assert decision.status is RouteStatus.CONFIRMATION_REQUIRED
    assert decision.app_id == "data_explorer"
    assert [candidate.app_id for candidate in decision.candidates] == ["data_explorer"]
    assert decision.confidence == 0.19
    assert decision.margin == pytest.approx(0.07)


def test_e5_none_has_zero_margin_if_no_app_is_enabled() -> None:
    decision = e5.build_e5_decision(
        action_scores({"project_planner": 0.90, "none": 0.10}), {}
    )
    assert decision.status is RouteStatus.NONE
    assert decision.confidence == 0.10
    assert decision.margin == 0
    assert decision.candidates == []


@pytest.mark.parametrize(
    ("score", "status"),
    [
        (0.8999, RouteStatus.CONFIRMATION_REQUIRED),
        (0.90, RouteStatus.CONFIRMATION_REQUIRED),
        (0.9001, RouteStatus.MATCHED),
    ],
)
@pytest.mark.parametrize("app_versions", [VERSIONS, {"project_planner": "3.1.0"}])
def test_e5_compares_raw_score_to_auto_open_threshold(
    score: float, status: RouteStatus, app_versions: dict[str, str]
) -> None:
    decision = e5.build_e5_decision(
        action_scores({"project_planner": score, "none": 1 - score}), app_versions
    )
    assert decision.status is status
    assert decision.confidence == score
    assert decision.margin == pytest.approx(score - (1 - score))
    assert decision.app_id == "project_planner"
    assert decision.manifest_version == "3.1.0"
    assert decision.params == {}
    assert decision.fallback_reason is None
    if status is RouteStatus.CONFIRMATION_REQUIRED:
        (candidate,) = decision.candidates
        assert candidate.app_id == decision.app_id
        assert candidate.score == score


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"app_id": None}, "app_id и manifest_version"),
        ({"manifest_version": None}, "app_id и manifest_version"),
        ({"candidates": []}, "ровно один кандидат"),
        (
            {"candidates": [{"app_id": "research_board", "score": 0.1}]},
            "ровно один кандидат",
        ),
        (
            {
                "candidates": [
                    {"app_id": "project_planner", "score": 0.852},
                    {"app_id": "research_board", "score": 0.1},
                ]
            },
            "ровно один кандидат",
        ),
        ({"params": {"title": "План"}}, "params"),
        ({"fallback_reason": "no_match"}, "fallback_reason"),
    ],
)
def test_route_decision_rejects_invalid_confirmation(
    overrides: dict[str, object], error: str
) -> None:
    data = {
        "status": "confirmation_required",
        "app_id": "project_planner",
        "manifest_version": "3.1.0",
        "confidence": 0.852,
        "candidates": [{"app_id": "project_planner", "score": 0.852}],
    }
    with pytest.raises(ValidationError, match=error):
        RouteDecision.model_validate(data | overrides)


def test_e5_router_passes_raw_text_and_returns_confirmation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[tuple[Path, str]] = []

    def fake_scorer(model_dir: Path):
        def score(text: str) -> dict[str, float]:
            seen.append((model_dir, text))
            return action_scores(
                {"research_board": 0.85, "ask:data_explorer+research_board": 0.15}
            )

        return score

    monkeypatch.setattr(e5, "E5Scorer", fake_scorer)
    text = "Ещё  ОТЧЁТ\nпо таблице?"
    model_dir = Path("model")
    router = e5.E5ToolRouter(model_dir, VERSIONS)
    decision = router(RouterInput(chat_id=uuid4(), project_id=None, text=text))
    assert seen == [(model_dir, text)]
    assert decision.status is RouteStatus.CONFIRMATION_REQUIRED
    assert decision.app_id == "research_board"
    assert decision.confidence == 0.85


def test_cli_prints_confirmation_after_top_three_using_one_inference(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    seen: list[str] = []

    def scorer(text: str) -> dict[str, float]:
        seen.append(text)
        return action_scores(
            {"project_planner": 0.852, "none": 0.10, "research_board": 0.048}
        )

    monkeypatch.setattr(e5, "E5Scorer", lambda _: scorer)
    monkeypatch.setattr(sys, "argv", ["try_e5.py", "--model-dir", "unused"])
    inputs = iter(("Расписание", ""))
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    try_e5.main()

    assert seen == ["Расписание"]
    lines = capsys.readouterr().out.splitlines()
    assert lines[1:] == [
        "1. project_planner  85.2%",
        "2. none  10.0%",
        "3. research_board  4.8%",
        "Запросить подтверждение: открыть project_planner?",
    ]
