import io
from collections.abc import Iterator
from zipfile import BadZipFile

from app.domain.exceptions.document_reader import DocumentReadError
from app.domain.interfaces.documents.document_reader_interface import IDocumentReader
from app.domain.interfaces.documents.documents_dto import ParsedBlock
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml.ns import qn
from docx.table import Table, _Row
from docx.text.paragraph import Paragraph


class DocumentReader(IDocumentReader):
    _INVISIBLE = dict.fromkeys(map(ord, "\u00ad\u200b\u200c\u200d\ufeff"))
    _HEADING_PREFIXES = ("heading", "заголовок")

    def _clean(self, text: str) -> str:
        return " ".join(text.translate(self._INVISIBLE).split())

    def _is_heading(self, paragraph: Paragraph) -> bool:
        style = paragraph.style
        name = style.name.lower() if style is not None and style.name else ""
        return name.startswith(self._HEADING_PREFIXES) or name == "title"

    def _row_cells(self, row: _Row) -> list[str]:
        result: list[str] = []
        previous = None
        for cell in row.cells:
            result.append("" if cell._tc is previous else self._clean(cell.text))
            previous = cell._tc
        return result

    def _table_rows(self, table: Table) -> Iterator[str]:
        rows = [self._row_cells(row) for row in table.rows]
        rows = [cells for cells in rows if any(cells)]
        if not rows:
            return

        if len(rows) == 1:
            yield "; ".join(value for value in rows[0] if value)
            return

        header, body = rows[0], rows[1:]
        for cells in body:
            parts: list[str] = []
            for index, value in enumerate(cells):
                if not value:
                    continue
                name = header[index] if index < len(header) else ""
                parts.append(f"{name}: {value}" if name and name != value else value)
            if parts:
                yield "; ".join(parts)

    def supports(self, extension: str) -> bool:
        return extension.lower().lstrip(".") == "docx"

    def read(self, content: bytes) -> list[ParsedBlock]:
        try:
            document = Document(io.BytesIO(content))
        except (PackageNotFoundError, BadZipFile, KeyError) as exc:
            raise DocumentReadError("Файл не является корректным docx") from exc

        blocks: list[ParsedBlock] = []
        heading: str | None = None

        for child in document.element.body.iterchildren():
            if child.tag == qn("w:p"):
                paragraph = Paragraph(child, document)
                text = self._clean(paragraph.text)
                if not text:
                    continue
                if self._is_heading(paragraph):
                    heading = text
                    continue
                blocks.append(
                    ParsedBlock(paragraph_index=len(blocks), text=text, heading=heading)
                )
            elif child.tag == qn("w:tbl"):
                for text in self._table_rows(Table(child, document)):
                    blocks.append(
                        ParsedBlock(
                            paragraph_index=len(blocks),
                            text=text,
                            in_table=True,
                            heading=heading,
                        )
                    )
        return blocks
