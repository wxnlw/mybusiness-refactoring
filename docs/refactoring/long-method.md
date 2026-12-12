# Длинный метод

Функция объединяет несколько самостоятельных этапов. Чтобы понять один из них, приходится читать детали остальных.

## Файл: `backend/app/accompaniment/service.py`

### Исправление 1

**Коммит** [8a98928](https://github.com/wxnlw/mybusiness-refactoring/commit/8a98928912ffa36435fbd8532f17512c8782897e)

<details>
<summary>До рефакторинга</summary>

```python
async def submit_task(
    db: AsyncSession,
    task: AccompanimentTask,
    *,
    text_value: str,
    request_key: str,
    file_action: str,
    upload,
    saved_at_ms: int | None = None,
):
    prior = await db.scalar(
        select(TaskSubmission).where(
            TaskSubmission.task_id == task.id,
            TaskSubmission.request_key == request_key,
        )
    )
    if prior is not None:
        if prior.text != text_value:
            raise api_error(
                409, "REQUEST_KEY_REUSED", "Ключ запроса уже использован для другой работы"
            )
        return prior
    if task.status not in {"todo", "revision_requested"}:
        raise api_error(409, "TASK_NOT_SUBMITTABLE", "Задача сейчас не принимает отправку")
    if not text_value.strip():
        raise api_error(422, "TEXT_REQUIRED", "Перед отправкой добавьте текст")
    draft = await db.get(TaskDraft, task.id)
    inherited_id = draft.attachment_id if draft else None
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
    number = (
        int(
            await db.scalar(
                select(func.max(TaskSubmission.number)).where(
                    TaskSubmission.task_id == task.id,
                )
            )
            or 0
        )
        + 1
    )
    submission = TaskSubmission(
        task_id=task.id,
        number=number,
        request_key=request_key,
        text=text_value.strip(),
        attachment_id=inherited_id,
        status="submitted",
        created_at=datetime.now(timezone.utc),
    )
    db.add(submission)
    await db.flush()
    task.current_submission_id = submission.id
    task.status = "submitted"
    if draft is None:
        draft = TaskDraft(task_id=task.id, text="", updated_at=datetime.now(timezone.utc))
        db.add(draft)
    draft.text = ""
    draft.attachment_id = None
    draft.updated_at = datetime.now(timezone.utc)
    clock = saved_at_ms or time_ns() // 1_000_000
    draft.saved_at_ms = max(draft.saved_at_ms or 0, clock)
    draft.file_saved_at_ms = max(draft.file_saved_at_ms or 0, clock)
    await db.flush()
    return submission
```

</details>

**Что не так**

В одном обработчике сосредоточены проверка повторной отправки, расчёт номера, сохранение записи и сброс черновика. Из-за этого трудно проследить, на каком этапе обновляется задача.

**Как это могло произойти**

Со слов студента: «История появления этих участков мне неизвестна».

<details>
<summary>После рефакторинга</summary>

```python
async def _next_submission_number(db: AsyncSession, task_id: UUID) -> int:
    last_number = await db.scalar(
        select(func.max(TaskSubmission.number)).where(TaskSubmission.task_id == task_id)
    )
    return int(last_number or 0) + 1


def _clear_submitted_draft(
    db: AsyncSession, task_id: UUID, draft: TaskDraft | None, saved_at_ms: int | None
) -> None:
    if draft is None:
        draft = TaskDraft(task_id=task_id, text="", updated_at=datetime.now(timezone.utc))
        db.add(draft)
    draft.text = ""
    draft.attachment_id = None
    draft.updated_at = datetime.now(timezone.utc)
    clock = saved_at_ms or time_ns() // 1_000_000
    draft.saved_at_ms = max(draft.saved_at_ms or 0, clock)
    draft.file_saved_at_ms = max(draft.file_saved_at_ms or 0, clock)


async def submit_task(
    db: AsyncSession,
    task: AccompanimentTask,
    *,
    text_value: str,
    request_key: str,
    file_action: str,
    upload,
    saved_at_ms: int | None = None,
):
    prior = await db.scalar(
        select(TaskSubmission).where(
            TaskSubmission.task_id == task.id,
            TaskSubmission.request_key == request_key,
        )
    )
    if prior is not None:
        if prior.text != text_value:
            raise api_error(
                409, "REQUEST_KEY_REUSED", "Ключ запроса уже использован для другой работы"
            )
        return prior
    if task.status not in {"todo", "revision_requested"}:
        raise api_error(409, "TASK_NOT_SUBMITTABLE", "Задача сейчас не принимает отправку")
    if not text_value.strip():
        raise api_error(422, "TEXT_REQUIRED", "Перед отправкой добавьте текст")
    draft = await db.get(TaskDraft, task.id)
    inherited_id = draft.attachment_id if draft else None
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
    number = await _next_submission_number(db, task.id)
    submission = TaskSubmission(
        task_id=task.id,
        number=number,
        request_key=request_key,
        text=text_value.strip(),
        attachment_id=inherited_id,
        status="submitted",
        created_at=datetime.now(timezone.utc),
    )
    db.add(submission)
    await db.flush()
    task.current_submission_id = submission.id
    task.status = "submitted"
    _clear_submitted_draft(db, task.id, draft, saved_at_ms)
    await db.flush()
    return submission
```

</details>

**Приём рефакторинга**

Извлечение метода.

**Почему выбран приём**

Расчёт номера зависит от идентификатора задачи, а сброс черновика оперирует его полями и метками времени. Это два самостоятельных шага. Их вызовы идут в прежнем порядке, как и запросы и `flush()`.

**Тестирование**

Проверены повторная отправка с тем же ключом и с изменённым текстом, допустимые действия с вложением, нумерация, очистка черновика и сохранение более новых меток. Мок базы подтверждает отсутствие повторной записи. Набор [`test_accompaniment_submission.py`](https://github.com/wxnlw/mybusiness-refactoring/blob/main/backend/unit_tests/test_accompaniment_submission.py). [Коммит с тестами](https://github.com/wxnlw/mybusiness-refactoring/commit/739f7da2a86d5f7bed63c3fbf0298bc96d20e0e2).


---

## Файл: `backend/app/diagnostic/worker.py`

### Исправление 2

**Коммит** [81b8ded](https://github.com/wxnlw/mybusiness-refactoring/commit/81b8ded1973ba2eda164d4b012bf28fd043dd28f)

<details>
<summary>До рефакторинга</summary>

```python
async def process_diagnostic(
    user_id: UUID,
    db_factory: async_sessionmaker[AsyncSession],
    ai_client=None,
    *,
    version: int = DIAGNOSTIC_VERSIONS[Audience.STUDENT],
) -> bool:
    """Захватывает и завершает одно сохранённое диагностическое задание."""
    async with db_factory() as db, db.begin():
        await lock_user(db, user_id)
        attempt = await db.get(Diagnostic, (user_id, version), populate_existing=True)
        if (
            attempt is None
            or attempt.status != "checking"
            or attempt.check_deadline is None
            or attempt.check_deadline > utcnow()
        ):
            return False
        check_id = uuid4()
        attempt.check_id = check_id
        attempt.check_deadline = utcnow() + timedelta(seconds=CHECK_LEASE_SECONDS)
        answers = dict(attempt.answers)
        questions = await get_questions(db, attempt.version)

    try:
        scores = await score_answers(ai_client or get_deepseek(), questions, answers)
    except CheckUnavailable:
        await release_check(user_id, version, db_factory, check_id)
        return True
    except asyncio.CancelledError:
        await release_check(user_id, version, db_factory, check_id, requeue=True)
        raise
    except Exception:
        await release_check(user_id, version, db_factory, check_id)
        logger.exception("Diagnostic check failed for user %s", user_id)
        return False

    async with db_factory() as db, db.begin():
        await lock_user(db, user_id)
        attempt = await db.get(Diagnostic, (user_id, version), populate_existing=True)
        if attempt is None or attempt.check_id != check_id or attempt.status != "checking":
            return False
        attempt.scores = scores
        attempt.status = "completed"
        attempt.check_id = None
        attempt.check_deadline = None
        attempt.check_unavailable = False
        await db.flush()
        for track_id, score in scores.items():
            optional_step_ids = await db.scalars(
                select(Step.id).where(
                    Step.track_id == track_id,
                    Step.optional_rank <= max(0, score - 1),
                )
            )
            for step_id in optional_step_ids:
                await db.execute(
                    insert(DiagnosticCredit)
                    .values(
                        user_id=user_id,
                        step_id=step_id,
                        diagnostic_version=attempt.version,
                        credited_at=utcnow(),
                    )
                    .on_conflict_do_nothing(index_elements=[DiagnosticCredit.user_id, DiagnosticCredit.step_id])
                )
        await finish_if_ready(db, user_id, AUDIENCES_BY_VERSION[version])
    return True
```

</details>

**Что не так**

Метод захватывает задание, получает оценку, обрабатывает ошибки, записывает результат и начисляет зачёты. Логика SQL отвлекает от проверки актуальности фонового задания.

**Как это могло произойти**

Со слов студента: «История появления этих участков мне неизвестна».

<details>
<summary>После рефакторинга</summary>

```python
async def process_diagnostic(
    user_id: UUID,
    db_factory: async_sessionmaker[AsyncSession],
    ai_client=None,
    *,
    version: int = DIAGNOSTIC_VERSIONS[Audience.STUDENT],
) -> bool:
    """Захватывает и завершает одно сохранённое диагностическое задание."""
    async with db_factory() as db, db.begin():
        await lock_user(db, user_id)
        attempt = await db.get(Diagnostic, (user_id, version), populate_existing=True)
        if (
            attempt is None
            or attempt.status != "checking"
            or attempt.check_deadline is None
            or attempt.check_deadline > utcnow()
        ):
            return False
        check_id = uuid4()
        attempt.check_id = check_id
        attempt.check_deadline = utcnow() + timedelta(seconds=CHECK_LEASE_SECONDS)
        answers = dict(attempt.answers)
        questions = await get_questions(db, attempt.version)

    try:
        scores = await score_answers(ai_client or get_deepseek(), questions, answers)
    except CheckUnavailable:
        await release_check(user_id, version, db_factory, check_id)
        return True
    except asyncio.CancelledError:
        await release_check(user_id, version, db_factory, check_id, requeue=True)
        raise
    except Exception:
        await release_check(user_id, version, db_factory, check_id)
        logger.exception("Diagnostic check failed for user %s", user_id)
        return False

    async with db_factory() as db, db.begin():
        await lock_user(db, user_id)
        attempt = await db.get(Diagnostic, (user_id, version), populate_existing=True)
        if attempt is None or attempt.check_id != check_id or attempt.status != "checking":
            return False
        await _save_diagnostic_result(db, attempt, user_id, scores)
        await finish_if_ready(db, user_id, AUDIENCES_BY_VERSION[version])
    return True


async def _save_diagnostic_result(
    db: AsyncSession, attempt: Diagnostic, user_id: UUID, scores: dict[str, int]
) -> None:
    attempt.scores = scores
    attempt.status = "completed"
    attempt.check_id = None
    attempt.check_deadline = None
    attempt.check_unavailable = False
    await db.flush()
    for track_id, score in scores.items():
        optional_step_ids = await db.scalars(
            select(Step.id).where(
                Step.track_id == track_id,
                Step.optional_rank <= max(0, score - 1),
            )
        )
        for step_id in optional_step_ids:
            await db.execute(
                insert(DiagnosticCredit)
                .values(
                    user_id=user_id,
                    step_id=step_id,
                    diagnostic_version=attempt.version,
                    credited_at=utcnow(),
                )
                .on_conflict_do_nothing(index_elements=[DiagnosticCredit.user_id, DiagnosticCredit.step_id])
            )
```

</details>

**Приём рефакторинга**

Извлечение метода.

**Почему выбран приём**

Запись результата и начисление зачётов относятся к одному этапу. Он остался внутри прежней транзакции. Вызов AI и обработка ошибок сохранили свои места.

**Тестирование**

Проверены истёкший и действующий срок захвата, успешное сохранение оценки с зачётами, сбой AI, отмена и устаревший результат. Набор [`test_diagnostic_worker.py`](https://github.com/wxnlw/mybusiness-refactoring/blob/main/backend/unit_tests/test_diagnostic_worker.py). [Коммит с тестами](https://github.com/wxnlw/mybusiness-refactoring/commit/739f7da2a86d5f7bed63c3fbf0298bc96d20e0e2).


---

## Файл: `frontend/src/pages/TrackLessonPage/TrackLessonPage.tsx`

### Исправление 3

**Коммит** [75a3524](https://github.com/wxnlw/mybusiness-refactoring/commit/75a35240e84a974ceceff969bb9f142c52f4dd38)

<details>
<summary>До рефакторинга</summary>

```tsx
          {written && (
            <textarea
              className={styles.textarea}
              aria-label="Ваш ответ"
              value={typeof answer === "string" ? answer : ""}
              readOnly={!editable || busy}
              onChange={(event) => saveDraft(event.target.value)}
            />
          )}
          {step.type === "choice" && (
            <div className={styles.optionsList} role="group" aria-label="Варианты ответа">
              {step.options?.choices?.map((option) => (
                <button
                  key={option.id}
                  type="button"
                  className={styles.optionBtn}
                  disabled={!editable || busy}
                  aria-pressed={answer === option.id}
                  onClick={() => saveDraft(option.id)}
                >
                  <span className={styles.choiceMark} aria-hidden="true" />
                  {option.text}
                </button>
              ))}
            </div>
          )}
          {step.type === "matching" && step.options?.left && step.options.right && (
            <div className={styles.optionsList}>
              {step.options.left.map((item) => (
                <CustomSelect
                  key={item.id}
                  label={item.text}
                  placeholder="Выберите соответствие"
                  value={typeof answer === "object" ? (answer[item.id] ?? "") : ""}
                  options={
                    step.options?.right?.map((option) => ({ id: option.id, label: option.text })) ?? []
                  }
                  disabled={!editable || busy}
                  onChange={(value) => {
                    const next = { ...(typeof answer === "object" ? answer : {}) }
                    for (const key of Object.keys(next)) if (next[key] === value) delete next[key]
                    next[item.id] = value
                    saveDraft(next)
                  }}
                />
              ))}
            </div>
          )}
```

</details>

**Что не так**

Компонент урока одновременно ведёт автосохранение и проверку и описывает разметку всех способов ввода. Из-за этого правки интерфейса перемешаны с логикой запросов.

**Как это могло произойти**

Со слов студента: «История появления этих участков мне неизвестна».

<details>
<summary>После рефакторинга</summary>

```tsx
          <LessonAnswerFields
            step={step}
            answer={answer}
            disabled={!editable || busy}
            onAnswerChange={saveDraft}
          />

import CustomSelect from "../../components/CustomSelect/CustomSelect"
import type { LearningAnswer, LearningStep } from "../../api/learning"
import styles from "./TrackLessonPage.module.css"

export default function LessonAnswerFields({ step, answer, disabled, onAnswerChange }: {
  step: Pick<LearningStep, "type" | "options">
  answer: LearningAnswer
  disabled: boolean
  onAnswerChange: (answer: LearningAnswer) => void
}) {
  const written = step.type === "written" || step.type === "final"

  return (
    <>
      {written && (
        <textarea
          className={styles.textarea}
          aria-label="Ваш ответ"
          value={typeof answer === "string" ? answer : ""}
          readOnly={disabled}
          onChange={(event) => onAnswerChange(event.target.value)}
        />
      )}
      {step.type === "choice" && (
        <div className={styles.optionsList} role="group" aria-label="Варианты ответа">
          {step.options?.choices?.map((option) => (
            <button
              key={option.id}
              type="button"
              className={styles.optionBtn}
              disabled={disabled}
              aria-pressed={answer === option.id}
              onClick={() => onAnswerChange(option.id)}
            >
              <span className={styles.choiceMark} aria-hidden="true" />
              {option.text}
            </button>
          ))}
        </div>
      )}
      {step.type === "matching" && step.options?.left && step.options.right && (
        <div className={styles.optionsList}>
          {step.options.left.map((item) => (
            <CustomSelect
              key={item.id}
              label={item.text}
              placeholder="Выберите соответствие"
              value={typeof answer === "object" ? (answer[item.id] ?? "") : ""}
              options={
                step.options?.right?.map((option) => ({ id: option.id, label: option.text })) ?? []
              }
              disabled={disabled}
              onChange={(value) => {
                const next = { ...(typeof answer === "object" ? answer : {}) }
                for (const key of Object.keys(next)) if (next[key] === value) delete next[key]
                next[item.id] = value
                onAnswerChange(next)
              }}
            />
          ))}
        </div>
      )}
    </>
  )
}
```

</details>

**Приём рефакторинга**

Извлечение метода.

**Почему выбран приём**

Отрисовка полей получает текущий ответ и передаёт изменения через callback. В дочерний компонент перенесены текстовый ответ, выбор варианта и сопоставление. Порядок действий при автосохранении остался в карточке урока.

**Проверка**

Полная сборка frontend (`npm run build`) завершена после отдельного исправления пропущенного `project_audience`. Проверены TypeScript и production-сборка Vite. Сам рефакторинг полей ответа не менял правила ввода и вызов автосохранения.

[Диаграммы классов и схемы до и после](https://github.com/wxnlw/mybusiness-refactoring/blob/main/docs/refactoring/diagrams.md)

### Как запустить юнит-тесты

```powershell
cd backend
uv run --locked python -m unittest discover -s unit_tests -v
```

27 тестов сопровождения и диагностики, а также 15 тестов подбора наставника прошли на исходном коммите `34cf693` и итоговом коде с настоящими зависимостями из `uv.lock`. Внешние границы заменяют сами тесты. Подмены SDK ради запуска не использовались.


[Карта тестовых приёмов и команды](https://github.com/wxnlw/mybusiness-refactoring/blob/main/docs/refactoring/testing.md) · [Классы до и после](https://github.com/wxnlw/mybusiness-refactoring/blob/main/docs/refactoring/class-comparison.md).
