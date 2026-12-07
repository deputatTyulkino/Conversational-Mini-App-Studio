import threading

import pymorphy3
from razdel import tokenize


class LemmaTokenizer:
    def __init__(self) -> None:
        self._morph: pymorphy3.MorphAnalyzer | None = None
        self._cache: dict[str, str] = {}
        self._lock = threading.Lock()

    def __call__(self, text: str) -> list[str]:
        morph = self._load()
        tokens: list[str] = []
        for token in tokenize(text):
            word = token.text.lower().replace("ё", "е")
            if not any(ch.isalnum() for ch in word):
                continue
            if len(word) == 1 and word.isalpha():
                continue
            lemma = self._cache.get(word)
            if lemma is None:
                has_letters = any(ch.isalpha() for ch in word)
                lemma = morph.parse(word)[0].normal_form if has_letters else word
                self._cache[word] = lemma
            tokens.append(lemma)
        return tokens

    def _load(self) -> pymorphy3.MorphAnalyzer:
        morph = self._morph
        if morph is None:
            with self._lock:
                morph = self._morph
                if morph is None:
                    morph = pymorphy3.MorphAnalyzer()
                    self._morph = morph
        return morph
