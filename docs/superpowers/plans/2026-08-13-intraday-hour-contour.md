# Контур intraday_hour: план внедрения

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (inline) to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Второй контур запуска эволюции альфа-факторов на часовых барах MOEX: сигнал по закрытию часа h, исполнение по открытию часа h+1 с комиссией 3 б.п. за сторону, результат по открытию часа h+2; книга B2 (бета-нейтральная) top k=3, drop n=2; отбор stage2 теми же гейтами, что дали 347 факторов в exp_22; дефолты запуска = exp_22.

**Architecture:** Часовая панель `data/panel_hourly/{train,val,test}.parquet` с той же схемой, что дневная, но колонка `ret` определена как total-return открытие-к-открытию. Тогда существующие симуляторы (сдвиг score на 1 бар, первый заработанный бар t+2) дают ровно требуемый тайминг «клоз h → опен h+1 → опен h+2» без правок механики. Комиссия 3 б.п. за сторону уже в симуляторах. Код контура включается флагом `--contour intraday_hour` лончера через env (ALPHA_PANEL_DIR и др.).

**Tech Stack:** Python 3.12 (.venv), pandas/numpy/pyarrow, bash-лончер run_alpha.sh, redis, tmux.

## Global Constraints

- Дневной контур не меняется побитово: все правки под env-переменными с дневными дефолтами (ALPHA_ANNUAL_BARS=252, ALPHA_EVAL_RESAMPLE=1d и т.д.); 805 существующих тестов зелёные.
- Комиссия 3 б.п. на каждую сторону сделки (вход и выход), как в дневном контуре (`ALPHA_TK_FEE_BPS=3`, применяется в `topk_sim.py:136-160` и `beta_neutral.py:337`).
- Единицы часовых цен: ISS отдаёт всю историю в текущих пост-сплитовых единицах; `shares_factor` к часовикам НЕ применять (data/README.md). В часовой панели shares_factor = 1.0.
- Дивиденды дневного контура заданы в исторических (до-сплитовых) рублях: при переносе в часовой контур делить на остаточный сплит-фактор (sf_last/sf(d)).
- Налог на дивиденды 13%: в total-return входит 0.87×div (как в build_panel.py:245-249).
- Партиции по датам как в дневном контуре: TRAIN ≤2022-12-31, VAL 2023-2024, TEST 2025+ (границы по ДНЮ, не по timestamp).
- Дефолты эволюции = exp_22: fitness f2_ic, fitness_book b1, alpha_448, gemini-3.1-flash-lite, 100 эпох, 40 кандидатов, parallel 25, dags 12, ALPHA_TURNOVER_PENALTY=0.0025.
- Книга B2 контура: ALPHA_B2_TOPK=3, ALPHA_B2_NDROP=2 (по заданию пользователя; в exp_22 фитнесе было 10/1, но фитнес f2_ic от книги не зависит, ключ --fitness-book b2 для IC-фитнеса запрещён лончером — метрическая карта и бэктест считают B2 с 3/2).
- Отбор stage2: postrun с `--gates ensemble` (та же батарея, что отобрала 347 факторов exp_22: |t_NW|≥2 + rolling-IC stability 0.55 + leak_ok + stab9y 0.6 + BH-FDR q=0.25 на окне VAL).
- Часовая сессия: только основная, бары с begin.hour в [9..18]; утреннюю (6-8) и вечернюю (19-23) сессии не включать.
- Коммиты в git не делаются без запроса пользователя; изменения остаются в рабочем дереве.

## Ключевое решение: тайминг через open-to-open ret

Пользовательская конвенция: сигнал = закрытие часа h; исполнение = открытие часа h+1 (это тот же момент времени, следующий тик); результат = закрытие h+1 или открытие h+2 (пользователь допускает оба; открытие h+2 = закрытие h+1 без разрыва внутри дня).

В дневных симуляторах: `score = factor.shift(1)`, позиция бара t зарабатывает `ret` начиная с бара t+1, т.е. фактор бара h торгуется «на баре h+1» и первый заработанный ret — бара h+2. Если определить часовой `ret[i] = (open[i] + 0.87·div_gap[i]) / open[i-1] − 1`, то:

- позиция, купленная «на баре h+1», куплена по open(h+1);
- первый заработанный ret[h+2] = open(h+1)→open(h+2);
- IC-цель `ret.shift(-2)` (skip = ic_skip_bars+horizon = 2) коррелирует фактор бара h ровно с торгуемой доходностью open(h+1)→open(h+2).

Протокол (`exec_lag_bars=2`, `ic_skip_bars=1`, `horizon_bars=1`) переносится БЕЗ изменений чисел; меняется только семантика строки `lag` и `resample` (env).

Дивиденд кладётся в «бар разрыва»: первый включённый бар торгового дня, следующего за дневным баром дивиденда (дневная панель ставит дивиденд на последний cum-день перед record date; ценовой разрыв происходит на открытии следующего дня, что в open-to-open пространстве — первый бар этого дня).

Рыночный ряд: у IMOEX есть только часовые закрытия. Открытие бара i ≈ закрытие бара i−1 (торговля непрерывна внутри дня), поэтому open-to-open(i) акции ≈ close-to-close IMOEX на баре i−1. В панель пишется `mkt_ret[i] = imoex_close.pct_change()[i-1]` (сдвиг +1), выравнивание точное и строго каузальное.

---

### Task 1: scripts/build_panel_hourly.py + сборка панели

**Files:**
- Create: `scripts/build_panel_hourly.py`
- Output: `data/panel_hourly/{train,val,test}.parquet`

**Interfaces:**
- Consumes: `data/raw/ohlcv_hourly.parquet` (long: begin, secid, open, high, low, close, volume, value, vwap; текущие единицы), `data/raw/imoex_hourly.csv` (begin, close), `data/panel/{train,val,test}.parquet` (дневная панель: dividend, shares_factor, div_covered, sector, usdrub, ruonia, brent, mcftrr), `data/raw/shares.csv` (ISSUESIZE).
- Produces: parquet с MultiIndex (begin, secid), sорted, колонки: close, adj_close, ret, dividend, div_yield, shares_factor, div_covered, imoex, mkt_ret, mcftrr, usdrub, ruonia, brent, open, high, low, volume, value, vwap, turnover, cap, sector (num_trades нет — источник его не отдаёт, _EXPOSED_COLUMNS его и не выставляет).

Алгоритм:

1. Загрузить часовики, оставить бары с hour(begin) ∈ [9..18].
2. Склейка предшественников: FIVE→X5, AGRO→RAGR — бары предшественника строго раньше первого бара приёмника переименовать, дубликаты (secid, begin) убрать keep=приёмник.
3. Календарь: уникальные begin; удалить бары, где суммарный value по кросс-секции == 0 (аналог closed_session_dates).
4. Дивиденды: из дневной панели `dividend`(d, secid) (в непрерывных до-сплитовых единицах, уже ×sf(d)); в текущие единицы: `div_cur = dividend_daily / sf_last(secid)`, где sf_last = последний shares_factor имени в дневной панели. Дата: дневной бар d → первый часовой бар следующего торгового дня этого имени (бар разрыва).
5. ret: по имени, по его отсортированным барам: `ret[i] = (open[i] + 0.87·div_cur[i]) / open[i-1] − 1`, clip(−1, 1); adj_close = cumprod(1+ret) × первый open.
6. div_yield: rolling сумма (0.87·div_cur/close) за 2520 баров (≈252 дня × 10 баров), min_periods 600.
7. imoex: часовой close (ffill по календарю панели); mkt_ret = imoex.pct_change().shift(1) (выравнивание open-to-open, см. выше).
8. usdrub, ruonia, brent: дневное значение дня d−1 → все бары дня d (строго каузально); mcftrr, div_covered, sector: дневное значение дня d → бары дня d (mcftrr только для отчётных графиков, div_covered/sector медленные).
9. shares_now из shares.csv; turnover = volume/shares_now; cap = close×shares_now (всё в текущих единицах, сплит-фактор не нужен).
10. shares_factor = 1.0.
11. Партиции по дню: train = день ≤ 2022-12-31, val = 2023-01-01..2024-12-31, test = 2025-01-01..2026-12-31; отрезать всё до 2013-01-01 (как TRAIN_START). Записать parquet.
12. Печать сводки: баров/имён/дат по партициям, среднее баров/год на FIT-спане (для ALPHA_ANNUAL_BARS), сверка с дневной панелью: последний close дня против дневного close (медиана расхождения после единиц), суммарный дивидендный поток по паре имён (SBER, LKOH) против дневного, делённого на sf_last.

- [ ] Шаг 1: написать скрипт
- [ ] Шаг 2: собрать панель, проверить сводку (единицы дивидендов, отсутствие NaN-взрывов, партиции)
- [ ] Шаг 3: аудит-проверки в скрипте (assert: нет колонок fwd_*/target; ret конечен где open есть у соседних баров; дивидендный поток > 0 у SBER)

### Task 2: foundation — env-переключатели без изменения дневного контура

**Files:**
- Modify: `src/foundation/eval_protocol.py` (resample и lag из env: `ALPHA_EVAL_RESAMPLE` default "1d", `ALPHA_EVAL_LAG` default "decide_t_trade_t1_close")
- Create: `src/foundation/annualization.py` — `ANNUAL_BARS = float(os.environ.get("ALPHA_ANNUAL_BARS", "252"))`
- Modify: `src/foundation/scoring.py:13` (ANNUAL_DAYS = int(ANNUAL_BARS))
- Modify: `src/factor_portfolio/topk_sim.py:39` (ANNUAL_DAYS ← annualization)
- Modify: `src/factor_portfolio/beta_neutral.py:359-378` (6 мест 252 ← ANNUAL_BARS)
- Modify: `src/alpha_factors/validate.py:417` (252.0 ← ANNUAL_BARS) — и та же правка в снапшоте контракта не нужна: контракт нового прогона строится из live-копии
- Modify: `src/foundation/tz_walkforward.py:167,174` (252 ← ANNUAL_BARS)
- Modify: `scripts/backtest.py:283-289` (252 ← ANNUAL_BARS)
- Modify: `scripts/run_stage2.py:340` (sqrt(252) ← sqrt(ANNUAL_BARS) в DSR-масштабе)
- Modify: `src/foundation/market_series.py:88` — `cal_days = diff().dt.total_seconds()/86400.0` вместо `.dt.days.clip(lower=1.0)`: на дневной панели значения совпадают (диффы кратны целым дням ≥1), на часовой RUONIA начисляется по фактическому календарному времени, а не по «дню за бар».

- [ ] Шаг 1: внести правки
- [ ] Шаг 2: `PYTHONPATH=src .venv/bin/python -m pytest tests/ -x -q` — все зелёные (паритет дневного контура)

### Task 3: лончер, контракт, postrun — флаг --contour intraday_hour

**Files:**
- Modify: `scripts/run_alpha.sh` — флаг `--contour daily|intraday_hour` (default daily). При intraday_hour: export в окружение прогона (и RUN_ENV, и окружение postrun): `ALPHA_PANEL_DIR=data/panel_hourly`, `ALPHA_EVAL_RESAMPLE=1h`, `ALPHA_EVAL_LAG=decide_t_trade_t1_open`, `ALPHA_ANNUAL_BARS=<из Task 1>`, `ALPHA_B2_TOPK=3`, `ALPHA_B2_NDROP=2`; contour в run_meta.json; передача `--contour` в postrun.
- Modify: `scripts/build_run_contract.py` — при contour=intraday_hour дописать в task_description.txt абзац: бары часовые (основная сессия 09-18), ret = total-return открытие-к-открытию, тайминг «сигнал по клоузу часа h → исполнение по опену h+1 → результат по опену h+2», окна в барах (250 бар ≈ 5 торговых недель).
- Modify: `scripts/postrun_alpha.sh` — флаг `--contour`, экспорт тех же env, `backtest.py --panel data/panel_hourly` (вместо дефолтного дневного holdout-панеля), окна `val` (холдаут закрыт).
- Check: `scripts/panel_fingerprint.py` — отпечаток должен браться от ALPHA_PANEL_DIR.

- [ ] Шаг 1: правки
- [ ] Шаг 2: `bash -n` на оба шелл-скрипта; `run_alpha.sh --name exp98 --contour intraday_hour --dry-run`

### Task 4: тесты нового контура

**Files:**
- Create: `tests/test_intraday_hour.py`

Тесты:
1. Тайминг: синтетическая часовая панель (2 имени, ~30 баров), фактор с известным сигналом на баре h; проверить через simulate_topk_dropout (k=1, n_drop=1, fee=0), что equity меняется впервые на баре h+2 и величина равна open(h+1)→open(h+2) доходности выбранного имени.
2. Комиссия: тот же сценарий с fee=3e-4 — вход и выход каждый снимают 3 б.п. с notional (fees_total == вход + выход).
3. Дивиденд: панель, где div лежит в баре разрыва; total-return ret бара равен (open + 0.87·div)/open_prev − 1; сравнение equity с деньгами без дивиденда.
4. Единицы дивидендов сборщика: юнит на функцию конвертации div/sf_last (вход: дневной div 100 в до-сплитовых руб., sf_last=10 → 10 руб. на текущую акцию).
5. B2 на часовой синтетике: simulate_beta_neutral с top_k=3, n_drop=2 строится (b2_ok аналог), лаг тот же.

- [ ] Шаг 1: написать тесты, убедиться что падают до/проходят после (там где применимо)
- [ ] Шаг 2: полный `pytest tests/ -q` зелёный

### Task 5: смоук и тайминг

- [ ] Шаг 1: прогнать один сид alpha_448 через validate на часовой панели (env контура), замерить сек/кандидата, sanity метрик (coverage, rank_ic конечен, b2_ok=1)
- [ ] Шаг 2: смоук эволюции: `run_alpha.sh --name exp98 --contour intraday_hour --epochs 2 --candidates 8 --parallel 8 --dags 4` в tmux; убедиться, что архив наполняется и фитнесы не сентинелы
- [ ] Шаг 3: остановить смоук, посмотреть лог на ошибки

### Task 6: боевой запуск exp_50

- [ ] Шаг 1: `scripts/run_alpha.sh --name exp50 --contour intraday_hour --fitness ic --fitness-book b1 --epochs 100 --candidates 40 --parallel 25 --dags 12 --seeds alpha_448 --model google/gemini-3.1-flash-lite` (всё = дефолты exp_22 + contour)
- [ ] Шаг 2: Monitor на experiments/logs/exp50_run.log (прогресс поколений + Traceback/Error/КРАШ)
- [ ] Шаг 3: после завершения postrun сам прогонит stage2 (ensemble), stage3, export_selected и backtest B2 k=3 n=2 на val

## Self-Review

- Тайминг пользователя покрыт Task 1 (ret open-to-open) + существующей механикой shift(1)/t+2 — Task 4 тест 1 это верифицирует.
- Комиссии 3 б.п. вход и выход — уже в симуляторах, Task 4 тест 2 верифицирует на часовой синтетике.
- Дивиденды: единицы (÷sf_last) и дата (бар разрыва) — Task 1 шаги 4-5, тесты 3-4.
- Отбор «как 347 в exp_22» — postrun `--gates ensemble` без изменений (Task 3 сохраняет вызов).
- «Все дефолты из exp_22» — Task 6 использует буквальные дефолты лончера (равны exp_22), контур добавляет только data/тайминг/B2 3-2.
- Дневной контур не задет: все правки за env с дефолтами 252/1d/старые пути; Task 2 шаг 2 гоняет полный набор тестов.
