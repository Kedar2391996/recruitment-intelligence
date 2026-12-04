
import re

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader
from docx import Document


@dataclass(frozen=True)
class DocumentSection:
    section_title: str | None
    text: str
    page_number: int | None = None


class DocumentParser:

    def parse(
        self,
        file_path: str | Path,
    ) -> list[DocumentSection]:

        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"Document not found: {path}"
            )

        extension = path.suffix.lower()

        if extension == ".md":
            sections = self._parse_markdown(path)

        elif extension == ".pdf":
            sections = self._parse_pdf(path)

        elif extension == ".docx":
            sections = self._parse_docx(path)

        else:
            raise ValueError(
                f"Unsupported document format: {extension}"
            )

        sections = [
            section
            for section in sections
            if section.text.strip()
        ]

        if not sections:
            raise ValueError(
                f"No extractable content found: {path}"
            )

        return sections

    def _parse_markdown(
        self,
        path: Path,
    ) -> list[DocumentSection]:

        content = path.read_text(
            encoding="utf-8-sig"
        )

        sections = []
        current_title = None
        current_lines = []
        heading_stack = []

        def flush():
            text = "\n".join(
                current_lines
            ).strip()

            if text:
                sections.append(
                    DocumentSection(
                        section_title=current_title,
                        text=text,
                    )
                )

        for line in content.splitlines():

            heading = re.match(
                r"^(#{1,6})\s+(.+?)\s*$",
                line,
            )

            if heading:
                flush()
                current_lines = []

                level = len(heading.group(1))
                title = heading.group(2).strip()

                while (
                    heading_stack
                    and heading_stack[-1][0] >= level
                ):
                    heading_stack.pop()

                heading_stack.append(
                    (level, title)
                )

                current_title = " > ".join(
                    item[1]
                    for item in heading_stack
                )

            else:
                current_lines.append(line)

        flush()

        return sections

    def _parse_pdf(
        self,
        path: Path,
    ) -> list[DocumentSection]:

        reader = PdfReader(path)

        sections = []

        for page_number, page in enumerate(
            reader.pages,
            start=1,
        ):

            text = (
                page.extract_text() or ""
            ).strip()

            if text:
                sections.append(
                    DocumentSection(
                        section_title=f"Page {page_number}",
                        text=text,
                        page_number=page_number,
                    )
                )

        return sections

    def _parse_docx(
        self,
        path: Path,
    ) -> list[DocumentSection]:

        document = Document(path)

        sections = []
        current_title = None
        current_lines = []

        def flush():
            text = "\n".join(
                current_lines
            ).strip()

            if text:
                sections.append(
                    DocumentSection(
                        section_title=current_title,
                        text=text,
                    )
                )

        for paragraph in document.paragraphs:

            text = paragraph.text.strip()

            if not text:
                continue

            style_name = (
                paragraph.style.name
                if paragraph.style
                else ""
            )

            if style_name.startswith("Heading"):

                flush()
                current_lines = []
                current_title = text

            else:
                current_lines.append(text)

        flush()

        return sections
