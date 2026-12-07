from collections.abc import Callable, Sequence
from uuid import UUID, uuid4

from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.interfaces.documents.documents_dto import ParsedBlock
from app.domain.interfaces.documents.splitter_interface import IFragmentSplitter
from razdel import sentenize


class RazdelFragmentSplitter(IFragmentSplitter):
    def __init__(
        self,
        min_alnum: int = 3,
        id_factory: Callable[[], UUID] = uuid4,
    ):
        self._min_alnum = min_alnum
        self._id_factory = id_factory

    def split(
        self, source_id: UUID, blocks: Sequence[ParsedBlock]
    ) -> list[FragmentDomain]:
        fragments: list[FragmentDomain] = []
        for block in blocks:
            for start, end in self._spans(block):
                fragments.append(
                    FragmentDomain(
                        id=self._id_factory(),
                        source_id=source_id,
                        order=len(fragments),
                        paragraph_index=block.paragraph_index,
                        heading=block.heading,
                        start=start,
                        end=end,
                        text=block.text[start:end],
                        page=block.page,
                    )
                )
        return fragments

    def _spans(self, block: ParsedBlock) -> list[tuple[int, int]]:
        text = block.text
        if not text.strip():
            return []
        if block.in_table:
            return [(len(text) - len(text.lstrip()), len(text.rstrip()))]
        spans = [(item.start, item.stop) for item in sentenize(text)]
        return self._merge_tiny(text, spans)

    def _merge_tiny(
        self, text: str, spans: list[tuple[int, int]]
    ) -> list[tuple[int, int]]:
        merged: list[tuple[int, int]] = []
        carry: int | None = None
        tail = 0
        for start, stop in spans:
            if carry is not None:
                start = carry
                carry = None
            if self._is_tiny(text[start:stop]):
                carry = start
                tail = stop
                continue
            merged.append((start, stop))
        if carry is not None and merged:
            merged[-1] = (merged[-1][0], tail)
        return merged

    def _is_tiny(self, fragment: str) -> bool:
        return sum(1 for ch in fragment if ch.isalnum()) < self._min_alnum
