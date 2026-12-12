# Учебный рефакторинг «Мой бизнес»

Подготовлены шесть законченных примеров. Короткие примеры можно объяснять первыми. Исходная версия проекта: [34cf693](https://github.com/wxnlw/mybusiness-refactoring/commit/34cf693).

| Пример | Issue | Коммит | Что показать |
|---|---|---|---|
| Числа в подборе наставника | [Магические константы](https://github.com/wxnlw/mybusiness-refactoring/issues/3) | [4856b69](https://github.com/wxnlw/mybusiness-refactoring/commit/4856b695ac1b5bc97d3a01b346986b836ffba25a) | Разный смысл двух чисел 6 и двух чисел 4, 15 тестов |
| Общее правило сопоставления | [Дублирование, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/2) | [a67fcfc](https://github.com/wxnlw/mybusiness-refactoring/commit/a67fcfc679d8cb1b699f01d112f471e505a8e63a) | Два callback и одна общая функция, 10 тестов |
| Отправка работы | [Длинный метод, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/1) | [8a98928](https://github.com/wxnlw/mybusiness-refactoring/commit/8a98928912ffa36435fbd8532f17512c8782897e) | Расчёт номера, создание сдачи и сброс черновика |
| Фоновая диагностика | [Длинный метод, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/1) | [81b8ded](https://github.com/wxnlw/mybusiness-refactoring/commit/81b8ded1973ba2eda164d4b012bf28fd043dd28f) | Сохранение оценки и начисление зачётов в прежней транзакции |
| Карточка урока | [Длинный метод, исправление 3](https://github.com/wxnlw/mybusiness-refactoring/issues/1) | [75a3524](https://github.com/wxnlw/mybusiness-refactoring/commit/75a35240e84a974ceceff969bb9f142c52f4dd38) | Отдельный LessonAnswerFields, автосохранение в карточке |
| Проверка и загрузка файла | [Дублирование, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/2) | [af3d3be](https://github.com/wxnlw/mybusiness-refactoring/commit/af3d3be2fc5a216522d0fe5100a6124c896486a6) | Общая операция замены вложения |

Пять чисел в одной формуле разобраны как связанная группа, а не как пять независимых недостатков. Существовавшие исправления и история сохранены. Ветка `refactor/duplicate-code` использована повторно и обновлена от актуального `main`.

## Материалы

- [Простой текст защиты](defense.md).
- [Соответствие ТЗ и учёт баллов](compliance.md).
- [Команды и карта тестов](testing.md).
- [Классы до и после с объяснением связей](class-comparison.md).
- [Схемы действий до и после](diagrams.md).
- [Полный разбор длинных методов](long-method.md).
- [Полный разбор дублирования](duplicate-code.md).
- [Полный разбор констант](magic-constants.md).

## Проверки

42 backend unit-теста, 6 HTTP-тестов и 10 frontend-тестов прошли локально. Все 42 backend unit-теста также прошли на первоначальном коммите `34cf693` с настоящими locked-зависимостями. Порядок запуска и ограничения указаны в [карте тестов](testing.md).

[Workflow Checks](https://github.com/wxnlw/mybusiness-refactoring/actions/workflows/checks.yml) запускает unit-тесты, HTTP-тесты, Ruff, frontend-тесты и production-сборку. Он не подключается к PostgreSQL и не проверяет настоящий AI.

Отдельно [исправлены ошибка проверки прав и пропущенное поле запроса](https://github.com/wxnlw/mybusiness-refactoring/commit/9aeedd056ffc43b4221acf8920742e310085ef7b). Эти изменения не посчитаны учебным рефакторингом с сохранением поведения.

## Порядок защиты

Показывать один недостаток целиком: цитата исходника, последствия, причина, диаграмма, тесты, коммит с объяснением приёма, результат. Следующий пример сдавать после проверки предыдущего преподавателем. Для первого объяснения удобнее константы или сопоставление пар.

Для зачёта нужен минимум 9 баллов и хотя бы один принятый полностью недостаток. Автоматически гарантировать эту сумму нельзя: сложность исправлений, достаточность тестирования и бонусы оценивает преподаватель. Подробный условный расчёт без обещания оценки приведён в [соответствии ТЗ](compliance.md).
