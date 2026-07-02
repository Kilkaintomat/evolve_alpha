# evolve_alpha — эволюционный поиск альфа-факторов MOEX под ТЗ-протокол

LLM + MAP-Elites (gigaevo) эволюционирует **формулы кросс-секционных альфа-факторов** на
дневных данных 49 акций MOEX. Каждый кандидат — детерминированная функция
`entrypoint(panel) -> factor[begin, secid]` без обучаемых параметров; его фитнес — метрика
портфеля, собранного по правилам `../ТЗ.txt` и прогнанного walk-forward'ом. Отобранные
факторы проходят статистические тесты, комбинируются сводной моделью и оцениваются один
раз на отложенной выборке. Спека отбора: `../alpha_factors_report _2.pdf`; схема:
`docs/ARCHITECTURE.md`; журнал результатов и аудитов: `RESULTS.md`.

## Продуктовый слой (зафиксировано 2026-07-02)

Продукт — **альфа-факторы и их пакет** (библиотека независимых факторов + сводный
композит + карточки метрик), а не готовая абсолютная стратегия. Обёрток монетизации две,
обе из ТЗ п.10 и обе реализованы в симуляторе (`TZParams.side`):

* `long` («стратегия лонги», буквальный режим ТЗ): топ-K в лонг, остаток в RUONIA.
  На 2024+ проигрывает депозиту при ставке 16-21% — свойство режима, не фактора;
* `long_short` («стратегия шорты»): топ-K лонг + низ-K шорт, доллар-нейтрально,
  шорт платит RUONIA+спред за перенос (`ALPHA_BORROW_SPREAD`, дефолт 2% годовых) и
  полный дивиденд. Кросс-секционная альфа монетизируется в любом режиме ставки
  (LS-диагностика чемпиона exp_2 на холдауте: Calmar ~2 при MDD 4%).

Режим книги задаётся при запуске: `ALPHA_BOOK=long|long_short` (эволюция) и
`run_stage3.py --book long_only|long_short` (чемпион).

## Протокол (ТЗ.txt по пунктам)

* **Симулятор** `src/factor_portfolio/tz_sim.py`: решение на баре t → исполнение на t+1
  по close или vwap (п.9, п.14 — две оценки исполнения); ребаланс только при смене
  состава книги, шаг 1% (п.8-9); ≤20% на имя (п.10); кэш под RUONIA ACT/365 (п.10);
  дивиденды ×0.87 лонгу на экс-дату, полный дивиденд с шорта (п.11); сплиты по дню
  фактического ребейза цены (п.12); комиссия 0.03% (п.14); капитал 1 млрд ₽; плечо
  сверх заданного gross не возникает.
* **Walk-forward** `src/foundation/tz_walkforward.py`: окна 70 mini-train / 30 val /
  30 minitest, шаг 30 (п.4-6); параметры слоя исполнения (top_k, шаг ребаланса) тюнятся
  на каждом val-блоке; в отчёт идут только minitest-дни непрерывной книги; минитесты
  с 2014-01-01 (п.3).
* **Разбиение**: warmup <2014 → фитнес 2014-2019 (TRAIN) → отбор 2020-2023 (VAL) →
  **отложенная выборка 2024+ (TEST, п.2)** — физически заблокирована
  (`ALPHA_PARTITION=test` выставляется только финальным шагом stage3).
* **Метрики** (п.7): Calmar главная; PnL, Sharpe и Sortino над RUONIA, MDD — полная
  карточка считается для каждого кандидата прямо в петле эволюции и видна LLM.

## Конвейер

```
build_panel.py  ->  эволюция (gigaevo)  ->  build_experiment.py  ->  run_stage2.py  ->  run_stage3.py
данные+ТЗ-поля      фитнес = ТЗ walk-forward   архив из Redis          статтесты (VAL)     чемпион
```

1. **Эволюция**: `PYTHONPATH=src .venv/bin/python src/gigaevo_core/run.py
   problem.name=alpha_factors problem.dir=$PWD/src/alpha_factors experiment=alpha_factors
   max_generations=100 redis.port=6390 redis.db=<N> [max_concurrent_dags=20
   engine_config.max_in_flight=20 max_mutations_per_generation=20]`.
   Флаги петли: `ALPHA_FITNESS_METRIC=calmar|sharpe|rank_ic|net_pnl`,
   `ALPHA_BOOK=long|long_short`. 54 сида в `src/alpha_factors/initial_programs/`
   (таксономия и ссылки: `src/alpha_factors/SEEDS.md`).
2. **Архив**: `scripts/build_experiment.py --exp N --redis-db <N>` → `experiments/exp_N/`
   (все элиты, бакеты, `exp_meta.json` с честным n_trials для DSR).
3. **Статтесты** `scripts/run_stage2.py --exp N --gates research_relaxed|paper_strict
   [--book long_short]`: дедуп AST (0.95) + сигнальный (|corr|≥0.995) → leak-проверка
   (статический скан + prefix-replay) → гейты на book-aware **V1**-сериях (2020-2022):
   Newey-West t-stat (лаги с полом Эндрюса) + FDR q=0.10 в relaxed, IC-стабильность
   (заменила ADF в допуске; ADF — диагностика), Deflated Sharpe на V1 с n = числу
   корреляционных кластеров, автокорреляция рангов, трипваеры ICIR≤0.6 / mean-IC≤0.10,
   стилевые пересечения → PBO пула по кластерным медоидам. **Режим порогов печатается в
   шапку отчёта**: `research_relaxed` (t≥2+FDR, DSR≥0.5, autocorr≥0.7) | `paper_strict`
   (t≥3 HLZ, DSR≥0.95, autocorr≥0.8, PBO-гейт, без фолбэка); фолбэк — только явным
   `--allow-fallback`.
4. **Чемпион** `scripts/run_stage3.py --exp N --combiner auto [--book long_short]`:
   корреляционная кластеризация 0.70 book-aware V1-серий (один представитель на кластер)
   → гонка комбайнеров «дефолт+маржа» на V2 (2023) (ic_blend / rolling-ICIR / Ridge α∈{0.3,1,3} / ElasticNet /
   LightGBM три конфига / LambdaRank; обучение на TRAIN с весами свежести, полураспад
   252) → research-карта 2014-2023 + **однократный** прогон 2024+ (обе оценки
   close/vwap, свип комиссий 3/10/30 бп, LS-диагностика, флаг ёмкости против ADV).

## Данные и воспроизводимость

* Источник: `data/1_day_ticker_data.zip` (поставляется отдельно, в git не входит;
  sha256 в `data/README.md`) + MOEX ISS (OHLCV/vwap `scripts/fetch_ohlcv.py`,
  IMOEX/MCFTRR `scripts/fetch_market_indices.py`).
* Сборка панели: `scripts/build_panel.py` → `data/panel/{train,val,test}.parquet`.
  Детектор дня фактического ребейза сплита (VTBR ×5000, GMKN ×100); полная доходность
  по формуле п.13 (сверена с провайдером до б.п.); `shares_factor` для симулятора.
* Окружение: python 3.12, `.venv` из `requirements.txt`; точный срез —
  `requirements.lock.txt` (pip freeze). Ключ OpenRouter в `.env` (`OPENAI_API_KEY`).
* Тесты: `PYTHONPATH=src .venv/bin/python -m pytest tests/` (141; инварианты
  симулятора по пунктам ТЗ, LS-книга, walk-forward, leak-проверки, гейты, кластеризация).

## Дисциплина отложенной выборки

Каждое касание 2024+ фиксируется в `experiments/exp_N/REPORT.md`. Для exp_2 холдаут
затронут дважды (первый прогон — на битом срезе, отброшен; подробности в отчёте).
Следующий зачётный прогон объявляется заранее: протокол, режим гейтов и книги записаны
в `RUNBOOK.md` ДО старта, результат — что бы ни вышло — публикуется без пересмотра.

## Карта репозитория

| путь | что это |
|---|---|
| `src/factor_portfolio/tz_sim.py` | ТЗ-симулятор (long / long_short), стейтфул |
| `src/foundation/tz_walkforward.py` | walk-forward драйвер 70/30/30 + карточка п.7 |
| `src/alpha_factors/` | задача для LLM: validate (фитнес), metrics.yaml, task_description, 54 сида |
| `src/factor_research/` | dedup (AST), leakcheck (prefix-replay), pool (гейты, PBO, corr-admit) |
| `src/factor_portfolio/combiner.py` | сводные модели: ic_blend / ridge / enet / lgbm / lambdarank |
| `scripts/` | build_panel, fetch_*, build_experiment, run_stage2, run_stage3, run_baselines, smoke_eval |
| `experiments/` | артефакты прогонов: REPORT.md в git, тяжёлое — нет |
| `docs/ARCHITECTURE.md`, `RESULTS.md`, `RUNBOOK.md` | схема, журнал результатов/аудитов, преднастройка прогонов |
