from pathlib import Path
from typing import List
from src.models import TenderData

FIELD_LABELS = {
    "full_name": "Полное наименование",
    "short_name": "Краткое наименование",
    "inn": "ИНН",
    "kpp": "КПП",
    "ogrn": "ОГРН",
    "legal_address": "Юридический адрес",
    "postal_address": "Почтовый адрес",
    "bank_name": "Наименование банка",
    "checking_account": "Расчетный счет",
    "correspondent_account": "Корреспондентский счет",
    "bik": "БИК",
    "contact_person": "Контактное лицо",
    "email": "E-mail",
    "phone": "Телефон",
    "signatory_name": "ФИО подписанта",
    "signatory_position": "Должность подписанта",
    "purchase_subject": "Предмет закупки",
    "customer_name": "Заказчик",
    "purchase_number": "Номер закупки",
    "lot": "Лот",
    "lot_code": "Код лота",
    "deadline_date": "Срок подачи предложений",
    "currency": "Валюта",
    "vat_rate": "Ставка НДС",
    "offer_validity_days": "Срок действия предложения (дней)",
    "payment_terms": "Условия оплаты",
    "delivery_deadline": "Срок поставки",
    "warranty_period": "Гарантийный срок",
    "delivery_address": "Адрес поставки",
    "total_without_vat": "Итого без НДС",
    "vat_amount": "Сумма НДС",
    "total_with_vat": "Итого с НДС",
    "application_date": "Дата заявки",
    "outgoing_number": "Исходящий номер заявки",
}


def generate_report(data: TenderData, output_files: List[Path], output_dir: Path) -> str:
    """Generate a text report of filled/missing fields and save it."""
    lines = []
    lines.append("=" * 60)
    lines.append("ОТЧЁТ О ЗАПОЛНЕНИИ ТЕНДЕРНЫХ ДОКУМЕНТОВ")
    lines.append("=" * 60)
    lines.append("")

    filled = []
    missing = []

    for field, label in FIELD_LABELS.items():
        value = getattr(data, field, None)
        # Use "is not None" check — value "0" or empty string is a valid result
        if value is not None:
            filled.append((label, value))
        else:
            missing.append(label)

    lines.append(f"ЗАПОЛНЕНО ПОЛЕЙ: {len(filled)} из {len(FIELD_LABELS)}")
    lines.append("")

    lines.append("--- ЗАПОЛНЕННЫЕ ПОЛЯ ---")
    for label, value in filled:
        lines.append(f"  [OK] {label}: {value}")

    lines.append("")
    lines.append(f"--- ПОЗИЦИИ НОМЕНКЛАТУРЫ: {len(data.positions)} шт. ---")
    if not data.positions:
        missing.append("Позиции номенклатуры (список пуст)")
    for i, pos in enumerate(data.positions, 1):
        lines.append(f"  Позиция {i}: {pos.name or '(без названия)'}")
        if pos.quantity is not None:
            lines.append(f"    Кол-во: {pos.quantity} {pos.unit or ''}")
        if pos.price_without_vat is not None:
            lines.append(f"    Цена без НДС: {pos.price_without_vat}")
        if pos.amount_without_vat is not None:
            lines.append(f"    Сумма без НДС: {pos.amount_without_vat}")

    if missing:
        lines.append("")
        lines.append(f"--- НЕЗАПОЛНЕННЫЕ ПОЛЯ ({len(missing)}) — ПРЕДУПРЕЖДЕНИЯ ---")
        for label in missing:
            lines.append(f"  [!!] {label}")

    lines.append("")
    lines.append("--- ВЫХОДНЫЕ ФАЙЛЫ ---")
    for f in output_files:
        lines.append(f"  {f}")

    lines.append("")
    lines.append("=" * 60)

    report_text = "\n".join(lines)

    report_path = output_dir / "generation_report.txt"
    report_path.write_text(report_text, encoding="utf-8")

    return report_text
