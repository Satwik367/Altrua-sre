"""Runbook loader for the RAG system.

Loads and parses Markdown runbooks from a local directory.
"""

import glob
import logging
import os
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class RunbookDocument:
    """A loaded runbook document with metadata."""

    filename: str
    content: str
    title: str = ""


def load_runbooks(runbooks_dir: str) -> list[RunbookDocument]:
    """Load all Markdown runbooks from a directory.

    Args:
        runbooks_dir: Path to the directory containing .md files.

    Returns:
        List of RunbookDocument objects with content and metadata.
    """
    documents: list[RunbookDocument] = []

    if not os.path.exists(runbooks_dir):
        logger.warning(f"Runbooks directory does not exist: {runbooks_dir}")
        return documents

    for filepath in sorted(glob.glob(os.path.join(runbooks_dir, "*.md"))):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            filename = os.path.basename(filepath)

            # Extract title from first heading
            title = ""
            for line in content.split("\n"):
                stripped = line.strip()
                if stripped.startswith("# "):
                    title = stripped[2:].strip()
                    break

            documents.append(
                RunbookDocument(
                    filename=filename,
                    content=content,
                    title=title or filename,
                )
            )
        except OSError as e:
            logger.error(f"Failed to load runbook {filepath}: {e}")

    logger.info(
        f"Loaded {len(documents)} runbooks from {runbooks_dir}",
        extra={"component": "rag_loader"},
    )
    return documents
