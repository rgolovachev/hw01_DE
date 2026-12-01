# ДЗ-1. Загрузка данных о землетрясениях в PostgreSQL

## Источник

Я беру из REST API USGS Earthquake Catalog землетрясения по всему миру за январь 2024 года с магнитудой от 5. При проверке API вернул 133 события. Я выбрал USGS, потому что там есть реальные данные с пагинацией и можно работать без ключа

[Запрос к API](https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime=2024-01-01&endtime=2024-01-31T23%3A59%3A59.999&minmagnitude=5&eventtype=earthquake&orderby=time-asc&limit=50&offset=1)

в массиве `features` ответа GeoJSON беру эти поля

| Поле | Тип в JSON | Что значит |
| --- | --- | --- |
| `id` | строка | id события |
| `properties.time` | целое число | время unix в миллисекундах |
| `properties.mag` | число | магнитуда |
| `properties.place` | строка или `null` | описание места |
| `geometry.coordinates` | массив чисел | долгота и широта в градусах, глубина в км |

пример события из ответа api с нужными полями

```json
{
  "id": "us6000m0xj",
  "properties": {"time": 1704092765477, "mag": 5.8, "place": "42 km NE of Anamizu, Japan"},
  "geometry": {"coordinates": [137.2491, 37.4933, 10]}
}
```

## Таблица `etl.earthquakes`

| Поле | Тип в PostgreSQL |
| --- | --- |
| `event_id` | `TEXT PRIMARY KEY` |
| `happened_at` | `TIMESTAMPTZ` |
| `magnitude` | `DOUBLE PRECISION` |
| `place` | `TEXT` |
| `longitude` | `DOUBLE PRECISION` |
| `latitude` | `DOUBLE PRECISION` |
| `depth_km` | `DOUBLE PRECISION` |

## Как работает пайплайн

```text
USGS API -> Extract (GeoJSON) -> Transform (pandas) -> Load (PostgreSQL, etl.earthquakes)
```

## Как запустить

Нужны python 3.11-3.13 и запущенный docker с compose v2

```bash
git clone https://github.com/rgolovachev/hw01_DE.git hw-1
cd hw-1

cp .env.example .env
docker compose up -d --wait

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
jupyter notebook etl.ipynb
```

в jupyter затем `Run > Run All Cells`, в последней ячейке будут результат `select count(*)` и первые пять строк

## Результат

Первый запуск добавил 133 строки, повторный - 0

![Вывод последней ячейки ноутбука](result.png)

## Что можно улучшить

Добавить повтор запроса, если API временно недоступен
