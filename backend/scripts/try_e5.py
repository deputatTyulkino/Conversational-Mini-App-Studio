import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]


def main() -> None:
    if not __package__:
        sys.path.insert(0, str(BACKEND_DIR))

    from app.application.schemas.tool_router.tool_router_schema import RouteStatus
    from app.application.services.tool_router.e5 import E5Scorer, build_e5_decision
    from app.application.services.tool_router.tool_router_service import (
        MANIFESTS_DIR,
        load_app_versions,
        rank,
    )

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--model-dir",
        type=Path,
        default=BACKEND_DIR / "data/router/models/e5-aug-v1",
    )
    folder = parser.parse_args().model_dir.resolve()
    print(f"Модель: {folder}", flush=True)
    app_versions = load_app_versions(MANIFESTS_DIR)
    scorer = E5Scorer(folder)
    while True:
        try:
            text = input("Запрос (Enter — выход): ").strip()
        except EOFError:
            break
        if not text:
            break
        scores = scorer(text)
        for position, (action, score) in enumerate(rank(scores)[:3], start=1):
            print(f"{position}. {action}  {score:.1%}")
        decision = build_e5_decision(scores, app_versions)
        if decision.status is RouteStatus.CONFIRMATION_REQUIRED:
            print(f"Запросить подтверждение: открыть {decision.app_id}?")
        elif decision.status is RouteStatus.MATCHED:
            print(f"Открыть: {decision.app_id}")
        elif decision.status is RouteStatus.AMBIGUOUS:
            apps = ", ".join(candidate.app_id for candidate in decision.candidates)
            print(f"Предложить выбор: {apps}")
        else:
            print("Остаться в чате")


if __name__ == "__main__":
    main()
