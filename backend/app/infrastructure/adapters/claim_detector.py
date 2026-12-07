import re
import threading
from collections.abc import Sequence
from dataclasses import dataclass

import pymorphy3
from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.interfaces.claim_detector.claim_detector_dto import ClaimCandidate
from app.domain.interfaces.claim_detector.claim_detector_interface import IClaimDetector
from app.infrastructure.nlp.noise import NOISE_RE
from natasha import Doc, NewsEmbedding, NewsNERTagger, Segmenter
from razdel import tokenize

WEIGHT_NUMBER = 2.0
WEIGHT_YEAR = 0.5
WEIGHT_COMPARISON = 1.5
WEIGHT_CAUSE = 1.5
WEIGHT_REPORTING = 1.5
WEIGHT_ENTITY = 1.0
WEIGHT_HEDGE = -0.5

COMPARISON_LEMMAS = frozenset(
    {
        "расти",
        "вырасти",
        "возрасти",
        "рост",
        "упасть",
        "падение",
        "снизиться",
        "снижаться",
        "снижение",
        "увеличиться",
        "увеличиваться",
        "увеличение",
        "уменьшиться",
        "уменьшаться",
        "уменьшение",
        "сократиться",
        "сокращаться",
        "повыситься",
        "понизиться",
        "превысить",
        "превышать",
        "составить",
        "составлять",
        "достигнуть",
        "достигать",
        "удвоиться",
    }
)
COMPARISON_FORMS = frozenset(
    {
        "больше",
        "меньше",
        "выше",
        "ниже",
        "чаще",
        "реже",
        "быстрее",
        "медленнее",
        "лучше",
        "хуже",
    }
)
CAUSE_LEMMAS = frozenset(
    {
        "поэтому",
        "следовательно",
        "вследствие",
        "приводить",
        "привести",
        "способствовать",
        "обусловить",
        "обусловливать",
        "из-за",
        "благодаря",
        "причина",
        "влиять",
        "повлиять",
        "зависеть",
    }
)
REPORTING_LEMMAS = frozenset(
    {
        "показать",
        "показывать",
        "свидетельствовать",
        "доказать",
        "подтвердить",
        "подтверждать",
        "выявить",
        "установить",
        "обнаружить",
        "продемонстрировать",
    }
)
HEDGE_LEMMAS = frozenset(
    {"возможно", "вероятно", "предположительно", "якобы", "видимо"}
)

_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")
_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
_CITATION_RE = re.compile(r"\[\d+(?:\s*[,–-]\s*\d+)*\]")
_REFERENCE_RE = re.compile(
    r"\b(?:рис\.|рисун\w+|табл\.|таблиц\w+|разд\.|раздел\w*|п\.|пункт\w*"
    r"|стр\.|страниц\w*|глав\w*|формул\w*)\s*\d+(?:\.\d+)*",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class _Nlp:
    morph: pymorphy3.MorphAnalyzer
    segmenter: Segmenter
    ner_tagger: NewsNERTagger


class ClaimDetector(IClaimDetector):
    def __init__(
        self,
        threshold: float = 1.5,
        min_words: int = 5,
        saturation: float = 4.0,
    ):
        self._threshold = threshold
        self._min_words = min_words
        self._saturation = saturation
        self._nlp: _Nlp | None = None
        self._lock = threading.Lock()
        self._lemma_cache: dict[str, str] = {}

    @property
    def name(self) -> str:
        return "heuristic-v1"

    def detect(self, fragments: Sequence[FragmentDomain]) -> list[ClaimCandidate]:
        candidates: list[ClaimCandidate] = []
        for fragment in fragments:
            score = self.score(fragment.text)
            if score >= self._threshold:
                candidates.append(
                    ClaimCandidate(
                        fragment=fragment,
                        confidence=min(1.0, score / self._saturation),
                    )
                )
        return candidates

    def score(self, text: str) -> float:
        text = text.strip()
        if self._is_noise(text):
            return 0.0

        nlp = self._load()
        cleaned = _REFERENCE_RE.sub(" ", _CITATION_RE.sub(" ", text))
        forms, lemmas = self._tokens(nlp, text)

        score = 0.0
        if _NUMBER_RE.search(cleaned):
            score += WEIGHT_NUMBER
        if _YEAR_RE.search(cleaned):
            score += WEIGHT_YEAR
        if lemmas & COMPARISON_LEMMAS or forms & COMPARISON_FORMS:
            score += WEIGHT_COMPARISON
        if lemmas & CAUSE_LEMMAS:
            score += WEIGHT_CAUSE
        if lemmas & REPORTING_LEMMAS:
            score += WEIGHT_REPORTING
        if lemmas & HEDGE_LEMMAS:
            score += WEIGHT_HEDGE
        if score + WEIGHT_ENTITY >= self._threshold and self._has_entity(nlp, text):
            score += WEIGHT_ENTITY
        return score

    def _is_noise(self, text: str) -> bool:
        return (
            len(text.split()) < self._min_words
            or text.endswith("?")
            or bool(NOISE_RE.search(text))
        )

    def _tokens(self, nlp: _Nlp, text: str) -> tuple[set[str], set[str]]:
        forms: set[str] = set()
        lemmas: set[str] = set()
        for token in tokenize(text):
            word = token.text.lower()
            if not any(ch.isalpha() for ch in word):
                continue
            forms.add(word)
            lemma = self._lemma_cache.get(word)
            if lemma is None:
                lemma = nlp.morph.parse(word)[0].normal_form
                self._lemma_cache[word] = lemma
            lemmas.add(lemma)
        return forms, lemmas

    @staticmethod
    def _has_entity(nlp: _Nlp, text: str) -> bool:
        doc = Doc(text)
        doc.segment(nlp.segmenter)
        doc.tag_ner(nlp.ner_tagger)
        return bool(doc.spans)

    def _load(self) -> _Nlp:
        nlp = self._nlp
        if nlp is None:
            with self._lock:
                nlp = self._nlp
                if nlp is None:
                    nlp = _Nlp(
                        morph=pymorphy3.MorphAnalyzer(),
                        segmenter=Segmenter(),
                        ner_tagger=NewsNERTagger(NewsEmbedding()),
                    )
                    self._nlp = nlp
        return nlp
