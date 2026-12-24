# Классы до и после рефакторинга

Схемы составлены по реальным полям и внешним ключам моделей, а не по названиям экранов. Исходная версия: `34cf693`. Для каждого изменения ссылка на точный коммит приведена в Issue. Промежуточные коммиты важны: исправления выполнялись последовательно, а не сравниваются как будто сделаны одновременно.

Блоки с пометкой `module` обозначают Python-модули и перечисляют их функции. Это способ показать функции рядом с использующими их классами, а не заявление о создании класса `Service` или `Worker`. Диаграммы намеренно показывают только поля и функции, важные для рассматриваемого участка.

## 1. Сдача работы и загрузка файла

Источники: `backend/app/accompaniment/models.py` и `backend/app/accompaniment/service.py`. Изменения: [длинный метод, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/11) и [дублирование, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/12).

### До

```mermaid
classDiagram
  direction TB
  class AccompanimentService {
    <<module>>
    submit_task(db, task, text_value, request_key, file_action, upload)
    replace_draft(db, task, text_value, file_action, upload)
    write_upload(db, upload)
  }
  class AccompanimentTask {
    UUID id
    str status
    UUID current_submission_id
  }
  class TaskDraft {
    UUID task_id
    str text
    UUID attachment_id
    int saved_at_ms
    int file_saved_at_ms
  }
  class TaskSubmission {
    UUID id
    UUID task_id
    int number
    str request_key
    str text
    UUID attachment_id
  }
  class AccompanimentAttachment {
    UUID id
    str storage_key
    str filename
  }
  AccompanimentTask "1" --> "0..1" TaskDraft : task_id
  AccompanimentTask "1" --> "0..*" TaskSubmission : task_id
  AccompanimentTask --> "0..1" TaskSubmission : current_submission_id
  TaskDraft --> "0..1" AccompanimentAttachment : attachment_id
  TaskSubmission --> "0..1" AccompanimentAttachment : attachment_id
  AccompanimentService ..> AccompanimentTask : меняет статус
  AccompanimentService ..> TaskDraft : очищает или обновляет
  AccompanimentService ..> TaskSubmission : создаёт
```

В `submit_task()` находились расчёт номера и очистка черновика. В `submit_task()` и `replace_draft()` независимо проверялось наличие нового файла и вызывалась загрузка.

### После

```mermaid
classDiagram
  direction TB
  class AccompanimentService {
    <<module>>
    submit_task(db, task, text_value, request_key, file_action, upload)
    replace_draft(db, task, text_value, file_action, upload)
    _next_submission_number(db, task_id) int
    _clear_submitted_draft(db, task_id, draft, saved_at_ms)
    _store_replacement(db, upload) UUID
    write_upload(db, upload)
  }
  class AccompanimentTask {
    UUID id
    str status
    UUID current_submission_id
  }
  class TaskDraft {
    UUID task_id
    str text
    UUID attachment_id
    int saved_at_ms
    int file_saved_at_ms
  }
  class TaskSubmission {
    UUID id
    UUID task_id
    int number
    str request_key
    str text
    UUID attachment_id
  }
  class AccompanimentAttachment {
    UUID id
    str storage_key
    str filename
  }
  AccompanimentTask "1" --> "0..1" TaskDraft : task_id
  AccompanimentTask "1" --> "0..*" TaskSubmission : task_id
  AccompanimentTask --> "0..1" TaskSubmission : current_submission_id
  TaskDraft --> "0..1" AccompanimentAttachment : attachment_id
  TaskSubmission --> "0..1" AccompanimentAttachment : attachment_id
  AccompanimentService ..> AccompanimentTask : меняет статус
  AccompanimentService ..> TaskDraft : очищает или обновляет
  AccompanimentService ..> TaskSubmission : создаёт
```

### Что показывает сравнение

Классы и связи не менялись. Изменилась структура функций одного модуля: самостоятельные шаги получили имена, а замена вложения стала общей. Идентификатор файла переходит в сдачу до очистки черновика. Это важно: очистка черновика не должна отвязать файл от уже отправленной работы.

18 тестов сопровождения проверяют это правило, отсутствие повторной записи для того же ключа и порядок сохранения. Номер сдачи по-прежнему уникален в пределах задачи, что отражено ограничением `UniqueConstraint(task_id, number)` в модели.

## 2. Завершение фоновой диагностики

Источники: `backend/app/diagnostic/models.py`, `backend/app/learning/models.py`, `backend/app/diagnostic/worker.py`. Изменение: [длинный метод, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/11).

### До

```mermaid
classDiagram
  direction TB
  class DiagnosticWorker {
    <<module>>
    process_diagnostic(user_id, db_factory, ai_client, version) bool
    release_check(user_id, version, db_factory, check_id)
  }
  class Diagnostic {
    UUID user_id
    int version
    str status
    UUID check_id
    datetime check_deadline
    dict answers
    dict scores
  }
  class DiagnosticCredit {
    UUID user_id
    str step_id
    int diagnostic_version
  }
  class Step {
    str id
    str track_id
    int optional_rank
  }
  class Track {
    str id
    Audience audience
  }
  Track "1" --> "0..*" Step : track_id
  DiagnosticCredit --> "1" Step : step_id
  DiagnosticWorker ..> Diagnostic : захватывает и завершает
  DiagnosticWorker ..> DiagnosticCredit : начисляет
  DiagnosticWorker ..> Step : выбирает по оценке
```

### После

```mermaid
classDiagram
  direction TB
  class DiagnosticWorker {
    <<module>>
    process_diagnostic(user_id, db_factory, ai_client, version) bool
    _save_diagnostic_result(db, attempt, user_id, scores)
    release_check(user_id, version, db_factory, check_id)
  }
  class Diagnostic {
    UUID user_id
    int version
    str status
    UUID check_id
    datetime check_deadline
    dict answers
    dict scores
  }
  class DiagnosticCredit {
    UUID user_id
    str step_id
    int diagnostic_version
  }
  class Step {
    str id
    str track_id
    int optional_rank
  }
  class Track {
    str id
    Audience audience
  }
  Track "1" --> "0..*" Step : track_id
  DiagnosticCredit --> "1" Step : step_id
  DiagnosticWorker ..> Diagnostic : захватывает и завершает
  DiagnosticWorker ..> DiagnosticCredit : начисляет
  DiagnosticWorker ..> Step : выбирает по оценке
```

### Что показывает сравнение

Новый шаг сохраняет оценку и начисляет зачёты. Он вызывается после проверки `check_id` и статуса и остаётся внутри той же транзакции. Вызов AI по-прежнему находится между двумя транзакциями. Это позволяет не держать блокировку пользователя во время ожидания AI.

`DiagnosticCredit` не имеет внешнего ключа на `Diagnostic`, поэтому выдуманная связь между ними не нарисована. Обработчик создаёт зачёты по результату диагностики. Связь со `Step` реальная, по полю `step_id`. Девять тестов проверяют границу срока, успех, ошибки, отмену и запрет записи устаревшего результата.

## 3. Два коротких новых примера

Для matching изменяются функции React, а не иерархия классов. Поэтому до и после показаны схемы вызовов в [диаграммах действий](diagrams.md). На них видно, что два разных callback используют одно правило и сохраняют свои функции автосохранения.

Для констант классы `Mentor` и `Project` также сохраняются. Смысл формулы подбора:

```mermaid
classDiagram
  class Mentor {
    UUID id
    list industry_codes
    list project_stage_codes
    str headline
    str about
    list help_topics
  }
  class Project {
    str industry
    str stage
    str project_audience
    str mentor_request
    str problem
    str solution_benefit
  }
  class ProjectsService {
    <<module>>
    mentor_match_score(mentor, project) int
  }
  ProjectsService ..> Mentor : читает профиль
  ProjectsService ..> Project : использует словарь анкеты
```

`mentor_match_score` получает анкету в виде `dict`, а не ORM-объект `Project`. Зависимость справа показывает источник и смысл данных, а не передачу объекта в функцию. До правки веса были литералами. После правки они именованы в этом же модуле. Поэтому придумывать новые классы или менять связи ради этого исправления не требуется. Пятнадцать тестов подтверждают прежние баллы.
