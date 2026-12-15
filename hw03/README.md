# ДЗ-3. Землетрясения за январь 2024

аналитик ищет пиковые дни и сравнивает число событий и среднюю глубину по магнитуде

USGS -> `ods.earthquakes` из ДЗ-2 -> CSV -> SQLite -> Streamlit.

- `ods.csv` - `batch_01` плюс 129 событий из ДЗ-1
- `changes.csv` - 2 новых события и правка магнитуды с 6.2 до 6.3 из `batch_02`

В `daily_quakes` я взял январь по utc и магнитуды от 5 до 10

Ключ - день и целая часть магнитуды

Считаю события, максимум магнитуды и сумму глубин

Средняя глубина - сумма глубин / число событий

Храню итоги в таблице для того чтобы пересчитывать только дни с изменениями. И для каждого `event_id` беру последнюю версию по `source_updated_at`

## Запуск

[Дашик](http://localhost:8501) читает sqlite по `DB_PATH` из `.env`.

```bash
cd hw03
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python build.py data/ods.csv
python build.py data/changes.csv
python check.py
python plan.py
streamlit run dashboard.py
```

- Проверил ключ, пропуски и итоги по деталям. Повтор - те же 40 строк и 133 события. Смотреть на evidence/runs.txt
- Индекс по дню убрал полный просмотр таблицы. За 1 января - 535 шагов sqlite вместо 883. Смотреть на evidence/plan.txt
- Фильтр меняет все карточки. [За месяц](evidence/month.png) 133 события. [За 16-31 января](evidence/filtered.png) в BI и SQL - 72 события, максимум 7.0 и средняя глубина 69.5 км
