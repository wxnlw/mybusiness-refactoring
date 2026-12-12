# Магические константы

Числовые значения без имён скрывают назначение правил. Разобрана одна связанная группа из пяти значений формулы, без попытки считать каждое число отдельным недостатком.

## Файл: `backend/app/projects/service.py`

### Исправление 1

**Коммит**

[Заменены магические числа в подборе наставника](https://github.com/wxnlw/mybusiness-refactoring/commit/4856b695ac1b5bc97d3a01b346986b836ffba25a).
[Тесты на исходной формуле](https://github.com/wxnlw/mybusiness-refactoring/commit/15e58b799f191fff36fac0038b745a93a03bdeea).

**До рефакторинга**

В `mentor_match_score()` веса отрасли и стадии задавались так:

```python
    if project.get("industry") in (mentor.industry_codes or []):
        score += 8
    if project.get("stage") in (mentor.project_stage_codes or []):
        score += 6
```

Бонус аудитории:

```python
    if any(term in profile_text for term in category_terms.get(category, ())):
        score += 4
```

Порог длины слова и потолок вклада совпадений:

```python
    request_terms = {term for term in re.findall(r"[\w-]+", request_text) if len(term) >= 4}
    expertise_text = " ".join([mentor.headline or "", *(mentor.help_topics or [])]).casefold()
    score += min(6, sum(term in expertise_text for term in request_terms))
```

**Что не так**

Числа не поясняют, где вес признака, где минимальная длина слова, а где ограничение суммы. Два значения 6 и два значения 4 относятся к разным правилам. При настройке подбора легко перепутать их смысл. Это ухудшает читаемость и усложняет изменение правил.

**Как это могло произойти**

Со слов студента: «Настраивали формулу подбора и оставили значения прямо в коде».

**После рефакторинга**

```python
INDUSTRY_MATCH_SCORE = 8
STAGE_MATCH_SCORE = 6
AUDIENCE_MATCH_SCORE = 4
MIN_REQUEST_TERM_LENGTH = 4
MAX_REQUEST_MATCH_SCORE = 6
```

```python
    if project.get("industry") in (mentor.industry_codes or []):
        score += INDUSTRY_MATCH_SCORE
    if project.get("stage") in (mentor.project_stage_codes or []):
        score += STAGE_MATCH_SCORE
```

```python
    if any(term in profile_text for term in category_terms.get(category, ())):
        score += AUDIENCE_MATCH_SCORE
```

```python
    request_terms = {
        term for term in re.findall(r"[\w-]+", request_text)
        if len(term) >= MIN_REQUEST_TERM_LENGTH
    }
    expertise_text = " ".join([mentor.headline or "", *(mentor.help_topics or [])]).casefold()
    score += min(MAX_REQUEST_MATCH_SCORE, sum(term in expertise_text for term in request_terms))
```

**Приём рефакторинга**

Замена магического числа символьной константой.

**Почему выбран приём**

Имена раскрывают смысл значений и сохраняют саму формулу. Одинаковые числа с разным назначением не объединены в одну константу. Новые классы и настройки для этого не нужны.

**Тестирование**

15 тестов в [test_mentor_match_score.py](https://github.com/wxnlw/mybusiness-refactoring/blob/main/backend/unit_tests/test_mentor_match_score.py) прошли до и после правки. Проверены отдельные признаки, строковая и enum-аудитория, отсутствие совпадений, пустые поля, регистр, длина слова 3 и 4, повтор слов, 6 и 7 совпадений, сумма независимых признаков. Ожидаемые баллы заданы числами, поэтому тесты обнаружат случайное изменение констант.

```powershell
cd backend
uv sync --locked
uv run --locked python -m unittest discover -s unit_tests -p test_mentor_match_score.py -v
```

Проверки Ruff и `git diff --check` прошли. Выполнена независимая проверка фактического diff.

[Диаграммы и сравнение до и после](https://github.com/wxnlw/mybusiness-refactoring/blob/main/docs/refactoring/diagrams.md).

