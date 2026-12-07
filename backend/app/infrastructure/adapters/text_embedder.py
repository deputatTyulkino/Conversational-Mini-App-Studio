import threading
from collections.abc import Sequence
from dataclasses import dataclass

import torch
from app.domain.interfaces.text_embedder.text_embedder_interface import ITextEmbedder
from transformers import (
    AutoModel,
    AutoTokenizer,
    PreTrainedModel,
    PreTrainedTokenizerBase,
)


@dataclass(frozen=True)
class _Loaded:
    tokenizer: PreTrainedTokenizerBase
    model: PreTrainedModel


class RubertTinyEmbedder(ITextEmbedder):
    def __init__(
        self,
        model_name: str = "cointegrated/rubert-tiny2",
        device: str | None = None,
        batch_size: int = 32,
        max_length: int = 128,
    ):
        self._model_name = model_name
        self._device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._batch_size = batch_size
        self._max_length = max_length
        self._loaded: _Loaded | None = None
        self._lock = threading.Lock()

    @property
    def name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return self._load().model.config.hidden_size

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        loaded = self._load()
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        vectors: list[list[float]] = [[] for _ in texts]
        for offset in range(0, len(order), self._batch_size):
            indices = order[offset : offset + self._batch_size]
            batch = [texts[i] for i in indices]
            for index, vector in zip(indices, self._encode(loaded, batch)):
                vectors[index] = vector
        return vectors

    def _load(self) -> _Loaded:
        loaded = self._loaded
        if loaded is None:
            with self._lock:
                loaded = self._loaded
                if loaded is None:
                    loaded = _Loaded(
                        tokenizer=AutoTokenizer.from_pretrained(self._model_name),
                        model=AutoModel.from_pretrained(self._model_name)
                        .to(self._device)
                        .eval(),
                    )
                    self._loaded = loaded
        return loaded

    def _encode(self, loaded: _Loaded, batch: list[str]) -> list[list[float]]:
        inputs = loaded.tokenizer(
            batch,
            padding=True,
            truncation=True,
            max_length=self._max_length,
            return_tensors="pt",
        ).to(self._device)
        with torch.inference_mode():
            hidden = loaded.model(**inputs).last_hidden_state[:, 0]
        return torch.nn.functional.normalize(hidden, p=2, dim=1).cpu().tolist()
