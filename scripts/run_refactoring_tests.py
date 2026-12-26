"""Run the existing tests for one of the ten latest refactoring changes."""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "1.4": ("План сопровождения", "backend", "test_plan_out_characterization.py"),
    "1.5": ("Рекомендации наставников", "backend", "test_recommendation_policy.py"),
    "1.6": ("Оценка диагностики", "backend", "test_score_answers_characterization.py"),
    "1.7": ("Обновление кэша уроков", "frontend", "cacheProgress.test.mjs"),
    "1.8": ("Описание ошибок API", "backend", "test_api_error_description.py"),
    "2.3": ("Общая сборка урока и трека", "backend", "test_learning_outputs.py"),
    "4.3": ("Название и значок результата", "frontend", "resultPresentation.test.mjs"),
    "8.3": ("Правила повторных запросов", "backend", "test_retry_policy.py"),
    "10.5": ("Статус проекта", "backend", "test_project_status.py"),
    "10.6": ("Доступ к заявке", "backend", "test_application_visibility.py"),
}


def run_case(number: str) -> int:
    title, area, filename = CASES[number]
    folder = "unit_tests" if area == "backend" else "tests"
    if not (ROOT / area / folder / filename).is_file():
        print(f"Не найден файл тестов: {area}/{folder}/{filename}", file=sys.stderr)
        return 2
    if area == "backend":
        relative = "Scripts/python.exe" if os.name == "nt" else "bin/python"
        interpreter = ROOT / "backend" / ".venv" / relative
        if not interpreter.is_file():
            print(
                "Не найдено backend/.venv. Подготовка из корня проекта:\n"
                "python -m pip install uv\n"
                "python -m uv sync --project backend --locked",
                file=sys.stderr,
            )
            return 2
        command = [
            str(interpreter), "-m", "unittest", "discover",
            "-s", "unit_tests", "-p", filename, "-v",
        ]
    else:
        node = shutil.which("node")
        if node is None:
            print("Нужен Node.js 24. После установки перезапусти VS Code.", file=sys.stderr)
            return 2
        version = subprocess.run([node, "--version"], capture_output=True, text=True, check=False)
        major = re.match(r"v(\d+)", version.stdout.strip())
        if version.returncode or major is None or int(major[1]) < 24:
            print("Для этих TypeScript-тестов нужен Node.js 24 или новее.", file=sys.stderr)
            return 2
        command = [node, "--test", f"tests/{filename}"]

    print(f"\n=== {number}. {title} ===", flush=True)
    print(f"Файл: {area}/{folder}/{filename}", flush=True)
    environment = dict(os.environ, PYTHONUTF8="1")
    return subprocess.run(command, cwd=ROOT / area, env=environment, check=False).returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("change", nargs="?", default="list", choices=[*CASES, "list", "all"])
    arguments = parser.parse_args()
    if arguments.change == "list":
        for number, (title, _, _) in CASES.items():
            print(f"{number:>4}  {title}")
        print("\nОдин запуск: python scripts/run_refactoring_tests.py 1.4")
        print("Все десять:  python scripts/run_refactoring_tests.py all")
        return 0
    numbers = list(CASES) if arguments.change == "all" else [arguments.change]
    failures = []
    for number in numbers:
        if run_case(number):
            failures.append(number)
    if failures:
        print("\nНе прошли проверки: " + ", ".join(failures), file=sys.stderr)
        return 1
    print(f"\nУспешно: {len(numbers)} из {len(numbers)} выбранных групп.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
