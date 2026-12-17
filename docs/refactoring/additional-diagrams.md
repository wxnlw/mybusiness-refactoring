# Дополнительные изменения — диаграммы до и после

На диаграммах показаны только части, участвующие в переносе поведения. Метки «module» обозначают модули Python с функциями. Стрелки показывают использование и вызовы, а не новые связи таблиц.

<a id="task-template"></a>

## 1. Шаблоны задач сопровождения

До изменения `create_plan()` распаковывал элементы списка кортежей `TASKS_BY_AUDIENCE` по позиции.

```mermaid
classDiagram
  class AccompanimentService {
    <<module>>
    TASKS_BY_AUDIENCE
    create_plan()
  }
  AccompanimentService ..> AccompanimentTask : title, condition, criteria из кортежа
```

После изменения `TaskTemplate` называет части шаблона. При создании задачи критерии копируются в отдельный список.

```mermaid
classDiagram
  class TaskTemplate {
    +title: str
    +condition: str
    +criteria: tuple
  }
  class AccompanimentService {
    <<module>>
    create_plan()
  }
  AccompanimentService ..> TaskTemplate : читает поля
  AccompanimentService ..> AccompanimentTask : создаёт задачу
```

<a id="check-context"></a>

## 2. Контекст проверки учебного ответа

До изменения функции проверки получали три идентификатора отдельно.

```mermaid
classDiagram
  class LearningService {
    <<module>>
    submit()
    checked_attempt(db, user_id, attempt_id, check_id)
    check_written(db, ai, attempt_id, check_id, user_id, step, data)
    extract_prefill(db, ai, attempt_id, check_id, user_id, step, data)
  }
  LearningService ..> Attempt : проверяет идентификатор
```

После изменения один объект передаёт идентификаторы через оба этапа. Модуль продолжает управлять транзакциями.

```mermaid
classDiagram
  class SubmissionCheck {
    <<frozen>>
    +user_id: UUID
    +attempt_id: UUID
    +check_id: UUID
  }
  class LearningService {
    <<module>>
    submit()
    checked_attempt(db, check)
    check_written(db, ai, check, step, data)
    extract_prefill(db, ai, check, step, data)
  }
  LearningService ..> SubmissionCheck : создаёт и передаёт
  LearningService ..> Attempt : загружает по attempt_id
```

<a id="task-draft"></a>

## 3. Черновик задачи

До изменения сервис сопровождения сам менял поля черновика и проверял часы сохранения.

```mermaid
classDiagram
  class AccompanimentService {
    <<module>>
    replace_draft()
    _clear_submitted_draft()
    decide_submission()
  }
  AccompanimentService ..> TaskDraft : меняет текст, файл и время
  class TaskDraft {
    +text
    +attachment_id
    +saved_at_ms
    +file_saved_at_ms
    +updated_at
  }
```

После изменения черновик управляет своими полями и проверяет актуальность обновления. Сервис по-прежнему управляет загрузкой и транзакцией.

```mermaid
classDiagram
  class AccompanimentService {
    <<module>>
    replace_draft()
    _clear_submitted_draft()
    decide_submission()
  }
  class TaskDraft {
    +text
    +attachment_id
    +saved_at_ms
    +file_saved_at_ms
    +updated_at
    +accepts_file_update(saved_at_ms)
    +update_text(text, saved_at_ms, now)
    +update_attachment(attachment_id, saved_at_ms, now)
    +clear_after_submission(clock, now)
    +restore_submission(text, attachment_id, now)
  }
  AccompanimentService ..> TaskDraft : вызывает переходы
```

<a id="diagnostic-state"></a>

## 4. Состояние диагностики

До изменения сервис и фоновый обработчик меняли поля состояния диагностики.

```mermaid
classDiagram
  class DiagnosticService {
    <<module>>
    apply_draft()
    skip()
    restart()
    submit()
  }
  class DiagnosticWorker {
    <<module>>
    process_diagnostic()
    _save_diagnostic_result()
    release_check()
  }
  DiagnosticService ..> Diagnostic : меняет ответы и состояние
  DiagnosticWorker ..> Diagnostic : меняет проверку и результат
```

После изменения модель хранит правила переходов. Сервис проверяет входные ответы, обработчик управляет транзакциями и зачётами.

```mermaid
classDiagram
  class Diagnostic {
    +status
    +answers
    +current_question_id
    +scores
    +check_id
    +check_deadline
    +check_unavailable
    +saved_at_ms
    +is_old_draft(saved_at_ms)
    +save_draft(answers, current_question_id, saved_at_ms)
    +skip(clock)
    +restart(first_question_id, clock)
    +queue_check(answers, last_question_id, deadline, clock)
    +can_claim(now)
    +claim(check_id, deadline)
    +complete_check(scores)
    +release_check(requeue, deadline)
  }
  class DiagnosticService {
    <<module>>
    apply_draft()
    skip()
    restart()
    submit()
  }
  class DiagnosticWorker {
    <<module>>
    process_diagnostic()
    _save_diagnostic_result()
    release_check()
  }
  DiagnosticService ..> Diagnostic : сохраняет и ставит на проверку
  DiagnosticWorker ..> Diagnostic : захватывает и завершает проверку
```

<a id="attempt-state"></a>

## 5. Состояние попытки

До изменения учебный сервис присваивал статус, замечания и поля проверки.

```mermaid
classDiagram
  class LearningService {
    <<module>>
    save_decision()
    check_written()
    extract_prefill()
  }
  LearningService ..> Attempt : меняет статус и поля проверки
```

После изменения попытка применяет решение и очищает данные проверки. Сервис сохраняет зачёты и управляет обращением к ИИ.

```mermaid
classDiagram
  class Attempt {
    +status
    +remarks
    +check_id
    +check_deadline
    +prefill_status
    +project_prefill
    +clear_check()
    +record_decision(accepted, remarks)
    +mark_check_unavailable()
    +start_prefill(check_id, deadline)
    +finish_prefill(fields)
  }
  class LearningService {
    <<module>>
    save_decision()
    check_written()
    extract_prefill()
  }
  LearningService ..> Attempt : вызывает переходы
```

<a id="project-questionnaire"></a>

## 6. Анкета проекта

До изменения `update()` в сервисе сравнивал поля, проверял блокировку аудитории и повышал версию.

```mermaid
classDiagram
  class ProjectsService {
    <<module>>
    update(project, questionnaire)
  }
  ProjectsService ..> Project : читает и меняет поля анкеты
```

После изменения сервис передаёт заполненные поля модели. Модель проверяет блокировку до изменения полей и повышает версию при изменении.

```mermaid
classDiagram
  class Project {
    +project_audience
    +mentor_id
    +questionnaire_version
    +apply_questionnaire(fields)
  }
  class ProjectsService {
    <<module>>
    update(project, questionnaire)
  }
  ProjectsService ..> Project : apply_questionnaire(fields)
```

<a id="mentor-score"></a>

## 7. Соответствие наставника

До изменения сервис проектов рассчитывал балл по полям наставника.

```mermaid
classDiagram
  class ProjectsService {
    <<module>>
    recommend()
    mentor_match_score(mentor, project)
  }
  ProjectsService ..> Mentor : читает профиль
```

После изменения наставник рассчитывает свой балл. Сервис проектов продолжает сортировать кандидатов и формировать рекомендации.

```mermaid
classDiagram
  class Mentor {
    +industry_codes
    +project_stage_codes
    +headline
    +about
    +help_topics
    +match_score(project)
  }
  class ProjectsService {
    <<module>>
    recommend()
  }
  ProjectsService ..> Mentor : match_score(project)
```

<a id="attachment-edit"></a>

## 8. Редактирование вложения

До изменения страница хранит `FileEdit` и обрабатывает выбор, сохранение и отправку файла в `editFile()` и `run()`.

```mermaid
classDiagram
  class ProjectTaskPage {
    <<component>>
    +fileEdit
    +editFile(nextFile)
    +run(operation)
  }
  class FileEdit {
    <<type>>
    +file: File?
    +saved: boolean
  }
  ProjectTaskPage ..> FileEdit : хранит состояние
```

После изменения `AttachmentEdit` определяет имя файла, подпись запроса и действие при отправке. Страница выполняет запросы и хранит текущее изменение. `ProjectTaskPage` остаётся функциональным компонентом React.

```mermaid
classDiagram
  class ProjectTaskPage {
    <<component>>
    fileEdit
    editFile(nextFile)
    run(operation)
  }
  class AttachmentEdit {
    +file: File?
    -saved: boolean
    +replace(file)$
    +remove()$
    +markSaved()
    +displayName()
    +signature(answer)
    +submissionAction()
  }
  class AttachmentHelpers {
    <<module>>
    attachmentSignature(answer, edit)
  }
  ProjectTaskPage ..> AttachmentEdit : создаёт и обновляет
  ProjectTaskPage ..> AttachmentHelpers : вычисляет подпись
  AttachmentHelpers ..> AttachmentEdit : вызывает signature
```

<a id="ai-demo"></a>

## 9. Демонстрационные ответы

До изменения DeepSeekClient обслуживал сеть и знал поля пяти демонстрационных сценариев.

```mermaid
classDiagram
  class DeepSeekClient {
    complete(instructions, data, result_type)
    _demo_result(data, result_type)
    _should_retry(exc)
    _retry_delay(exc, attempt)
  }
```

После изменения DemoResponder формирует локальные данные. В DeepSeekClient остаются выбор режима и транспорт с прежними повторами.

```mermaid
classDiagram
  class DeepSeekClient {
    complete(instructions, data, result_type)
    _should_retry(exc)
    _retry_delay(exc, attempt)
  }
  class DemoResponder {
    respond(data, result_type)$
    free_scores(payload)$
    check_decision(payload)$
    hint(payload)$
    recommendations(payload)$
    project_prefill(payload)$
  }
  DeepSeekClient ..> DemoResponder : локальный режим без credentials
```

<a id="attachment-storage"></a>

## 10. Файловое хранилище

До изменения модуль сопровождения содержал файловые проверки и правила отправки работы.

```mermaid
classDiagram
  class AccompanimentService {
    <<module>>
    write_upload(db, upload)
    file_path(attachment)
    replace_draft()
    submit_task()
  }
  AccompanimentService ..> AccompanimentAttachment : создаёт запись
```

После изменения сервис использует методы одного экземпляра AttachmentStorage через прежние имена. Хранилище проверяет файл, записывает содержимое и создаёт запись вложения. Транзакцией и связью вложения с работой управляет вызывающий сценарий.

```mermaid
classDiagram
  class AccompanimentService {
    <<module>>
    replace_draft()
    submit_task()
  }
  class AttachmentStorage {
    -directory
    _root_directory()
    write_upload(db, upload)
    file_path(attachment)
  }
  AccompanimentService ..> AttachmentStorage : использует bound методы
  AttachmentStorage ..> AccompanimentAttachment : создаёт запись
```

<a id="questionnaire-fields"></a>

## 11. Поля анкеты проекта

До изменения форма и подбор наставника независимо перечисляли одинаковые поля. Тип API также повторял их имена.

```mermaid
classDiagram
  class ProjectBriefPage {
    <<component>>
    blankBrief
    fields
    setForm()
  }
  class MentorMatchingPage {
    <<component>>
    complete
    match()
  }
  class ProjectsApi {
    <<module>>
    ProjectQuestionnaire
    ProjectOut
  }
  ProjectBriefPage ..> ProjectsApi : сохраняет анкету
  MentorMatchingPage ..> ProjectsApi : отправляет анкету
```

После изменения тип и операции используют общий каталог семи текстовых полей. Категория аудитории остаётся отдельной. Форма заменяет null на пустую строку, проекция запроса сохраняет null.

```mermaid
classDiagram
  class Questionnaire {
    <<module>>
    questionnaireFields
    ProjectQuestionnaire
    questionnaireForm(audience, source)
    projectQuestionnaire(source)
    isQuestionnaireComplete(source, requireTrim)
  }
  class ProjectBriefPage {
    <<component>>
  }
  class MentorMatchingPage {
    <<component>>
  }
  class ProjectsApi {
    <<module>>
  }
  ProjectBriefPage ..> Questionnaire : форма и строгая полнота
  MentorMatchingPage ..> Questionnaire : проекция и прежняя полнота
  ProjectsApi ..> Questionnaire : использует тип
```

<a id="answer-validation"></a>

## 12. Проверка учебного ответа

### До

```mermaid
classDiagram
  class Assessment {
    <<module>>
    validate_answer(kind, options, answer, partial)
  }
  class DiagnosticService {
    <<module>>
    apply_draft()
    submit()
  }
  class LearningService {
    <<module>>
    save_draft()
    start_submission()
  }
  DiagnosticService ..> Assessment : validate_answer
  LearningService ..> Assessment : validate_answer
```

`validate_answer()` содержала проверки выбора, соответствий и текста в ветвях одного условного оператора.

### После

```mermaid
classDiagram
  class Assessment {
    <<module>>
    validate_answer(kind, options, answer, partial)
    validate_choice_answer(options, answer)
    validate_matching_answer(options, answer, partial)
    validate_text_answer(answer, partial)
  }
  class DiagnosticService {
    <<module>>
    apply_draft()
    submit()
  }
  class LearningService {
    <<module>>
    save_draft()
    start_submission()
  }
  DiagnosticService ..> Assessment : validate_answer
  LearningService ..> Assessment : validate_answer
```

Функция выбирает проверку. Для неизвестного вида задания используются правила текста. Вызывающие модули продолжают обращаться к `validate_answer()`.

<a id="auth-validation"></a>

## 13. Проверка формы входа и регистрации

### До

```mermaid
classDiagram
  class AuthPage {
    <<component>>
    validate()
    handleSubmit(event)
  }
```

Проверки имени, почты и пароля находились внутри `validate()` компонента.

### После

```mermaid
classDiagram
  class AuthPage {
    <<component>>
    handleSubmit(event)
  }
  class AuthValidation {
    <<module>>
    isValidName(value)
    isValidEmail(value, simplified)
    isValidPassword(password, mode, simplified)
    validateAuthForm(form, mode, simplified)
  }
  AuthPage ..> AuthValidation : validateAuthForm
```

Компонент передаёт значения и режим в модуль. Модуль проверяет поля и возвращает сообщения об ошибках.

<a id="project-navigation"></a>

## 14. Открытие проекта

### До

```mermaid
classDiagram
  class ProjectsPage {
    <<component>>
    openProject(project)
    statusLabel(project)
  }
```

Компонент отдельно выбирал подпись, описание, текст кнопки и адрес по статусу проекта.

### После

```mermaid
classDiagram
  class ProjectsPage {
    <<component>>
  }
  class ProjectPresentation {
    <<module>>
    projectPresentation(project)
  }
  ProjectsPage ..> ProjectPresentation : получает label, detail, button, path
```

`projectPresentation()` выбирает запись из таблицы представлений и строит адрес с идентификатором проекта. Для неизвестного статуса используется представление сопровождения.

<a id="attachment-access"></a>

## 15. Получение вложения

### До

```mermaid
classDiagram
  class AccompanimentRouter {
    <<module>>
    download_attachment(attachment_id, actor, db)
  }
  class TaskSubmission {
    task_id
    attachment_id
  }
  class TaskDraft {
    task_id
    attachment_id
  }
  AccompanimentRouter ..> TaskSubmission : ищет сдачу
  AccompanimentRouter ..> TaskDraft : ищет черновик
```

Роутер выбирал идентификатор задачи вложенным условным выражением.

### После

```mermaid
classDiagram
  class AccompanimentRouter {
    <<module>>
    download_attachment(attachment_id, actor, db)
  }
  class TaskSubmission {
    task_id
    attachment_id
  }
  class TaskDraft {
    task_id
    attachment_id
  }
  AccompanimentRouter ..> TaskSubmission : приоритет сдачи
  AccompanimentRouter ..> TaskDraft : запасной черновик
```

Роутер выбирает задачу через последовательные ветви. Дальнейшие обращения к задаче и проекту остаются в обработчике.


Обозначение `File?` означает файл или null. Стереотипы `module`, `component` и `type` показывают модули, функциональные компоненты и типы. Они не обозначают новые классы или связи таблиц. Методы ORM-моделей добавлены без изменения колонок и внешних ключей.
