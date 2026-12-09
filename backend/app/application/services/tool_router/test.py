import resource
import sys
import time
from pathlib import Path
from uuid import uuid4

from app.application.schemas.tool_router.tool_router_schema import RouterInput
from app.application.services.tool_router.constants import E5_MODEL_DIR
from app.application.services.tool_router.e5 import build_e5_router


text = "Проверь утверждения документа по базе источников"
print(f"Результат: папка модели {Path(E5_MODEL_DIR).resolve()}")

router = build_e5_router()
started = time.perf_counter()
decision = router(
    RouterInput(chat_id=uuid4(), project_id=None, text=text, attachments=[])
)
elapsed = time.perf_counter() - started

print(f"Результат: {decision.model_dump(mode='json')}")
print(f"Время: {elapsed:.3f} с")

divisor = 1024 * 1024 if sys.platform == "darwin" else 1024
memory_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / divisor
print(f"Память: {memory_mb:.0f} МБ")