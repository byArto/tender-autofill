import os
import sys
from pathlib import Path

import click
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.extractor import extract_documents
from src.mapper import map_fields
from src.filler import fill_templates
from src.reporter import generate_report

load_dotenv()

console = Console()


@click.command()
@click.option("--input", "input_dir", default="./input", help="Папка с входящими документами")
@click.option("--output", "output_dir", default="./output", help="Папка для результатов")
@click.option("--templates", "templates_dir", default="./templates", help="Папка с шаблонами")
@click.option("--date", "application_date", default=None, help="Дата заявки, напр. «13» апреля 2026 года")
@click.option("--number", "outgoing_number", default=None, help="Исходящий номер заявки, напр. 47")
def main(input_dir: str, output_dir: str, templates_dir: str, application_date: str, outgoing_number: str) -> None:
    """Автозаполнение тендерных документов."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        console.print("[red]Ошибка: переменная ANTHROPIC_API_KEY не задана.[/red]")
        console.print("Создайте файл .env на основе .env.example и укажите ключ.")
        sys.exit(1)

    input_path = Path(input_dir)
    output_path = Path(output_dir)
    templates_path = Path(templates_dir)

    if not input_path.exists():
        console.print(f"[red]Папка с документами не найдена: {input_path}[/red]")
        sys.exit(1)

    if not templates_path.exists():
        console.print(f"[red]Папка с шаблонами не найдена: {templates_path}[/red]")
        sys.exit(1)

    console.print(Panel("[bold cyan]Тендерный автозаполнитель документов[/bold cyan]", expand=False))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:

        # Step 1: Extract
        task = progress.add_task("Извлечение текста из документов...", total=None)
        documents_text = extract_documents(input_path)
        progress.update(task, description=f"Извлечено документов: {len(documents_text)}")
        progress.stop_task(task)

        for filename in documents_text:
            console.print(f"  [green]+[/green] {filename}")

        # Step 2: Map fields via Claude API
        task2 = progress.add_task("Семантическое извлечение полей через Claude API...", total=None)
        try:
            tender_data = map_fields(documents_text)
        except RuntimeError as exc:
            console.print(f"[red]Ошибка при обращении к Claude API:[/red] {exc}")
            sys.exit(1)

        # Override fields provided manually via CLI flags
        if application_date:
            tender_data.application_date = application_date
        if outgoing_number:
            tender_data.outgoing_number = outgoing_number

        progress.update(task2, description="Маппинг полей завершён")
        progress.stop_task(task2)

        # Step 3: Fill templates
        task3 = progress.add_task("Заполнение шаблонов...", total=None)
        output_files = fill_templates(templates_path, tender_data, output_path)
        progress.update(task3, description=f"Заполнено шаблонов: {len(output_files)}")
        progress.stop_task(task3)

        # Step 4: Generate report
        task4 = progress.add_task("Генерация отчёта...", total=None)
        report_text = generate_report(tender_data, output_files, output_path)
        progress.update(task4, description="Отчёт сохранён")
        progress.stop_task(task4)

    console.print()
    console.print(report_text)
    console.print(f"\n[bold green]Готово![/bold green] Результаты в папке: [cyan]{output_path}[/cyan]")


if __name__ == "__main__":
    main()
