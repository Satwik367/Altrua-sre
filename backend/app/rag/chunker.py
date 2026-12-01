"""Text chunker for runbook documents.

Splits runbook content into meaningful chunks based on Markdown sections,
preserving source attribution.
"""

from dataclasses import dataclass


@dataclass
class Chunk:
    """A chunk of runbook text with source attribution."""

    source_file: str
    section_title: str
    content: str


def chunk_markdown(filename: str, content: str, max_chunk_size: int = 1500) -> list[Chunk]:
    """Split a Markdown document into chunks by section headings.

    Each chunk retains its source filename and section title.
    If a section exceeds max_chunk_size, it is split at paragraph boundaries.

    Args:
        filename: Source filename for attribution.
        content: Raw Markdown content.
        max_chunk_size: Maximum characters per chunk.

    Returns:
        List of Chunk objects.
    """
    chunks: list[Chunk] = []
    lines = content.split("\n")

    current_title = "Introduction"
    current_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        # Detect section headings
        if stripped.startswith("## ") or stripped.startswith("# "):
            # Flush current section
            if current_lines:
                section_text = "\n".join(current_lines).strip()
                if section_text:
                    chunks.extend(
                        _split_large_chunk(filename, current_title, section_text, max_chunk_size)
                    )
            current_title = stripped.lstrip("#").strip()
            current_lines = []
        else:
            current_lines.append(line)

    # Flush final section
    if current_lines:
        section_text = "\n".join(current_lines).strip()
        if section_text:
            chunks.extend(
                _split_large_chunk(filename, current_title, section_text, max_chunk_size)
            )

    return chunks


def _split_large_chunk(
    filename: str, title: str, text: str, max_size: int
) -> list[Chunk]:
    """Split a large text block into smaller chunks at paragraph boundaries."""
    if len(text) <= max_size:
        return [Chunk(source_file=filename, section_title=title, content=text)]

    chunks: list[Chunk] = []
    paragraphs = text.split("\n\n")
    current_text = ""

    for para in paragraphs:
        if len(current_text) + len(para) + 2 > max_size and current_text:
            chunks.append(
                Chunk(source_file=filename, section_title=title, content=current_text.strip())
            )
            current_text = para
        else:
            current_text = f"{current_text}\n\n{para}" if current_text else para

    if current_text.strip():
        chunks.append(
            Chunk(source_file=filename, section_title=title, content=current_text.strip())
        )

    return chunks
