import json
import os
import re
from typing import Dict
import anthropic
from src.models import TenderData

SYSTEM_PROMPT = """Ты — система извлечения данных из тендерных документов.
Тебе дадут текст из нескольких документов. Твоя задача — извлечь все данные и вернуть СТРОГО JSON без комментариев.

Правила:
1. Если данные не найдены — верни null для этого поля, не выдумывай
2. Для поля positions верни список объектов с полями из спецификации
3. Числа форматируй как строки, сохраняя оригинальный формат
4. Верни ТОЛЬКО JSON, без markdown и пояснений

Схема JSON: __JSON_SCHEMA__"""

JSON_SCHEMA = json.dumps(TenderData.model_json_schema(), ensure_ascii=False, indent=2)


def map_fields(documents_text: Dict[str, str]) -> TenderData:
    """Send extracted documents to Claude and parse structured TenderData back."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError(
            "ANTHROPIC_API_KEY не задан. Создайте файл .env с ключом API."
        )

    client = anthropic.Anthropic(api_key=api_key)

    # Build user message: concat all documents with clear labels
    # Exclude error entries so they don't pollute the prompt
    user_parts = []
    for filename, text in documents_text.items():
        if text.startswith("[ERROR"):
            continue
        user_parts.append(f"=== Документ: {filename} ===\n{text}")
    user_message = "\n\n".join(user_parts)

    # Use str.replace instead of .format() — Pydantic JSON schema contains {}
    # which would break Python's format() string interpolation
    system = SYSTEM_PROMPT.replace("__JSON_SCHEMA__", JSON_SCHEMA)

    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=system,
            messages=[{"role": "user", "content": user_message}],
        )
    except anthropic.APIError as exc:
        raise RuntimeError(f"Ошибка Claude API: {exc}") from exc

    raw_text = response.content[0].text.strip()

    # Strip markdown code fences robustly (handles ```json\n...\n``` with trailing spaces)
    fence_match = re.search(r"```(?:json)?\s*\n(.*?)\n\s*```", raw_text, re.DOTALL)
    if fence_match:
        raw_text = fence_match.group(1).strip()

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Claude вернул невалидный JSON: {exc}\n\nОтвет модели:\n{raw_text}"
        ) from exc

    return TenderData.model_validate(data)
