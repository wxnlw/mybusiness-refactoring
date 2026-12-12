# Диаграммы учебного рефакторинга

[Подробные диаграммы классов до и после с полями и объяснением сохранённых связей](class-comparison.md).

## Классы сопровождения

Это классы и связи из модели сопровождения. У задачи бывает один текущий черновик и несколько сдач. При отправке черновик очищается. Идентификатор выбранного вложения сохраняется в сдаче.

```mermaid
classDiagram
  direction TB
  AccompanimentPlan "1" --> "0..*" AccompanimentTask : plan_id
  AccompanimentTask "1" --> "0..1" TaskDraft : task_id
  AccompanimentTask "1" --> "0..*" TaskSubmission : task_id
  TaskDraft --> "0..1" AccompanimentAttachment : attachment_id
  TaskSubmission --> "0..1" AccompanimentAttachment : attachment_id
  AccompanimentTask --> "0..1" TaskSubmission : current_submission_id
```

До правки расчёт номера, создание сдачи и очистка черновика были внутри `submit_task()`. Обе функции сопровождения отдельно проверяли и загружали новый файл.

```mermaid
flowchart TB
  Submit["Отправка работы"] --> Number["Расчёт номера внутри функции"]
  Submit --> Reset["Сброс черновика внутри функции"]
  Submit --> UploadSubmission["Проверка и загрузка файла"]
  Draft["Сохранение черновика"] --> UploadDraft["Проверка и загрузка файла"]
```

После правки связи классов сохранены. Изменились границы функций.

```mermaid
flowchart TB
  Submit["submit_task()"] --> Number["_next_submission_number()"]
  Submit --> Reset["_clear_submitted_draft()"]
  Submit --> Upload["_store_replacement()"]
  Draft["replace_draft()"] --> Upload
```

## Классы диагностики

Результат диагностики хранит оценки по трекам. У трека есть учебные шаги. Зачёт выдаётся на конкретный шаг, если он подпадает под правило оценки.

```mermaid
classDiagram
  direction TB
  Track "1" --> "0..*" Step : track_id
  Track "1" --> "0..*" Question : track_id
  Diagnostic ..> Question : answers
  DiagnosticCredit --> Step : step_id
  class DiagnosticWorker {
    <<module>>
    process_diagnostic()
    _save_diagnostic_result()
  }
  DiagnosticWorker ..> Diagnostic : сохраняет оценку
  DiagnosticWorker ..> DiagnosticCredit : начисляет зачёты
```

Раньше запись оценки и начисление зачётов были частью `process_diagnostic()`. Теперь этот блок выполняет `_save_diagnostic_result()`. Вызов остаётся после проверки идентификатора задания и внутри той же транзакции.

```mermaid
flowchart TB
  Claim["Захват задания"] --> Score["Оценивание ответа"]
  Score --> Check["Проверка актуальности задания"]
  Check --> Save["_save_diagnostic_result()"]
  Save --> Finish["finish_if_ready()"]
```

## Карточка урока после рефакторинга

Раньше карточка отрисовывала поля ответа сама. Теперь `LessonAnswerFields` получает данные текущего шага и сообщает карточке об изменении. Карточка обновляет ответ и запускает автосохранение.

```mermaid
flowchart TB
  Card["LessonCard"] -->|Шаг, ответ и блокировка| Fields["LessonAnswerFields"]
  Fields -->|Изменение ответа| Save["saveDraft()"]
  Save --> Autosave["Состояние и автосохранение"]
```

## Дублирование выбора пары: до

Оба экрана отдельно копировали ответ, удаляли прежнюю связь правого варианта и назначали новую пару.

```mermaid
flowchart LR
  Diagnostic["DiagnosticTestPage: onChange"] --> RuleA["Копия, удаление, новая пара"]
  RuleA --> Choose["choose: состояние и автосохранение диагностики"]
  Lesson["LessonAnswerFields: onChange"] --> RuleB["Копия, удаление, новая пара"]
  RuleB --> Callback["onAnswerChange: сохранение в карточке урока"]
```

## Дублирование выбора пары: после

```mermaid
flowchart LR
  Diagnostic["DiagnosticTestPage: onChange"] --> Shared["selectMatchingAnswer(answer, leftId, rightId)"]
  Lesson["LessonAnswerFields: onChange"] --> Shared
  Shared --> DiagnosticSave["choose: диагностика"]
  Shared --> LessonSave["onAnswerChange: урок"]
```

Стрелки из общей функции обозначают передачу результата соответствующему вызывающему коду. Сам helper ничего не сохраняет и не вызывает оба callback. Копирование и правило уникальности правого варианта теперь поддерживаются в одном месте, а сохранение остаётся отдельным у каждого экрана.

## Константы подбора наставника

| Правило | До | После |
|---|---|---|
| Совпадение отрасли | `score += 8` | `score += INDUSTRY_MATCH_SCORE` |
| Совпадение стадии | `score += 6` | `score += STAGE_MATCH_SCORE` |
| Совпадение аудитории | `score += 4` | `score += AUDIENCE_MATCH_SCORE` |
| Минимальная длина слова | `len(term) >= 4` | `len(term) >= MIN_REQUEST_TERM_LENGTH` |
| Ограничение вклада слов | `min(6, matches)` | `min(MAX_REQUEST_MATCH_SCORE, matches)` |

`matches` в последней строке таблицы обозначает выражение подсчёта совпадений, а не новую переменную в исходнике. Значения и формула остались прежними, поэтому структура классов не меняется. Результат подтверждают 15 тестов подбора.
