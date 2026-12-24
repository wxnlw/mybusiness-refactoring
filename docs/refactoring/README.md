# Рефакторинг «Мой бизнес»

Исходная версия проекта: [34cf693](https://github.com/wxnlw/mybusiness-refactoring/commit/34cf693). Каталог содержит 31 изменение, сгруппированное под десятью названиями запахов. Для контекстных случаев указаны границы классификации. Первые шесть приведены ниже, ещё 15 разобраны в [дополнительных изменениях](additional-refactoring.md), а следующие десять в [продолжении рефакторинга](next-refactoring.md).

## Разделы по запахам

Номер раздела указан в начале названия Issue. Системные номера GitHub сохранены.

| Раздел | Issue |
|---|---|
| [1. Длинный метод](https://github.com/wxnlw/mybusiness-refactoring/issues/11) | #11 |
| [2. Дублирование кода](https://github.com/wxnlw/mybusiness-refactoring/issues/12) | #12 |
| [3. Магические константы](https://github.com/wxnlw/mybusiness-refactoring/issues/3) | #3 |
| [4. Группы данных](https://github.com/wxnlw/mybusiness-refactoring/issues/4) | #4 |
| [5. Классы данных](https://github.com/wxnlw/mybusiness-refactoring/issues/5) | #5 |
| [6. Завистливые функции](https://github.com/wxnlw/mybusiness-refactoring/issues/6) | #6 |
| [7. Одержимость элементарными типами](https://github.com/wxnlw/mybusiness-refactoring/issues/7) | #7 |
| [8. Расходящиеся модификации](https://github.com/wxnlw/mybusiness-refactoring/issues/8) | #8 |
| [9. Стрельба дробью](https://github.com/wxnlw/mybusiness-refactoring/issues/9) | #9 |
| [10. Условная сложность](https://github.com/wxnlw/mybusiness-refactoring/issues/10) | #10 |

## Первоначальные изменения

| Изменение | Issue | Коммит | Результат |
|---|---|---|---|
| Числа в подборе наставника | [Магические константы](https://github.com/wxnlw/mybusiness-refactoring/issues/3) | [91a60f3](https://github.com/wxnlw/mybusiness-refactoring/commit/91a60f3dc4e775a37a79665a455596542ae61f2f) | Значения весов, порога длины слова и потолка совпадений именованы, формула сохранена |
| Общее правило сопоставления | [Дублирование, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/12) | [5003074](https://github.com/wxnlw/mybusiness-refactoring/commit/500307451e5c1f38eb3d7cb7a5259f1874244a9e) | Два обработчика используют одну чистую функцию |
| Отправка работы | [Длинный метод, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/11) | [8a98928](https://github.com/wxnlw/mybusiness-refactoring/commit/8a98928912ffa36435fbd8532f17512c8782897e) | Расчёт номера и сброс черновика выделены из основного сценария |
| Фоновая диагностика | [Длинный метод, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/11) | [81b8ded](https://github.com/wxnlw/mybusiness-refactoring/commit/81b8ded1973ba2eda164d4b012bf28fd043dd28f) | Сохранение оценки и начисление зачётов выделены в функцию внутри прежней транзакции |
| Карточка урока | [Длинный метод, исправление 3](https://github.com/wxnlw/mybusiness-refactoring/issues/11) | [75a3524](https://github.com/wxnlw/mybusiness-refactoring/commit/75a35240e84a974ceceff969bb9f142c52f4dd38) | Поля ответа выделены в LessonAnswerFields, автосохранение осталось в карточке |
| Проверка и загрузка файла | [Дублирование, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/12) | [af3d3be](https://github.com/wxnlw/mybusiness-refactoring/commit/af3d3be2fc5a216522d0fe5100a6124c896486a6) | Черновик и отправка работы используют общую операцию замены вложения |

Пять чисел в одной формуле разобраны как связанная группа одного исправления. Ветка `refactor/duplicate-code` использована повторно и обновлена от актуального `main`.

## Дополнительные изменения

- [15 изменений и семь новых Issues](additional-refactoring.md).
- [Диаграммы дополнительных изменений](additional-diagrams.md).
- [Полный набор проверок](additional-testing.md).

## Разборы первоначального этапа

- [Длинные методы](long-method.md).
- [Дублирование кода](duplicate-code.md).
- [Магические константы](magic-constants.md).
- [Классы до и после с объяснением связей](class-comparison.md).
- [Схемы действий до и после](diagrams.md).
- [Команды запуска и карта проверок](testing.md).

## Проверки

Полный набор: 231 backend unit-тест, 6 HTTP-тестов и 105 frontend-тестов. Все 342 теста прошли локально. На третьем этапе добавлено 94 проверки. [Текущая карта тестов и ограничения](next-testing.md). Первоначальный набор содержал 42 backend unit-теста и 10 frontend-тестов. Все 42 backend unit-теста также прошли на первоначальном коммите `34cf693` с зависимостями из `uv.lock`. Команды и ограничения указаны в [карте проверок](testing.md).

[Workflow Checks](https://github.com/wxnlw/mybusiness-refactoring/actions/workflows/checks.yml) запускает unit-тесты, HTTP-тесты, Ruff, frontend-тесты и production-сборку. Он не подключается к PostgreSQL и не проверяет настоящий AI.

Отдельно [исправлены ошибка проверки прав и пропущенное поле запроса](https://github.com/wxnlw/mybusiness-refactoring/commit/513c9aef596e0961d4074959ad2db4c1ab1c10fd). Эти изменения являются исправлениями ошибок и отделены от рефакторинга с сохранением поведения.
