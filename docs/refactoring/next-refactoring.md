# Продолжение рефакторинга

Исходная версия этого этапа: [8f12f59](https://github.com/wxnlw/mybusiness-refactoring/commit/8f12f5949d8218676ca3bd743d8c3c5691c8ae00). Добавлено десять изменений в пяти существующих Issues. Они не повторяют прежние 21 изменение.

| Issue и исправление | Изменение | Коммит | Приём |
|---|---|---|---|
| [№ 11, исправление 4](https://github.com/wxnlw/mybusiness-refactoring/issues/11#исправление-4) | План сопровождения собирается по задачам | [d2c1aa0](https://github.com/wxnlw/mybusiness-refactoring/commit/d2c1aa02148be320273fdf73f4300d413a41a15d) | Извлечение метода |
| [№ 11, исправление 5](https://github.com/wxnlw/mybusiness-refactoring/issues/11#исправление-5) | Этапы рекомендации наставников разделены | [91e5f9d](https://github.com/wxnlw/mybusiness-refactoring/commit/91e5f9d11251d754eef39b80e2e0ad2283476398) | Извлечение метода |
| [№ 11, исправление 6](https://github.com/wxnlw/mybusiness-refactoring/issues/11#исправление-6) | Закрытые и свободные ответы оцениваются по этапам | [18a6d54](https://github.com/wxnlw/mybusiness-refactoring/commit/18a6d541179ab82f9c7b40919c4f373a2ee75ef2) | Извлечение метода |
| [№ 11, исправление 7](https://github.com/wxnlw/mybusiness-refactoring/issues/11#исправление-7) | Обновление доступности уроков выделено из кэша | [76a64fd](https://github.com/wxnlw/mybusiness-refactoring/commit/76a64fdd94e9f3b71cb84b8ee9daab1a44b2a091) | Извлечение метода |
| [№ 11, исправление 8](https://github.com/wxnlw/mybusiness-refactoring/issues/11#исправление-8) | Описание ошибок API разделено по правилам | [67258bc](https://github.com/wxnlw/mybusiness-refactoring/commit/67258bc52fe83261dd5306dfdcc54a3f04cb57cd) | Извлечение метода |
| [№ 12, исправление 3](https://github.com/wxnlw/mybusiness-refactoring/issues/12#исправление-3) | Общая сборка ответа урока и трека | [4a8d6b8](https://github.com/wxnlw/mybusiness-refactoring/commit/4a8d6b8fba99ee1952bc46c3f56e721c8cfa5a5c) | Извлечение метода |
| [№ 4, исправление 3](https://github.com/wxnlw/mybusiness-refactoring/issues/4#исправление-3) | Название и значок результата собраны вместе | [2160e98](https://github.com/wxnlw/mybusiness-refactoring/commit/2160e988f664d60acf0b819496c0821c4f190d34) | Замена поля-массива объектом |
| [№ 8, исправление 3](https://github.com/wxnlw/mybusiness-refactoring/issues/8#исправление-3) | Правила повторов отделены от AI-клиента | [7ef4130](https://github.com/wxnlw/mybusiness-refactoring/commit/7ef4130767a9737096228c280bfcf8911524d451) | Извлечение класса |
| [№ 10, исправление 5](https://github.com/wxnlw/mybusiness-refactoring/issues/10#исправление-5) | Статус проекта вычисляется отдельно | [007fe7e](https://github.com/wxnlw/mybusiness-refactoring/commit/007fe7ea8916f73f522cd9cdd162ed7d8cdff60c) | Разбиение условного оператора |
| [№ 10, исправление 6](https://github.com/wxnlw/mybusiness-refactoring/issues/10#исправление-6) | Доступ к заявке проверяется отдельным правилом | [8831e53](https://github.com/wxnlw/mybusiness-refactoring/commit/8831e53da4485b8dbe7ed8b174508194289947c2) | Разбиение условного оператора |

Каждый коммит содержит проблему, применённый приём, обоснование выбора и результат. В Issues приведены фрагменты из реальных версий соответствующего коммита. Возможные причины сформулированы как предположения, а не как установленная история разработки.

## Границы изменений

Объединение названия и значка результата устраняет два параллельных массива. Название «Группы данных» взято из [ТЗ лабораторной](https://docs.google.com/document/d/1V3DjPLP75ckyx8oAkImmEqNmrri2tGhX_cdl4aoLK94/edit). В коротком перечне из 20 запахов лекции этого названия нет. Приём замены массива объектом адаптирован к именованным записям TypeScript. Предположение о порядке результатов сервера этим изменением не исправляется.

Выделение RetryPolicy рассматривает новые правила повторов. Ранее из того же клиента отдельно были вынесены демонстрационные ответы. Это разные части кода и разные обязанности. Для совместимости сохранён импорт CheckUnavailable из app.ai.client и приватные точки подмены задержки в тестах.

Разделение оценки диагностики оставляет подготовку закрытых баллов и свободных ответов в одном проходе. Проверка точного набора ID выполняется перед объединением баллов. Вызов AI для пустого списка свободных ответов сохранён, поскольку это часть исходного поведения.

Изменения OpenAPI касаются только описания контракта. Проверка доступа и CSRF во время запросов не менялась.

- [Диаграммы до и после](next-diagrams.md).
- [Проверки, команды и ограничения](next-testing.md).
