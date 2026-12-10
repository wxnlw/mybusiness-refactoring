# Дублирование кода

Два сценария содержат одинаковое правило. При изменении правила одна копия может остаться со старым поведением.

## Файл: `backend/app/accompaniment/service.py`

### Исправление 1

**Коммит** `af3d3be2fc5a216522d0fe5100a6124c896486a6` в локальной истории.

**До рефакторинга**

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

**Что не так**

Черновик и сдача независимо проверяли наличие файла и вызывали его загрузку. Изменение сообщения об ошибке или способа загрузки потребовало бы двух правок.

**Как это могло произойти**

Со слов студента: «История появления этих участков мне неизвестна».

**После рефакторинга**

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

**Приём рефакторинга**

Извлечение метода.

**Почему выбран приём**

Общий шаг принимает сессию и файл и возвращает идентификатор вложения. Условия вызова остаются прежними. Черновик по-прежнему учитывает время обновления, а сдача сохраняет выбранное вложение.
