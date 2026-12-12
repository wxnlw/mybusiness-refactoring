# Рефакторинг «Мой бизнес»

Исходная версия проекта: [34cf693](https://github.com/wxnlw/mybusiness-refactoring/commit/34cf693). Каталог содержит шесть исправлений трёх типов недостатков.

| Изменение | Issue | Коммит | Результат |
|---|---|---|---|
| Числа в подборе наставника | [Магические константы](https://github.com/wxnlw/mybusiness-refactoring/issues/3) | [4856b69](https://github.com/wxnlw/mybusiness-refactoring/commit/4856b695ac1b5bc97d3a01b346986b836ffba25a) | Значения весов, порога длины слова и потолка совпадений именованы, формула сохранена |
| Общее правило сопоставления | [Дублирование, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/2) | [a67fcfc](https://github.com/wxnlw/mybusiness-refactoring/commit/a67fcfc679d8cb1b699f01d112f471e505a8e63a) | Два обработчика используют одну чистую функцию |
| Отправка работы | [Длинный метод, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/1) | [8a98928](https://github.com/wxnlw/mybusiness-refactoring/commit/8a98928912ffa36435fbd8532f17512c8782897e) | Расчёт номера и сброс черновика выделены из основного сценария |
| Фоновая диагностика | [Длинный метод, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/1) | [81b8ded](https://github.com/wxnlw/mybusiness-refactoring/commit/81b8ded1973ba2eda164d4b012bf28fd043dd28f) | Сохранение оценки и начисление зачётов выделены в функцию внутри прежней транзакции |
| Карточка урока | [Длинный метод, исправление 3](https://github.com/wxnlw/mybusiness-refactoring/issues/1) | [75a3524](https://github.com/wxnlw/mybusiness-refactoring/commit/75a35240e84a974ceceff969bb9f142c52f4dd38) | Поля ответа выделены в LessonAnswerFields, автосохранение осталось в карточке |
| Проверка и загрузка файла | [Дублирование, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/2) | [af3d3be](https://github.com/wxnlw/mybusiness-refactoring/commit/af3d3be2fc5a216522d0fe5100a6124c896486a6) | Черновик и отправка работы используют общую операцию замены вложения |

Пять чисел в одной формуле разобраны как связанная группа одного исправления. Ветка `refactor/duplicate-code` использована повторно и обновлена от актуального `main`.

## Разборы

- [Длинные методы](long-method.md).
- [Дублирование кода](duplicate-code.md).
- [Магические константы](magic-constants.md).
- [Классы до и после с объяснением связей](class-comparison.md).
- [Схемы действий до и после](diagrams.md).
- [Команды запуска и карта проверок](testing.md).

## Проверки

42 backend unit-теста, 6 HTTP-тестов и 10 frontend-тестов прошли локально. Все 42 backend unit-теста также прошли на первоначальном коммите `34cf693` с зависимостями из `uv.lock`. Команды и ограничения указаны в [карте проверок](testing.md).

[Workflow Checks](https://github.com/wxnlw/mybusiness-refactoring/actions/workflows/checks.yml) запускает unit-тесты, HTTP-тесты, Ruff, frontend-тесты и production-сборку. Он не подключается к PostgreSQL и не проверяет настоящий AI.

Отдельно [исправлены ошибка проверки прав и пропущенное поле запроса](https://github.com/wxnlw/mybusiness-refactoring/commit/9aeedd056ffc43b4221acf8920742e310085ef7b). Эти изменения являются исправлениями ошибок и отделены от рефакторинга с сохранением поведения.
