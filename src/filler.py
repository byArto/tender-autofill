import re
import copy
from pathlib import Path
from typing import Dict, List
from docx import Document
from docx.table import _Row  # private API, used intentionally for row construction
from src.models import TenderData, PositionItem

# Mapping: placeholder keyword (literal string) → TenderData field name
# Keys are treated as literal strings and escaped before use in regex
PLACEHOLDER_MAP = {
    "Полное наименование участника": "full_name",
    "Краткое наименование участника": "short_name",
    "ИНН": "inn",
    "КПП": "kpp",
    "ОГРН": "ogrn",
    "Юридический адрес": "legal_address",
    "Почтовый адрес": "postal_address",
    "Расчетный счет": "checking_account",
    "Наименование банка": "bank_name",
    "Корреспондентский счет": "correspondent_account",
    "БИК": "bik",
    "Контактное лицо": "contact_person",
    "E-mail": "email",
    "Телефон": "phone",
    "Должность подписанта": "signatory_position",
    "ФИО подписанта": "signatory_name",
    "Предмет закупки": "purchase_subject",
    "Срок действия предложения": "offer_validity_days",
    "Дата в формате": "application_date",
    "Исх. номер заявки": "outgoing_number",
    "Итого без НДС": "total_without_vat",
    "Сумма НДС": "vat_amount",
    "Итого с НДС": "total_with_vat",
}

# Mapping for position-row placeholders (also literal strings)
POSITION_PLACEHOLDER_MAP = {
    "НМЦ за ед.": "nmc_per_unit",
    "Цена за ед. без НДС": "price_without_vat",
    "Кол-во": "quantity",
    "Сумма без НДС": "amount_without_vat",
}


def _get_value(data: TenderData, field_name: str) -> str:
    value = getattr(data, field_name, None)
    return str(value) if value is not None else ""


def _merge_runs_text(paragraph) -> str:
    """Return the full text of a paragraph by joining all runs."""
    return "".join(run.text for run in paragraph.runs)


def _replace_in_paragraph(paragraph, replacements: Dict[str, str]) -> bool:
    """Replace placeholders in paragraph, handling split runs.

    Preserves the formatting (font, bold, size, color) of the first run
    that contained content, applying it to the merged replacement text.
    Returns True if any replacement was made.
    """
    full_text = _merge_runs_text(paragraph)
    modified = False

    for pattern, value in replacements.items():
        if re.search(pattern, full_text, re.IGNORECASE):
            full_text = re.sub(pattern, value, full_text, flags=re.IGNORECASE)
            modified = True

    if modified:
        if paragraph.runs:
            # Preserve formatting of the first run; write all text into it
            first_run = paragraph.runs[0]
            first_run.text = full_text
            for run in paragraph.runs[1:]:
                run.text = ""
        else:
            paragraph.add_run(full_text)

    return modified


def _build_replacements(data: TenderData) -> Dict[str, str]:
    """Build compiled regex-pattern → value dict for all scalar fields.

    Keys in PLACEHOLDER_MAP are treated as literal strings and escaped
    before embedding in the bracket-matching regex, preventing metacharacter issues.
    """
    replacements = {}
    for keyword, field in PLACEHOLDER_MAP.items():
        value = _get_value(data, field)
        escaped = re.escape(keyword)
        full_pattern = r"\[([^\]]*" + escaped + r"[^\]]*)\]"
        replacements[full_pattern] = value
    return replacements


def _build_position_replacements(position: PositionItem, row_index: int) -> Dict[str, str]:
    """Build regex-pattern → value dict for a single position row."""
    pos_replacements = {}
    for keyword, field in POSITION_PLACEHOLDER_MAP.items():
        value = getattr(position, field, None) or ""
        escaped = re.escape(keyword)
        full_pattern = r"\[([^\]]*" + escaped + r"[^\]]*)\]"
        pos_replacements[full_pattern] = value

    # № (number) and name placeholders
    pos_replacements[r"\[([^\]]*№[^\]]*)\]"] = position.number or str(row_index)
    pos_replacements[r"\[([^\]]*[Нн]аименование[^\]]*)\]"] = position.name or ""
    return pos_replacements


def _is_position_row(row) -> bool:
    """Heuristic: row contains position-specific placeholder keywords."""
    full_text = " ".join(cell.text for cell in row.cells)
    keywords = ["НМЦ за ед", "Цена за ед", "Кол-во"]
    return any(kw.lower() in full_text.lower() for kw in keywords)


def _fill_row(row, replacements: Dict[str, str]) -> None:
    for cell in row.cells:
        for para in cell.paragraphs:
            _replace_in_paragraph(para, replacements)


def fill_template(template_path: Path, data: TenderData, output_path: Path) -> None:
    """Fill a DOCX template with TenderData and save to output_path."""
    doc = Document(str(template_path))
    replacements = _build_replacements(data)

    # --- Fill paragraphs in body ---
    for para in doc.paragraphs:
        _replace_in_paragraph(para, replacements)

    # --- Fill tables ---
    for table in doc.tables:
        position_template_row = None

        # First pass: identify position template row; fill all other rows
        for row in table.rows:
            if _is_position_row(row):
                if position_template_row is None:
                    position_template_row = row
                # Skip all position-heuristic rows in the first pass
                continue
            _fill_row(row, replacements)

        # Second pass: expand position rows
        if position_template_row is not None and data.positions:
            tbl_element = table._tbl
            template_tr = position_template_row._tr

            for pos_idx, position in enumerate(data.positions):
                new_tr = copy.deepcopy(template_tr)
                # Always insert immediately before the (unmoved) template row
                tbl_element.insert(list(tbl_element).index(template_tr), new_tr)
                new_row_obj = _Row(new_tr, table)
                pos_replacements = _build_position_replacements(position, pos_idx + 1)
                _fill_row(new_row_obj, pos_replacements)

            # Remove the original placeholder row
            tbl_element.remove(template_tr)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))


def fill_templates(templates_dir: Path, data: TenderData, output_dir: Path) -> List[Path]:
    """Fill all DOCX templates from templates_dir and save to output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    filled = []

    for template_file in sorted(templates_dir.glob("*.docx")):
        output_file = output_dir / template_file.name
        fill_template(template_file, data, output_file)
        filled.append(output_file)

    return filled
