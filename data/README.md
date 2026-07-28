# Данные

Исходник: `1_day_ticker_data.zip` (в git не входит, поставляется отдельно).
sha256: 4e1a82095c18c70df9a779a726846ad883bb0396b05ef61e4fe409ae558a0ee6

Сборка: `scripts/fetch_ohlcv.py`, `scripts/fetch_market_indices.py`, затем `scripts/build_panel.py` -> `data/panel/*.parquet`.

## Что читает build_panel

Правило `data/raw/*` в `.gitignore` общее, но входы сборки панели отслеживаются явно: без
них панель не пересобрать, а прогон к состоянию данных не привязать.

| Файл | Чем создан | Что даёт |
|---|---|---|
| `ohlcv.parquet` | `fetch_ohlcv.py` | OHLCV и vwap курированных имён, доска TQBR |
| `extra_ohlcv.parquet`, `extra_dividends.csv`, `extra_coverage.csv` | `fetch_extra_stocks.py` | имена MOEX, которых нет в архиве, и их дивиденды с ISS |
| `dividends_backfill.csv`, `dividends_backfill_report.csv` | `fetch_dividends_backfill.py` | дивиденды за годы, которых нет в выгрузке ISS, плюс протокол сверки |
| `prefix_ohlcv.parquet`, `prefix_coverage.csv` | `fetch_prefix_history.py` | история до начала курированного архива, с января 2013 |
| `sector.csv` | `fetch_sector.py` | принадлежность к отраслевому индексу MOEX с датами членства |
| `shares.csv` | ISS ISSUESIZE | число акций для оборота и капитализации |
| `imoex.csv`, `mcftrr.csv` | `fetch_market_indices.py` | рыночный индекс и бенчмарк полной доходности |

Отпечаток собранной панели (sha256 каждого файла плюс число баров и имён) пишет
`scripts/panel_fingerprint.py`; он же попадает в паспорт прогона `run_meta.json`.
