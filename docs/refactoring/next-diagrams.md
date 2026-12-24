# Диаграммы продолжения рефакторинга

Пары показывают устройство конкретного участка до и после соответствующего коммита. Элементы с пометкой module изображают файлы с функциями, а component изображает функцию React. Это не новые классы или таблицы базы. Раздельные блоки после извлечения функций показывают ответственности внутри того же модуля, если новый файл не создавался. Настоящие классы отдельно обозначены class.

## Issue 11, исправление 4: План сопровождения собирается по задачам

Главный сценарий обходит задачи, а отдельная функция собирает ответ одной задачи. Порядок запросов не изменён.

До:

```mermaid
classDiagram
    class AccompanimentService {
        <<module>>
        +plan_out()
    }
```

После:

```mermaid
classDiagram
    class AccompanimentService {
        <<module>>
        +plan_out()
    }
    class TaskProjection {
        <<module>>
        +plan_task_out()
    }
    AccompanimentService ..> TaskProjection : calls
```

## Issue 11, исправление 5: Этапы рекомендации наставников разделены

Ранжирование до AI и фильтрация после AI выделены как отдельные этапы. Граница транзакции сохранена.

До:

```mermaid
classDiagram
    class ProjectService {
        <<module>>
        +recommend()
    }
```

После:

```mermaid
classDiagram
    class ProjectService {
        <<module>>
        +recommend()
    }
    class RecommendationSteps {
        <<module>>
        +rank_mentors()
        +filter_recommendations()
    }
    ProjectService ..> RecommendationSteps : calls
```

## Issue 11, исправление 6: Закрытые и свободные ответы оцениваются по этапам

Подготовка остаётся одним проходом по вопросам. После AI отдельно проверяется набор ID и объединяются баллы.

До:

```mermaid
classDiagram
    class DiagnosticService {
        <<module>>
        +score_answers()
    }
```

После:

```mermaid
classDiagram
    class DiagnosticService {
        <<module>>
        +score_answers()
    }
    class ScoringSteps {
        <<module>>
        +prepare_diagnostic_scoring()
        +merge_free_scores()
    }
    DiagnosticService ..> ScoringSteps : calls
```

## Issue 11, исправление 7: Обновление доступности уроков выделено из кэша

Управление React-состоянием осталось в контексте. Вынесено чистое преобразование одного пакета уроков.

До:

```mermaid
classDiagram
    class LearningCacheProvider {
        <<component>>
        +updateProgress()
    }
```

После:

```mermaid
classDiagram
    class LearningCacheProvider {
        <<component>>
        +updateProgress()
    }
    class CacheProgress {
        <<module>>
        +applyTrackProgress()
    }
    LearningCacheProvider ..> CacheProgress : calls
```

## Issue 11, исправление 8: Описание ошибок API разделено по правилам

Из обхода всей схемы выделены описание одной операции и структура обязательного заголовка.

До:

```mermaid
classDiagram
    class ApiContract {
        <<module>>
        +describe_errors()
    }
```

После:

```mermaid
classDiagram
    class ApiContract {
        <<module>>
        +describe_errors()
    }
    class OperationDescription {
        <<module>>
        +describe_operation_errors()
        +required_header()
    }
    ApiContract ..> OperationDescription : calls
```

## Issue 12, исправление 3: Общая сборка ответа урока и трека

Общие проекции StepOut и TrackDetail выделены из двух маршрутов. Запросы к базе остались в сценариях.

До:

```mermaid
classDiagram
    class LearningService {
        <<module>>
        +step_out()
        +track_detail()
        +track_steps()
    }
```

После:

```mermaid
classDiagram
    class LearningService {
        <<module>>
        +step_out()
        +track_detail()
        +track_steps()
    }
    class OutputBuilders {
        <<module>>
        +build_step_output()
        +build_track_detail()
    }
    LearningService ..> OutputBuilders : calls
```

## Issue 4, исправление 3: Название и значок результата собраны вместе

Два параллельных массива заменены записями с названием и видом значка. Обе версии используют индекс результата.

До:

```mermaid
classDiagram
    class TestResultsPage {
        <<component>>
        +icons_Array()
        +trackTitles_Array()
    }
```

После:

```mermaid
classDiagram
    class TestResultsPage {
        <<component>>
        +render_results()
    }
    class ResultPresentation {
        <<module>>
        +resultTracks()
        +resultTrackPresentation()
    }
    TestResultsPage ..> ResultPresentation : calls
```

## Issue 8, исправление 3: Правила повторов отделены от AI-клиента

Из настоящего класса клиента выделен класс политики повторов. Совместимые приватные ссылки в клиенте сохранены.

До:

```mermaid
classDiagram
    class DeepSeekClient {
        <<class>>
        +complete()
        +_should_retry()
        +_retry_delay()
    }
```

После:

```mermaid
classDiagram
    class DeepSeekClient {
        <<class>>
        +complete()
        +close()
    }
    class RetryPolicy {
        <<class>>
        +total_timeout()
        +should_retry()
        +retry_delay()
    }
    DeepSeekClient ..> RetryPolicy : calls
```

## Issue 10, исправление 5: Статус проекта вычисляется отдельно

Приоритет статусов вынесен из сборки ProjectOut. Только активный проект без наставника требует запроса о заявке.

До:

```mermaid
classDiagram
    class ProjectService {
        <<module>>
        +as_output()
    }
```

После:

```mermaid
classDiagram
    class ProjectService {
        <<module>>
        +as_output()
    }
    class StatusDecision {
        <<module>>
        +project_status()
    }
    ProjectService ..> StatusDecision : calls
```

## Issue 10, исправление 6: Доступ к заявке проверяется отдельным правилом

Из сборки ответа выделено прежнее правило видимости. Все отказы по-прежнему возвращают тот же 404.

До:

```mermaid
classDiagram
    class ApplicationService {
        <<module>>
        +detail()
    }
```

После:

```mermaid
classDiagram
    class ApplicationService {
        <<module>>
        +detail()
    }
    class VisibilityDecision {
        <<module>>
        +can_view_application()
    }
    ApplicationService ..> VisibilityDecision : calls
```

