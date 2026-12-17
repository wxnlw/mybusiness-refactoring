# Дополнительные изменения

Исходная версия этого этапа: [0c709a0](https://github.com/wxnlw/mybusiness-refactoring/commit/0c709a07c011710e980f2470fb139a14fd725fdd). Выполнено 15 изменений семи типов. На каждый тип недостатка заведён один Issue, каждое изменение сохранено отдельным коммитом.

| Изменение | Недостаток и разбор | Коммит |
|---|---|---|
| Именованный шаблон задачи | [Группы данных, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/4#исправление-1) | [859f57f](https://github.com/wxnlw/mybusiness-refactoring/commit/859f57f8f739d58b0e4445d29d129119a8ff5775) |
| Один объект контекста проверки | [Группы данных, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/4#исправление-2) | [fdedef0](https://github.com/wxnlw/mybusiness-refactoring/commit/fdedef039df09ab0fcdb3f0b70aff23a52b0c62e) |
| Правила обновления черновика внутри TaskDraft | [Классы данных, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/5#исправление-1) | [937a4d4](https://github.com/wxnlw/mybusiness-refactoring/commit/937a4d42eb464c65651c4ffa5c4c528fc8169c56) |
| Переходы состояния диагностики внутри Diagnostic | [Классы данных, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/5#исправление-2) | [fce32ba](https://github.com/wxnlw/mybusiness-refactoring/commit/fce32ba32808e086e6b48455cb24a211cfe9a3b4) |
| Результат и освобождение проверки внутри Attempt | [Классы данных, исправление 3](https://github.com/wxnlw/mybusiness-refactoring/issues/5#исправление-3) | [d5ffad2](https://github.com/wxnlw/mybusiness-refactoring/commit/d5ffad2138082022c99483bec5018b8e4df0d2cd) |
| Обновление анкеты рядом с данными Project | [Завистливые функции, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/6#исправление-1) | [40c5660](https://github.com/wxnlw/mybusiness-refactoring/commit/40c5660f99cbaa8b307d0f4c68c3bf7014f0a022) |
| Расчёт соответствия в профиле наставника | [Завистливые функции, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/6#исправление-2) | [800a15a](https://github.com/wxnlw/mybusiness-refactoring/commit/800a15aa3689b3b806ad8c05f312d2eefe6669c1) |
| Изменение вложения как объект с поведением | [Одержимость элементарными типами, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/7#исправление-1) | [3c269c7](https://github.com/wxnlw/mybusiness-refactoring/commit/3c269c7c198a6018fdb45719f7655ae7e5b9e366) |
| Демо-сценарии отделены от AI-транспорта | [Расходящиеся модификации, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/8#исправление-1) | [bab246a](https://github.com/wxnlw/mybusiness-refactoring/commit/bab246a650fa37def5d31fe186658682c3d8e297) |
| Хранилище вложений отделено от задач | [Расходящиеся модификации, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/8#исправление-2) | [746c7aa](https://github.com/wxnlw/mybusiness-refactoring/commit/746c7aa3dd68e11a0a9678e0bc7b7ad7b3c17ffe) |
| Один список полей анкеты для экранов | [Стрельба дробью, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/9#исправление-1) | [252a8a6](https://github.com/wxnlw/mybusiness-refactoring/commit/252a8a6399833f6b8cfe0dfcd1c64e205065164e) |
| Отдельные проверки форматов ответа | [Условная сложность, исправление 1](https://github.com/wxnlw/mybusiness-refactoring/issues/10#исправление-1) | [37578f1](https://github.com/wxnlw/mybusiness-refactoring/commit/37578f1bbf8e342b93400bc3b0f61951ce3f5908) |
| Понятные проверки полей регистрации | [Условная сложность, исправление 2](https://github.com/wxnlw/mybusiness-refactoring/issues/10#исправление-2) | [63132dc](https://github.com/wxnlw/mybusiness-refactoring/commit/63132dc4d9d8c6a08ad74008e5c6df822ce050fa) |
| Одна таблица представления статуса проекта | [Условная сложность, исправление 3](https://github.com/wxnlw/mybusiness-refactoring/issues/10#исправление-3) | [c1a4d1e](https://github.com/wxnlw/mybusiness-refactoring/commit/c1a4d1eb07701dba6b97a10820e808413dd7d273) |
| Явный выбор источника вложения и проверка доступа | [Условная сложность, исправление 4](https://github.com/wxnlw/mybusiness-refactoring/issues/10#исправление-4) | [65ae250](https://github.com/wxnlw/mybusiness-refactoring/commit/65ae250974c3fd2b386a587e70945ea9a79579b7) |

[Диаграммы до и после](additional-diagrams.md) показывают перенос поведения и зависимостей. [Проверки](additional-testing.md) содержат команды, состав наборов и ограничения.
Форматы API, значения статусов, ограничения базы и правила переходов сохранены. Дополнительных миграций базы нет.
