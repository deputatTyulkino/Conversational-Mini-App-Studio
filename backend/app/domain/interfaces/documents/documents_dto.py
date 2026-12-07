from dataclasses import dataclass


@dataclass(frozen=True)
class ParsedBlock:
    paragraph_index: int
    text: str
    in_table: bool = False
    heading: str | None = None
    page: int | None = None
