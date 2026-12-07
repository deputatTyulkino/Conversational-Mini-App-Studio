import re
from collections.abc import Sequence
from uuid import UUID

from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.interfaces.evidence_selector.evidence_selector_interface import (
    IEvidenceSelector,
)
from app.infrastructure.nlp.noise import NOISE_RE

_CAPTION_RE = re.compile(
    r"^(?:рис\.|рисунок|табл\.|таблица)\s*\d+(?:\.\d+)*\s*[.:]",
    re.IGNORECASE,
)
_LEADER_RE = re.compile(r"\.{4,}|…{2,}")


class RuleBasedEvidenceSelector(IEvidenceSelector):
    def __init__(self, min_words: int = 4):
        self._min_words = min_words

    def select(self, fragments: Sequence[FragmentDomain]) -> list[FragmentDomain]:
        seen: set[tuple[UUID, str]] = set()
        selected: list[FragmentDomain] = []
        for fragment in fragments:
            text = fragment.text.strip()
            if self._is_noise(text):
                continue
            key = (fragment.source_id, " ".join(text.lower().split()))
            if key in seen:
                continue
            seen.add(key)
            selected.append(fragment)
        return selected

    def _is_noise(self, text: str) -> bool:
        return (
            len(text.split()) < self._min_words
            or text.endswith("?")
            or not any(ch.isalpha() for ch in text)
            or bool(NOISE_RE.search(text))
            or bool(_LEADER_RE.search(text))
            or bool(_CAPTION_RE.match(text))
        )
