from abc import ABC, abstractmethod
from collections.abc import Sequence

from app.domain.interfaces.relation_classifier.relation_classifier_dto import (
    RelationPair,
    RelationPrediction,
)


class IRelationClassifier(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def classify(self, pairs: Sequence[RelationPair]) -> list[RelationPrediction]: ...
