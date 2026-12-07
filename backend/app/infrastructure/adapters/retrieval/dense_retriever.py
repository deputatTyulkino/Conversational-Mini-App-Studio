from collections.abc import Mapping, Sequence
from uuid import UUID

import numpy as np
from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.interfaces.retriever.retriever_dto import RankedHit
from app.domain.interfaces.retriever.retriever_interface import IRetriever
from app.domain.interfaces.text_embedder.text_embedder_interface import ITextEmbedder
from app.infrastructure.adapters.retrieval.ranking import top_hits
from numpy.typing import NDArray


def _normalize(matrix: NDArray[np.float32]) -> NDArray[np.float32]:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.clip(norms, 1e-12, None)


class DenseRetriever(IRetriever):
    def __init__(self, embedder: ITextEmbedder):
        self._embedder = embedder
        self._ids: list[UUID] = []
        self._matrix: NDArray[np.float32] = np.zeros((0, 0), dtype=np.float32)

    @property
    def name(self) -> str:
        return "dense"

    def index(
        self,
        fragments: Sequence[FragmentDomain],
        vectors: Mapping[UUID, list[float]] | None = None,
    ) -> None:
        dimension = self._embedder.dimension
        known = {
            fragment_id: vector
            for fragment_id, vector in (vectors or {}).items()
            if len(vector) == dimension
        }
        missing = [fragment for fragment in fragments if fragment.id not in known]
        computed: dict[UUID, list[float]] = {}
        if missing:
            embedded = self._embedder.embed([fragment.text for fragment in missing])
            computed = {
                fragment.id: vector
                for fragment, vector in zip(missing, embedded, strict=True)
            }

        rows = [
            known[fragment.id] if fragment.id in known else computed[fragment.id]
            for fragment in fragments
        ]
        self._ids = [fragment.id for fragment in fragments]
        if rows:
            self._matrix = _normalize(np.asarray(rows, dtype=np.float32))
        else:
            self._matrix = np.zeros((0, 0), dtype=np.float32)

    def search(self, query: str, top_k: int) -> list[RankedHit]:
        if top_k <= 0 or not self._ids:
            return []
        vector = _normalize(
            np.asarray(self._embedder.embed([query]), dtype=np.float32)
        )[0]
        scores = self._matrix @ vector
        return top_hits(self._ids, scores, top_k)
