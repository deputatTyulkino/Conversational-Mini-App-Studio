from collections.abc import Sequence
from uuid import UUID

import numpy as np
from app.domain.interfaces.retriever.retriever_dto import RankedHit
from numpy.typing import NDArray


def top_hits(
    ids: Sequence[UUID],
    scores: NDArray[np.floating],
    top_k: int,
    *,
    positive_only: bool = False,
) -> list[RankedHit]:
    if positive_only:
        candidates = np.flatnonzero(scores > 0)
    else:
        candidates = np.arange(len(scores))
    if candidates.size == 0:
        return []
    if candidates.size > top_k:
        part = np.argpartition(-scores[candidates], top_k - 1)[:top_k]
        candidates = candidates[part]
    order = candidates[np.argsort(-scores[candidates], kind="stable")]
    return [RankedHit(ids[i], float(scores[i])) for i in order]
