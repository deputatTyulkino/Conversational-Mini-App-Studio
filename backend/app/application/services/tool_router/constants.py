"""Общие константы роутера.

Вынесены в отдельный модуль, чтобы rules.py и tool_router_service.py
импортировали их отсюда, а не друг из друга: иначе при подключении правил
в build_tool_router получится циклический импорт.

NONE_CLASS — класс «никакое приложение не нужно, ответить обычным текстом».
"""

from pathlib import Path

NONE_CLASS = "none"
BACKEND_ROOT = Path(__file__).resolve().parents[4]
MANIFESTS_DIR = BACKEND_ROOT / "manifests"
E5_MODEL_DIR = BACKEND_ROOT / "data" / "router" / "models" / "e5-aug-v1"
