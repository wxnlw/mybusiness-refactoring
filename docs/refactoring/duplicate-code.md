# Дублирование кода

Два сценария содержат одинаковое правило. При изменении правила одна копия может остаться со старым поведением.

## Файл: `backend/app/accompaniment/service.py`

### Исправление 1

**Коммит** [af3d3be](https://github.com/wxnlw/mybusiness-refactoring/commit/af3d3be2fc5a216522d0fe5100a6124c896486a6)

<details>
<summary>До рефакторинга</summary>

```python
        if file_action == "replace":
            if upload is None:
                raise api_error(422, "FILE_REQUIRED", "Для replace требуется файл")
            draft.attachment_id = (await write_upload(db, upload)).id
        else:
            draft.attachment_id = None

    if file_action == "replace":
        if upload is None:
            raise api_error(422, "FILE_REQUIRED", "Для replace требуется файл")
        attachment = await write_upload(db, upload)
        inherited_id = attachment.id
    elif file_action == "remove":
        if upload is not None:
            raise api_error(422, "UNEXPECTED_FILE", "При remove файл передавать нельзя")
        inherited_id = None
    elif file_action != "keep" or upload is not None:
        raise api_error(422, "INVALID_FILE_ACTION", "Недопустимое действие с файлом")
```

</details>

**Что не так**

Черновик и сдача независимо проверяли наличие файла и вызывали его загрузку. Изменение сообщения об ошибке или способа загрузки потребовало бы двух правок.

**Как это могло произойти**

Со слов студента: «История появления этих участков мне неизвестна».

<details>
<summary>После рефакторинга</summary>

```python
        if file_action == "replace":
            draft.attachment_id = await _store_replacement(db, upload)
        else:
            draft.attachment_id = None

    if file_action == "replace":
        inherited_id = await _store_replacement(db, upload)
    elif file_action == "remove":
        if upload is not None:
            raise api_error(422, "UNEXPECTED_FILE", "При remove файл передавать нельзя")
        inherited_id = None
    elif file_action != "keep" or upload is not None:
        raise api_error(422, "INVALID_FILE_ACTION", "Недопустимое действие с файлом")

async def _store_replacement(db: AsyncSession, upload) -> UUID:
    if upload is None:
        raise api_error(422, "FILE_REQUIRED", "Для replace требуется файл")
    return (await write_upload(db, upload)).id
```

</details>

**Приём рефакторинга**

Извлечение метода.

**Почему выбран приём**

Общий шаг принимает сессию и файл и возвращает идентификатор вложения. Условия вызова остаются прежними. Черновик по-прежнему учитывает время обновления, а сдача сохраняет выбранное вложение.

**Тестирование**

Тесты проверяют замену с файлом и без файла, сохранение прежнего вложения при устаревшем черновике и ровно один вызов загрузки. Набор [`test_accompaniment_submission.py`](https://github.com/wxnlw/mybusiness-refactoring/blob/main/backend/unit_tests/test_accompaniment_submission.py). [Коммит с тестами](https://github.com/wxnlw/mybusiness-refactoring/commit/739f7da2a86d5f7bed63c3fbf0298bc96d20e0e2).

[Диаграммы классов и схемы до и после](https://github.com/wxnlw/mybusiness-refactoring/blob/main/docs/refactoring/diagrams.md)

### Как запустить юнит-тесты

```powershell
cd backend
uv run --locked python -m unittest discover -s unit_tests -v
```

27 тестов сопровождения и диагностики прошли на исходном коммите `34cf693` и итоговом коде с настоящими зависимостями из `uv.lock`. Подмены SDK ради запуска не использовались. [Карта тестов](https://github.com/wxnlw/mybusiness-refactoring/blob/main/docs/refactoring/testing.md).

---

## Файл: `frontend/src/pages/DiagnosticTestPage/DiagnosticTestPage.tsx`

Связанный файл того же исправления: `frontend/src/pages/TrackLessonPage/LessonAnswerFields.tsx`.

### Исправление 2

**Коммит**

[Объединено правило выбора пары](https://github.com/wxnlw/mybusiness-refactoring/commit/a67fcfc679d8cb1b699f01d112f471e505a8e63a).

**До рефакторинга**

В диагностике:

```tsx
                  onChange={(right) => {
                    const next = { ...(typeof answer === "object" && answer ? answer : {}) }
                    for (const key of Object.keys(next)) if (next[key] === right) delete next[key]
                    next[item.id] = right
                    void choose(next)
                  }}
```

В уроке:

```tsx
              onChange={(value) => {
                const next = { ...(typeof answer === "object" ? answer : {}) }
                for (const key of Object.keys(next)) if (next[key] === value) delete next[key]
                next[item.id] = value
                onAnswerChange(next)
              }}
```

**Что не так**

Оба экрана реализуют одно правило: правый вариант нельзя оставить выбранным для нескольких левых пунктов. Две копии алгоритма могут разойтись при исправлении ошибки или изменении правила. Нарушается принцип единственного места для общего правила.

**Как это могло произойти**

Со слов студента: «Похожие экраны делались отдельно, поэтому правило скопировали».

**После рефакторинга**

В диагностике:

```tsx
                  onChange={(right) => {
                    void choose(selectMatchingAnswer(answer, item.id, right))
                  }}
```

В уроке:

```tsx
              onChange={(value) => {
                onAnswerChange(selectMatchingAnswer(answer, item.id, value))
              }}
```

Общая функция в `frontend/src/learning/matchingAnswer.ts`:

```ts
import type { LearningAnswer } from "../api/learning"

// Одна правая опция принадлежит только одному левому пункту.
export function selectMatchingAnswer(
  answer: LearningAnswer | null | undefined,
  leftId: string,
  rightId: string,
): Record<string, string> {
  const next = { ...(typeof answer === "object" && answer ? answer : {}) }
  for (const key of Object.keys(next)) if (next[key] === rightId) delete next[key]
  next[leftId] = rightId
  return next
}
```

**Приём рефакторинга**

Извлечение метода.

**Почему выбран приём**

Самостоятельное правило получает только текущий ответ и два идентификатора. Общая функция устраняет дублирование и проверяется без React и сервера. Сохранены порядок копирования, удаления прежних совпадений и присваивания новой пары, а также прежние функции автосохранения.

**Тестирование**

10 тестов в [matchingAnswer.test.mjs](https://github.com/wxnlw/mybusiness-refactoring/blob/main/frontend/tests/matchingAnswer.test.mjs). Перед изменением те же тесты прошли отдельно на точных трёх строках каждого исходного обработчика во временных модулях вне репозитория. После переноса все 10 прошли на общей функции.

Проверены первый выбор, строковый и пустой ответ, добавление и замена пары, перенос правого варианта, независимые пары, отсутствие мутации, повторный выбор, прежние дубликаты и похожие ID.

```powershell
cd frontend
npm ci
npm test
```

Для `npm test` нужен Node.js 22.18+ либо 24+. Используется встроенный тестовый модуль Node.js, дополнительные зависимости не добавлены. Выполнена независимая проверка diff. Полная сборка до изменения выявила отдельное отсутствие поля `project_audience`, исправленное отдельным служебным коммитом.

[Диаграммы до и после](https://github.com/wxnlw/mybusiness-refactoring/blob/main/docs/refactoring/diagrams.md).
