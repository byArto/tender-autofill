# CLAUDE.md — Тендерный автозаполнитель документов

> Этот файл — главная инструкция для Claude Code внутри Cursor.
> Читай его целиком перед тем как писать любой код.

---

## 🎯 Что мы строим

Локальная CLI-система на Python, которая:
1. Принимает на вход папку с документами (DOCX от заказчика и поставщика)
2. Семантически извлекает данные через Claude API (без жёстких индексов строк)
3. Заполняет 3 шаблона DOCX и сохраняет результат
4. Генерирует отчёт о заполнении (что найдено, что пропущено)

**Запуск одной командой:**
```bash
python main.py --input ./input --output ./output
```

---

## 📁 Структура проекта (создай именно такую)

```
tender-autofill/
│
├── CLAUDE.md                  ← этот файл
├── README.md                  ← инструкция запуска (создать в конце)
├── main.py                    ← точка входа CLI
├── requirements.txt           ← зависимости
├── .env.example               ← пример переменных окружения
├── .env                       ← реальные ключи (в .gitignore)
├── .gitignore
│
├── input/                     ← входящие документы (основной набор)
│   ├── от_заказчика/
│   │   └── 01_Запрос_ТКП_от_заказчика.docx
│   └── от_поставщика/
│       ├── 01_Карточка_поставщика.docx
│       └── 02_Коммерческие_условия_и_цены_поставщика.docx
│
├── input_b/                   ← контрольный набор B (изменённые формы)
│   ├── от_заказчика/
│   │   └── Запрос_ТКП_вариант_B.docx
│   └── от_поставщика/
│       ├── 01_Карточка_поставщика_вариант_B.docx
│       └── 02_Коммерческие_условия_и_цены_вариант_B.docx
│
├── templates/                 ← пустые шаблоны для заполнения
│   ├── 01_Анкета_участника_шаблон.docx
│   ├── 02_Заявка_на_участие_в_закупке_шаблон.docx
│   └── 03_Предложение_о_цене_договора_шаблон.docx
│
├── output/                    ← сюда кладём результат (основной набор)
├── output_b/                  ← результат для контрольного набора B
│
├── etalon/                    ← эталонные заполненные примеры (для сверки)
│   ├── 01_Анкета_участника_пример.docx
│   ├── 02_Заявка_на_участие_пример.docx
│   └── 03_Предложение_о_цене_договора_пример.docx
│
└── src/                       ← основной код
    ├── __init__.py
    ├── extractor.py           ← извлечение текста из DOCX
    ├── mapper.py              ← семантический маппинг полей через LLM
    ├── filler.py             ← заполнение шаблонов
    ├── reporter.py            ← генерация отчёта
    └── models.py              ← Pydantic-схемы данных (DTO)
```

---

## 🏗 Архитектура — 3 слоя

### Слой 1: Extractor (`src/extractor.py`)
- Читает все DOCX из входной папки через `python-docx`
- Извлекает чистый текст из параграфов и таблиц
- Возвращает словарь `{имя_файла: текст}`
- **НЕ** делает никакого парсинга полей — только сырой текст

### Слой 2: Mapper (`src/mapper.py`)
- Получает словарь текстов от Extractor
- Отправляет в Claude API один запрос с системным промптом
- Просит Claude вернуть строго JSON со всеми нужными полями
- Если поле не найдено — возвращает `null`, НЕ выдумывает
- Валидирует ответ через Pydantic-модели (`src/models.py`)

### Слой 3: Filler (`src/filler.py`)
- Получает заполненный Pydantic-объект от Mapper
- Открывает каждый шаблон через `python-docx`
- Ищет плейсхолдеры `[Поле]` по тексту (семантически, не по индексу)
- Заменяет найденные плейсхолдеры значениями
- Сохраняет результат в `output/`

---

## 📋 Pydantic-схема данных (`src/models.py`)

Создай эту схему первой — она определяет всё остальное:

```python
from pydantic import BaseModel
from typing import Optional, List

class PositionItem(BaseModel):
    number: Optional[str] = None
    name: Optional[str] = None
    unit: Optional[str] = None
    quantity: Optional[str] = None
    price_without_vat: Optional[str] = None
    amount_without_vat: Optional[str] = None
    nmc_per_unit: Optional[str] = None  # НМЦ за единицу

class TenderData(BaseModel):
    # Реквизиты поставщика
    full_name: Optional[str] = None           # Полное наименование
    short_name: Optional[str] = None          # Краткое наименование
    inn: Optional[str] = None
    kpp: Optional[str] = None
    ogrn: Optional[str] = None
    legal_address: Optional[str] = None
    postal_address: Optional[str] = None

    # Банковские реквизиты
    bank_name: Optional[str] = None
    checking_account: Optional[str] = None
    correspondent_account: Optional[str] = None
    bik: Optional[str] = None

    # Контакты и подписант
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    signatory_name: Optional[str] = None
    signatory_position: Optional[str] = None

    # Данные закупки (от заказчика)
    purchase_subject: Optional[str] = None    # Предмет закупки
    customer_name: Optional[str] = None       # Заказчик
    purchase_number: Optional[str] = None
    lot: Optional[str] = None
    lot_code: Optional[str] = None
    deadline_date: Optional[str] = None       # Срок подачи предложений

    # Условия
    currency: Optional[str] = None
    vat_rate: Optional[str] = None
    offer_validity_days: Optional[str] = None
    payment_terms: Optional[str] = None
    delivery_deadline: Optional[str] = None
    warranty_period: Optional[str] = None
    delivery_address: Optional[str] = None

    # Номенклатура
    positions: List[PositionItem] = []

    # Итоги
    total_without_vat: Optional[str] = None
    vat_amount: Optional[str] = None
    total_with_vat: Optional[str] = None

    # Для заявки
    application_date: Optional[str] = None
    outgoing_number: Optional[str] = None
```

---

## 🤖 Промпт для Claude API (`src/mapper.py`)

Используй этот системный промпт:

```
Ты — система извлечения данных из тендерных документов.
Тебе дадут текст из нескольких документов. Твоя задача — извлечь все данные и вернуть СТРОГО JSON без комментариев.

Правила:
1. Если данные не найдены — верни null для этого поля, не выдумывай
2. Для поля positions верни список объектов с полями из спецификации
3. Числа форматируй как строки, сохраняя оригинальный формат
4. Верни ТОЛЬКО JSON, без markdown и пояснений

Схема JSON: {json_schema}
```

---

## ⚙️ Зависимости (`requirements.txt`)

```
anthropic>=0.25.0
python-docx>=1.1.0
pydantic>=2.0.0
python-dotenv>=1.0.0
click>=8.1.0
rich>=13.0.0
```

---

## 🔧 Точка входа (`main.py`)

```python
import click
from pathlib import Path
from src.extractor import extract_documents
from src.mapper import map_fields
from src.filler import fill_templates
from src.reporter import generate_report

@click.command()
@click.option('--input', 'input_dir', default='./input', help='Папка с входящими документами')
@click.option('--output', 'output_dir', default='./output', help='Папка для результатов')
@click.option('--templates', 'templates_dir', default='./templates', help='Папка с шаблонами')
def main(input_dir, output_dir, templates_dir):
    """Автозаполнение тендерных документов"""
    # 1. Извлечь текст
    # 2. Смаппировать поля
    # 3. Заполнить шаблоны
    # 4. Сгенерировать отчёт
    pass

if __name__ == '__main__':
    main()
```

---

## 📌 Плейсхолдеры в шаблонах

В шаблонах DOCX встречаются такие плейсхолдеры (в квадратных скобках):
- `[Полное наименование участника]`
- `[Краткое наименование участника]`
- `[ИНН]`, `[КПП]`, `[ОГРН]`
- `[Юридический адрес]`
- `[Расчетный счет]`, `[Наименование банка]`, `[Корреспондентский счет]`, `[БИК]`
- `[Контактное лицо]`, `[E-mail]`, `[Телефон]`
- `[Должность подписанта]`, `[ФИО подписанта]`
- `[Предмет закупки]`
- `[Срок действия предложения, дней]`
- `[Дата в формате «26» марта 2026 года]`
- `[Исх. номер заявки]`
- `[НМЦ за ед.]`, `[Цена за ед. без НДС]`, `[Кол-во]`, `[Сумма без НДС]`
- `[Итого без НДС]`, `[Сумма НДС]`, `[Итого с НДС]`

**Логика поиска:** ищи плейсхолдер по смысловому ключевому слову, не по точному совпадению строки (плейсхолдер может быть разбит на несколько run-объектов в DOCX).

---

## 🗺 Roadmap — пошаговый порядок реализации

### Шаг 1 — Настройка проекта
- Создай структуру папок выше
- Создай `requirements.txt`, `.env.example`, `.gitignore`
- Скопируй входные документы в `input/` и `input_b/`
- Скопируй шаблоны в `templates/`
- Скопируй эталоны в `etalon/`

### Шаг 2 — Модели данных
- Реализуй `src/models.py` с `TenderData` и `PositionItem`

### Шаг 3 — Extractor
- Реализуй `src/extractor.py`
- Функция `extract_text_from_docx(path)` → строка
- Функция `extract_documents(folder_path)` → dict

### Шаг 4 — Mapper
- Реализуй `src/mapper.py`
- Функция `map_fields(documents_text: dict) → TenderData`
- Используй Claude API (claude-sonnet-4-20250514), системный промпт выше
- Ответ парси как JSON → валидируй через Pydantic

### Шаг 5 — Filler
- Реализуй `src/filler.py`
- Функция `fill_template(template_path, data: TenderData, output_path)`
- Обработай плейсхолдеры в параграфах И в таблицах
- Важно: плейсхолдер может быть разбит на несколько `run` — склей их перед заменой

### Шаг 6 — Reporter
- Реализуй `src/reporter.py`
- Выводит в консоль и сохраняет `generation_report.txt`:
  - Какие поля заполнены
  - Какие поля остались null (предупреждения)
  - Путь к выходным файлам

### Шаг 7 — main.py
- Соедини все слои в CLI через `click`
- Добавь красивый вывод через `rich`

### Шаг 8 — Тест на основном наборе
- Запусти: `python main.py --input ./input --output ./output`
- Сравни с эталонами в `etalon/`

### Шаг 9 — Тест на контрольном наборе B
- Запусти: `python main.py --input ./input_b --output ./output_b`
- Убедись что работает без изменений кода

### Шаг 10 — README.md
- Опиши установку, настройку `.env`, запуск
- Добавь секцию с описанием архитектуры

---

## ⚠️ Критические правила (не нарушать)

1. **Никаких галлюцинаций** — если поле не найдено, пиши `null` или оставляй пустым в документе
2. **Никаких жёстких индексов** — не делай `paragraphs[5].text` как основной механизм
3. **Не переписывай core-логику** между основным и контрольным набором — алгоритм должен быть универсальным
4. **Логика заполнения отделена от кода** — промпты и маппинг полей вынести отдельно от Python-логики
5. **Ключ API** — только через `.env`, никогда в коде

---

## 🔑 Переменные окружения (`.env.example`)

```
ANTHROPIC_API_KEY=your_api_key_here
```

---

## ✅ Чеклист финальной сдачи

- [ ] `python main.py --input ./input --output ./output` — работает
- [ ] `python main.py --input ./input_b --output ./output_b` — работает без изменений кода
- [ ] В `output/` есть 3 заполненных DOCX
- [ ] В `output_b/` есть 3 заполненных DOCX
- [ ] Есть `generation_report.txt` с предупреждениями о незаполненных полях
- [ ] Есть `README.md` с инструкцией запуска
- [ ] Нет захардкоженных API-ключей в коде
- [ ] Есть `.gitignore` (`.env` в нём)
