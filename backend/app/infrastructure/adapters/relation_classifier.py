import threading
from collections.abc import Sequence
from dataclasses import dataclass

import torch
from app.domain.entities.research_board.enums import EvidenceRelation
from app.domain.interfaces.relation_classifier.relation_classifier_dto import (
    RelationPair,
    RelationPrediction,
)
from app.domain.interfaces.relation_classifier.relation_classifier_interface import (
    IRelationClassifier,
)
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    PreTrainedModel,
    PreTrainedTokenizerBase,
)

_LABEL_TO_RELATION: dict[str, EvidenceRelation | None] = {
    "entailment": EvidenceRelation.SUPPORTS,
    "contradiction": EvidenceRelation.CONTRADICTS,
    "neutral": None,
}


@dataclass(frozen=True)
class _Loaded:
    tokenizer: PreTrainedTokenizerBase
    model: PreTrainedModel
    labels: tuple[str, ...]


class RubertNliClassifier(IRelationClassifier):
    def __init__(
        self,
        model_name: str = "cointegrated/rubert-base-cased-nli-threeway",
        device: str | None = None,
        batch_size: int = 16,
        max_length: int = 256,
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

    def classify(self, pairs: Sequence[RelationPair]) -> list[RelationPrediction]:
        if not pairs:
            return []
        loaded = self._load()
        order = sorted(
            range(len(pairs)),
            key=lambda i: len(pairs[i].premise) + len(pairs[i].hypothesis),
        )
        by_index: dict[int, RelationPrediction] = {}
        for offset in range(0, len(order), self._batch_size):
            indices = order[offset : offset + self._batch_size]
            batch = [pairs[i] for i in indices]
            for index, prediction in zip(indices, self._predict(loaded, batch)):
                by_index[index] = prediction
        return [by_index[i] for i in range(len(pairs))]

    def _predict(
        self, loaded: _Loaded, batch: list[RelationPair]
    ) -> list[RelationPrediction]:
        inputs = loaded.tokenizer(
            [pair.premise for pair in batch],
            [pair.hypothesis for pair in batch],
            padding=True,
            truncation=True,
            max_length=self._max_length,
            return_tensors="pt",
        ).to(self._device)
        with torch.inference_mode():
            logits = loaded.model(**inputs).logits
        rows = torch.softmax(logits, dim=-1).cpu().tolist()
        return [self._to_prediction(loaded.labels, row) for row in rows]

    @staticmethod
    def _to_prediction(labels: tuple[str, ...], row: list[float]) -> RelationPrediction:
        best = max(range(len(row)), key=row.__getitem__)
        return RelationPrediction(
            relation=_LABEL_TO_RELATION[labels[best]],
            confidence=row[best],
            probabilities=dict(zip(labels, row)),
        )

    def _load(self) -> _Loaded:
        loaded = self._loaded
        if loaded is None:
            with self._lock:
                loaded = self._loaded
                if loaded is None:
                    tokenizer = AutoTokenizer.from_pretrained(self._model_name)
                    model = (
                        AutoModelForSequenceClassification.from_pretrained(
                            self._model_name
                        )
                        .to(self._device)
                        .eval()
                    )
                    labels = tuple(
                        model.config.id2label[i].lower()
                        for i in range(model.config.num_labels)
                    )
                    if set(labels) != set(_LABEL_TO_RELATION):
                        raise ValueError(f"Неожиданные метки NLI-модели: {labels}")
                    loaded = _Loaded(tokenizer=tokenizer, model=model, labels=labels)
                    self._loaded = loaded
        return loaded
