# Проверки дополнительных изменений

Эта карта описывает набор после второго этапа. После продолжения текущий набор составляет 342 теста. См. [актуальные проверки](next-testing.md).


Полный набор без PostgreSQL: **156 backend unit-тестов, 86 frontend unit-тестов и 6 HTTP-тестов**, всего **248**. Все проверки прошли, пропусков в этих трёх наборах нет. Ruff, TypeScript и production-сборка прошли. Vite выводит предупреждение о размере общего JavaScript-чанка, оно не связано с ошибкой сборки.

## Запуск

Из корня репозитория:

```powershell
cd backend
uv sync --locked
uv run --locked python -m unittest discover -s unit_tests -v
uv run --locked python -m unittest discover -s http_tests -v
uv run --locked ruff check .
cd ../frontend
npm ci
npm test
npm run build
```

Нужны Python 3.10+ и Node.js 24. Если окружение backend уже создано, вместо `uv run --locked python` на Windows можно использовать `.\.venv\Scripts\python.exe`.

## Backend

| Файл в `backend/unit_tests` | Тестов | Основные проверки |
|---|---:|---|
| [test_accompaniment_submission.py](../../backend/unit_tests/test_accompaniment_submission.py) | 19 | Повторы запросов, файлы, нумерация, очистка и независимые часы черновика |
| [test_accompaniment_templates.py](../../backend/unit_tests/test_accompaniment_templates.py) | 8 | Три аудитории, порядок и значения шаблонов, уже существующий план и fallback |
| [test_ai_demo.py](../../backend/unit_tests/test_ai_demo.py) | 11 | Пять сценариев, порог ответа, лимит рекомендаций, пустые данные и выбор режима |
| [test_ai_transport.py](../../backend/unit_tests/test_ai_transport.py) | 4 | Временный отказ, постоянный отказ, неверный JSON и предел повторов |
| [test_answer_validation.py](../../backend/unit_tests/test_answer_validation.py) | 22 | Классы допустимых ответов, полнота, типы, чужие и повторяющиеся ID |
| [test_attachment_access.py](../../backend/unit_tests/test_attachment_access.py) | 12 | Выбор источника, роли, порядок отказов и реальная выдача временного файла |
| [test_attachment_storage.py](../../backend/unit_tests/test_attachment_storage.py) | 11 | Форматы, сигнатуры, лимит и лимит+1, имя файла и защита пути |
| [test_attempt_state.py](../../backend/unit_tests/test_attempt_state.py) | 8 | Новый и существующий зачёт, отказ, сбой и результат извлечения анкеты |
| [test_diagnostic_state.py](../../backend/unit_tests/test_diagnostic_state.py) | 10 | Переходы состояния диагностики, время и актуальность захвата |
| [test_diagnostic_worker.py](../../backend/unit_tests/test_diagnostic_worker.py) | 9 | Завершение, AI-ошибка, отмена и устаревший результат |
| [test_learning_check_context.py](../../backend/unit_tests/test_learning_check_context.py) | 8 | Идентификаторы проверки, блокировки, stale, ошибка и извлечение анкеты |
| [test_mentor_match_score.py](../../backend/unit_tests/test_mentor_match_score.py) | 15 | Веса, аудитории, регистр, длина слова и ограничение вклада слов |
| [test_project_questionnaire.py](../../backend/unit_tests/test_project_questionnaire.py) | 9 | Частичное обновление, неизменённые поля, версия и запрет смены аудитории |
| [test_task_draft.py](../../backend/unit_tests/test_task_draft.py) | 10 | Равные и старые метки, None, независимость текста и файла, очистка и восстановление |

## Frontend

| Файл в `frontend/tests` | Тестов | Основные проверки |
|---|---:|---|
| [attachmentEdit.test.mjs](../../frontend/tests/attachmentEdit.test.mjs) | 13 | Сохранённые и несохранённые изменения, действия keep/replace/remove, подпись запроса и неизменяемость |
| [authValidation.test.mjs](../../frontend/tests/authValidation.test.mjs) | 46 | Матрица режимов, Unicode, почта, пароль, границы длины и сообщения |
| [matchingAnswer.test.mjs](../../frontend/tests/matchingAnswer.test.mjs) | 10 | Перенос пары, сохранение остальных пар и исходного объекта |
| [projectPresentation.test.mjs](../../frontend/tests/projectPresentation.test.mjs) | 8 | Четыре статуса, маршруты, подписи и прежний fallback |
| [questionnaire.test.mjs](../../frontend/tests/questionnaire.test.mjs) | 9 | Каталог полей, гидратация, null, исключение метаданных и две проверки полноты |

## Тестовые приёмы и взаимодействия

- Классы эквивалентности: допустимый и недопустимый формат файла, разные виды ответа и разные состояния проекта.
- Граничные значения: размер файла на лимите и на один байт больше, длина пароля 7/8 и 256/257, длина слова 3/4, шесть и семь совпадений.
- Комбинации условий: вход и регистрация в обычном и упрощённом режиме, роль и источник вложения, полное и частичное сопоставление.
- Последовательности состояний: сохранение, повторная отправка, восстановление после возврата, актуальная и устаревшая проверка.
- Моки взаимодействий: `assert_awaited_once_with`, `assert_not_awaited`, `assert_not_called` и число `flush` проверяют правильные ID, отсутствие повторной загрузки или зачёта и отказ до дальнейших операций.

## Границы проверки

`backend/http_tests` проверяет шесть сценариев настоящих FastAPI-маршрутов и middleware. База и авторизация заменены контролируемыми зависимостями.

В `test_attachment_access.py` вызывается настоящий обработчик скачивания. Его `FileResponse` дополнительно выполняется через ASGITransport с настоящим файлом во временном каталоге. База и проектные сервисы заменены. Это не полный сценарий FastAPI-маршрутизации и не проверка PostgreSQL.

Frontend-тесты проверяют чистые правила, они не нажимают кнопки в браузере. В частности, attachmentEdit.test.mjs не выполняет фактическую загрузку и не моделирует сетевой отказ компонента, а проверяет действия для сохранённого и несохранённого состояния. TypeScript и сборка подтверждают подключение модулей к компонентам. Сетевой AI в тестах не вызывается, его результат и транспорт подменены.

Существующие PostgreSQL-тесты в `backend/tests` сохранены. Для их запуска требуется отдельная подготовленная тестовая база, в число 248 они не включены. Из них четыре сценария повторов AI дополнительно выполняются в изолированном unittest-наборе без базы.

Все 42 unit-теста первоначального этапа ранее прошли на исходном коммите `34cf693`. После переноса методов тестовые данные черновика, диагностики и наставника используют настоящие ORM-модели. Прежние утверждения и ожидаемые результаты сохранены. Это не утверждение, что все новые тесты с новыми интерфейсами запускаются на старой версии кода.
