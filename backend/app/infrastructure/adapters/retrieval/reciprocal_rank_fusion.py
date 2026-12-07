from collections.abc import Mapping, Sequence
from uuid import UUID

from app.domain.interfaces.rank_fusion.rank_fusion_dto import FusedHit
from app.domain.interfaces.rank_fusion.rank_fusion_interface import IRankFusion
from app.domain.interfaces.retriever.retriever_dto import RankedHit


class ReciprocalRankFusion(IRankFusion):
    def __init__(self, k: int = 60):
        self._k = k

    def fuse(
        self, rankings: Mapping[str, Sequence[RankedHit]], top_k: int
    ) -> list[FusedHit]:
        fused: dict[UUID, float] = {}
        raw: dict[UUID, dict[str, float]] = {}
        for name, hits in rankings.items():
            seen: set[UUID] = set()
            rank = 0
            for hit in hits:
                if hit.fragment_id in seen:
                    continue
                seen.add(hit.fragment_id)
                rank += 1
                fused[hit.fragment_id] = fused.get(hit.fragment_id, 0.0) + 1.0 / (
                    self._k + rank
                )
                raw.setdefault(hit.fragment_id, {})[name] = hit.score

        ordered = sorted(fused, key=fused.__getitem__, reverse=True)[: max(top_k, 0)]
        return [
            FusedHit(fid, fused[fid], {**raw[fid], "rrf": fused[fid]})
            for fid in ordered
        ]
