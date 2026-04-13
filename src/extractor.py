import logging
from pathlib import Path
from typing import Dict, Union
from docx import Document

logger = logging.getLogger(__name__)


def _extract_tables(tables, parts: list) -> None:
    """Recursively extract text from tables, including nested tables."""
    for table in tables:
        for row in table.rows:
            row_cells = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    row_cells.append(cell_text)
                # Recurse into nested tables inside this cell
                if cell.tables:
                    _extract_tables(cell.tables, parts)
            if row_cells:
                parts.append(" | ".join(row_cells))


def extract_text_from_docx(path: Path) -> str:
    """Extract all text from a DOCX file (paragraphs + tables, including nested)."""
    doc = Document(str(path))
    parts = []

    # Extract paragraphs
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    # Extract tables (including nested)
    _extract_tables(doc.tables, parts)

    return "\n".join(parts)


def extract_documents(folder_path: Union[str, Path]) -> Dict[str, str]:
    """Walk folder recursively, extract text from all DOCX files.

    Returns dict: {relative_filename: extracted_text}
    Files that fail to read are logged and excluded from the result.
    """
    folder = Path(folder_path)
    results = {}

    for docx_file in sorted(folder.rglob("*.docx")):
        relative_name = str(docx_file.relative_to(folder))
        try:
            text = extract_text_from_docx(docx_file)
            results[relative_name] = text
        except Exception as exc:
            logger.error("Не удалось прочитать файл %s: %s", docx_file, exc)
            # Do NOT include error text in results — it would pollute the API prompt

    return results
