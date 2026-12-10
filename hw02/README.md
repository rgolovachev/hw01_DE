# ДЗ-2. Землетрясения в Airflow

Как в дз-1, беру события USGS за январь 2024 года с магнитудой от 5. Для повторяемости использую фиксированные GeoJSON из sample_data

## Слои

```text
GeoJSON -> extract_batch -> raw -> build_dbt_models -> stg -> validate_batch -> apply_batch -> ods
```

| Объект | Строка и ключ | Поля |
| --- | --- | --- |
| `raw.batches` | Файл, `batch_id` | `batch_id`, `file_sha256` - text, `loaded_at` - timestamptz |
| `raw.earthquake_events` | Наблюдение, `(batch_id, row_number)` | `batch_id` - text, `row_number` - integer, `payload` - jsonb |
| `stg.parsed_earthquakes`, `stg.earthquake_observations` | Наблюдение, проверяем пару `(batch_id, event_id)` | Поля `ods.earthquakes` и `batch_id` - text. Вторая модель добавляет `is_valid` - boolean |
| `ods.earthquakes` | Текущее событие, `event_id` | `event_id`, `place` - text, `happened_at`, `source_updated_at` - timestamptz, `magnitude`, `longitude`, `latitude`, `depth_km` - double precision |
| `ods.earthquake_history` | Версия события, `(event_id, valid_from)` | Поля события с `valid_from`, `valid_to` (timestamptz) вместо `source_updated_at`, плюс `is_current` - boolean |
| `ods.applied_batches` | Обработанный пакет, `batch_id` | `batch_id` - text, `applied_at` - timestamptz |

Raw копит исходный жсон по пакетам и сверяет sha-256 при повторе. В stg dbt строит два представления. Первое читает raw через `source()`, разбирает координаты и переводит время из unix миллисекунд. Второе берет его через `ref()` и отмечает валидные строки

## Инкремент и SCD2

ODS берет только текущий пакет. Новый id добавляется даже со старой датой события. Знакомый id обновляется, если `source_updated_at` строго больше сохраненного. Вход содержит только наблюдения так что события хранятся бессрочно

При изменении полей события закрываю старую версию SCD2 и открываю новую по `source_updated_at`. Интервал - `[valid_from, valid_to)`, у текущей версии конец `NULL`. ODS, история и отметка в `applied_batches` пишутся одной транзакцией. Повтор пакета с отметкой пропускаю

## Запуск

```bash
cd hw02
cp .env.example .env
docker compose up -d --build --wait
docker compose exec -T airflow airflow dags test -c '{"batch_id":"batch_01"}' earthquake_batches 2024-02-01
```

чекнуть слои и числа после каждого прогона можно вот так:

```bash
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
SELECT * FROM raw.earthquake_events;
SELECT * FROM stg.earthquake_observations;
SELECT * FROM ods.earthquakes;
SQL
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < sql/check_result.sql
```

## Результат

| Дата запуска | Пакет | Строк в raw | Строк / уникальных ID в ODS | Версий SCD2 |
| --- | --- | ---: | ---: | ---: |
| 2024-02-01 | `batch_01` | 2 | 2 / 2 | 2 |
| 2024-02-02 | `batch_02` | 6 | 4 / 4 | 5 |
| 2024-02-03 | `batch_02` повторно | 6 | 4 / 4 | 5 |
| 2024-02-04 | `batch_bad` | 8 | 4 / 4 | 5 |

В `batch_02` два новых id и две учебные версии; свежая закрыла у `us6000m0xm` версию 6.2 и открыла 6.3; опоздавшая версия `us6000m0xl` была пропущена

Проверяю непустой пакет, уникальные id, обязательные поля, время обновления и диапазоны магнитуды и координат. В `batch_bad` нашлись дубль и магнитуда 15. `validate_batch` упала, плохие строки остались в raw

Граф dag лежит в evidence/graph.png

Логи в evidence/runs.txt
