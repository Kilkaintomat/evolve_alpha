# Архитектура evolve_alpha

Поиск альфа-факторов на акциях MOEX по дневным барам. Перенос движка `gigaevo` с парного
трейдинга на одиночные кросс-секционные сигналы. Полная спека: `../alpha_factors_report _2.pdf`.

## Данные

Дневные бары: зип с ценами/дивидендами (49 имён) + OHLCV с MOEX ISS (борд TQBR). Панель
индексирована `(begin, secid)`: close, adj_close, ret, дивиденды, OHLCV, turnover плюс
контекст (IMOEX, MCFTRR, USDRUB, RUONIA, BRENT). IC и RankIC считаются кросс-секционно на
каждом баре против форвардной резидуальной доходности и усредняются по барам.

## Три слоя

1. **Движок** (`src/gigaevo_core/`). Заморожен как `core-v1`, переносится без изменений.
2. **Харнесс** (`src/foundation/`). LLM его не видит. Перенесены `walkforward`, `ast_guard`,
   `splits`, `eval_mode`, `causality_preflight`, `scoring`, `metrics`, `pop_stats`,
   `data_loader` (база для `panel_loader`). Новое: `panel_loader`, `signal_from_factor`,
   `eval_protocol`.
3. **Домен** (`src/alpha_factors/`, `src/factor_research/`, `src/factor_portfolio/`). Новый.

## Три стадии

- **Стадия 1, эволюция.** Фитнес одного кандидата: Calmar walk-forward ТЗ на TRAIN
  (окна 70/30/30, шаг 30, minitest-дни с 2014-01-01; лонг топ-K книга с RUONIA-кэшем,
  `factor_portfolio/tz_sim` + `foundation/tz_walkforward`); Sharpe над RUONIA через
  ALPHA_FITNESS_METRIC=sharpe (ключ `fitness`). RankIC и семейство IC — диагностики. Ни
  бустинга, ни VAL.
- **Стадия 2, статфильтры (`scripts/run_stage2.py`).** Сначала структурный дедуп клонов по
  AST (`factor_research/dedup`, порог 0.90). Затем Таблица 4 отчёта на VAL: Newey-West
  t-stat >= 3.0 (HLZ), пер-бумажный ADF, DSR c честным n_trials (exp_meta.json) и
  кросс-трейловой дисперсией, автокорреляция рангов >= 0.8, ICIR-предохранитель, стилевые
  пересечения, PBO пула (CSCV), плюс поведенческий leak-check (prefix-replay,
  `factor_research/leakcheck`). Мягкий фолбэк, `--strict` для жёстких гейтов, `--criterion`
  выбирает Calmar/Sharpe.
- **Стадия 3, бэктест (`scripts/run_stage3.py`).** Corr-gate 0.70 по VAL-сериям, порядок по
  VAL Sharpe; комбайнер (ic_blend со знаковыми VAL-ICIR весами, rolling-ICIR, ridge/
  elasticnet/LightGBM/lambdarank, обучение на TRAIN) -> кросс-секционный long-short ->
  champion на locked TEST со свипом костов 3/10/30 бп и флагом ёмкости по ADV. Метрики
  переиспользуют `foundation.scoring`.

## Инвариант оценки

`foundation/eval_protocol.py` задаёт методы (rolling без фиксации, fit-once с фиксацией),
resample-горизонт и параметры один раз. Эволюция и бэктест читают один и тот же
`EVAL_PROTOCOL`. Различаются только партиция (train_val против test) и read-out (RankIC
против portfolio PnL).

## Статус

Каркас. Перенесены движок и harness-примитивы; доменные модули и `panel_loader` стоят
стабами с контрактами и `NotImplementedError`. Порядок реализации в дорожной карте PDF
(Фазы 0, 1, 2).
