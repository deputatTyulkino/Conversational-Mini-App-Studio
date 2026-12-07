import math
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from uuid import UUID

import numpy as np
from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.interfaces.retriever.retriever_dto import RankedHit
from app.domain.interfaces.retriever.retriever_interface import IRetriever
from app.infrastructure.adapters.retrieval.ranking import top_hits
from app.infrastructure.nlp.lemma_tokenizer import LemmaTokenizer
from numpy.typing import NDArray


class Bm25Retriever(IRetriever):
    def __init__(
        self,
        tokenizer: Callable[[str], list[str]] | None = None,
        k1: float = 1.5,
        b: float = 0.75,
    ):
        self._tokenize = tokenizer or LemmaTokenizer()
        self._k1 = k1
        self._b = b
        self._ids: list[UUID] = []
        self._lengths: NDArray[np.float64] = np.zeros(0)
        self._avg_length = 0.0
        self._postings: dict[str, tuple[NDArray[np.intp], NDArray[np.float64]]] = {}
        self._idf: dict[str, float] = {}

    @property
    def name(self) -> str:
        return "bm25"

    def index(
        self,
        fragments: Sequence[FragmentDomain],
        vectors: Mapping[UUID, list[float]] | None = None,
    ) -> None:
        ids: list[UUID] = []
        lengths: list[int] = []
        raw: dict[str, tuple[list[int], list[int]]] = {}
        for position, fragment in enumerate(fragments):
            counts = Counter(self._tokenize(fragment.text))
            ids.append(fragment.id)
            lengths.append(sum(counts.values()))
            for term, frequency in counts.items():
                docs, freqs = raw.setdefault(term, ([], []))
                docs.append(position)
                freqs.append(frequency)

        total = len(ids)
        self._ids = ids
        self._lengths = np.asarray(lengths, dtype=np.float64)
        self._avg_length = float(self._lengths.mean()) if total else 0.0
        self._postings = {
            term: (
                np.asarray(docs, dtype=np.intp),
                np.asarray(freqs, dtype=np.float64),
            )
            for term, (docs, freqs) in raw.items()
        }
        self._idf = {
            term: math.log(1.0 + (total - len(docs) + 0.5) / (len(docs) + 0.5))
            for term, (docs, _) in raw.items()
        }

    def search(self, query: str, top_k: int) -> list[RankedHit]:
        if top_k <= 0 or not self._ids:
            return []
        scores = np.zeros(len(self._ids), dtype=np.float64)
        length_norm = self._k1 * (
            1.0 - self._b + self._b * self._lengths / (self._avg_length or 1.0)
        )
        for term in set(self._tokenize(query)):
            posting = self._postings.get(term)
            if posting is None:
                continue
            docs, freqs = posting
            scores[docs] += (
                self._idf[term] * freqs * (self._k1 + 1.0) / (freqs + length_norm[docs])
            )
        return top_hits(self._ids, scores, top_k, positive_only=True)
