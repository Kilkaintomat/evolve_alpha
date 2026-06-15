# evolve_alpha

Эволюционный поиск альфа-факторов и альфа-сигналов на акциях MOEX. Движок `gigaevo`
переносится с парного трейдинга (`../evolve_strategies`) на одиночные кросс-секционные
факторы. Спека: `../alpha_factors.pdf`; обзор: `docs/ARCHITECTURE.md`.

## Что эволюционирует

Целая Python-программа-фактор. Из панели 5-минутных баров она считает одно непрерывное число
на бумагу на каждый бар: это альфа-фактор. Сигнал {-1, 0, +1} (вырастет, останется, упадёт)
харнесс выводит ранжированием. Фитнес отбора: RankIC на доходностях, очищенных от беты IMOEX.

## Данные

5-минутные бары MOEX ISS, борд TQBR. Панель индексирована `(begin, secid)`, колонки
`open, high, low, close, volume, value, vwap, ret, imoex, usdrub, div_yield, upside`. Харнесс
ресемплит к рабочему горизонту (5min, 15min, 1h, 1d) по конфигу; горизонт и методы оценки
заданы в `foundation/eval_protocol.py`. Вселенная: 18 ликвидных имён (+TRMK в сырых файлах).

## Правила: что можно менять, что заморожено

Три уровня доступа. Граница жёсткая.

### 1. LLM-MUTABLE (переписывает эволюция)
Только тело функции `entrypoint(panel)` в факторных программах: сиды
`src/alpha_factors/initial_programs/*.py` и порождённые от них потомки. Больше ничего.
LLM не видит харнесс и не может обойти walk-forward, лаг, косты, residualize или загрузчик.
Внутри тела фактора запрещены `sklearn`, `statsmodels`, чтение файлов и подгонка полинома.

### 2. DEV-EDITABLE (пишем руками при разработке домена)
Новый доменный слой и его обвязка: `src/alpha_factors/` (кроме тел сидов),
`src/factor_research/`, `src/factor_portfolio/`, новые модули
`foundation/{panel_loader, signal_from_factor, eval_protocol}`, адаптация
`foundation/{scoring, metrics}` под IC, а также `configs/`, `scripts/`, `docs/`.

### 3. FROZEN (не трогаем)
- `src/gigaevo_core/**`: движок, тег `core-v1`. Ноль изменений.
- `src/foundation/{walkforward, ast_guard, splits, eval_mode, causality_preflight}.py`:
  механика и гарантии харнесса (prefix-only walk-forward, look-ahead guard, партиции,
  test-lock). Их нельзя обходить и нельзя подгонять под конкретный фактор.
- `src/foundation/eval_protocol.py`: методы оценки и их параметры. Меняется один раз и
  одинаково для обоих слоёв.

### Инвариант оценки
Эволюция и бэктест читают один и тот же `EVAL_PROTOCOL`. Набор методов (rolling без фиксации,
fit-once с фиксацией) и их параметры совпадают. Различаются только партиция (train_val против
test) и read-out (RankIC против portfolio PnL). Обучаемая модель живёт только в Стадии 3
(комбайнер), не в фитнесе эволюции.

## Карта папок: что строго реализуется где

| Папка или модуль | Статус | Что строго реализуется здесь |
|---|---|---|
| `src/gigaevo_core/**` | FROZEN | Движок (MAP-Elites, острова, DAG, LLM-агенты, Redis). Не трогаем. |
| `src/foundation/walkforward.py` | FROZEN | Rolling walk-forward, prefix-only. |
| `src/foundation/ast_guard.py` | FROZEN | Статический guard от утечек (R1-R12, далее +R13). |
| `src/foundation/splits.py` | FROZEN | Партиции train/val/test, границы. |
| `src/foundation/eval_mode.py` | FROZEN | Режим оценки (база для eval_protocol). |
| `src/foundation/causality_preflight.py` | FROZEN | Дешёвая проверка причинности до полного прогона. |
| `src/foundation/scoring.py` | DEV (adapt) | Generic Sharpe/Calmar переиспользуем; добавляем IC/RankIC/ICIR. |
| `src/foundation/metrics.py` | DEV (adapt) | `compute_r_tau` -> `compute_ic_fitness`, `behavior_coords` под факторные оси. |
| `src/foundation/pop_stats.py`, `data_loader.py` | DEV (adapt) | База для panel-статистик и для `panel_loader`. |
| `src/foundation/panel_loader.py` | DEV (NEW) | Панель `(begin, secid)`, 5-мин бары, resample, test-lock, warmup. |
| `src/foundation/signal_from_factor.py` | DEV (NEW) | Фактор -> {-1, 0, +1} ранжированием на баре. |
| `src/foundation/eval_protocol.py` | DEV (NEW, общий) | Единый реестр методов оценки для эволюции и бэктеста. |
| `src/alpha_factors/initial_programs/*.py` | LLM-MUTABLE | Сиды-факторы; стартовая популяция; LLM мутирует тело `entrypoint`. |
| `src/alpha_factors/validate.py` | DEV | IC-валидатор: read-out эволюции, primary `rank_ic`, hard-gates (t-stat>=2). |
| `src/alpha_factors/metrics.yaml` | DEV | Спеки метрик -> prompt; primary_key, MAP-оси. |
| `src/alpha_factors/task_description.txt` | DEV | Контракт фактора для LLM. |
| `src/alpha_factors/helper.py` | DEV | Операторы (RANK, ZSCORE, TS_*, DELTA, DECAYLINEAR, REGBETA). |
| `src/factor_research/ic_metrics.py` | DEV | residualize + RankIC/IC/ICIR/decay/t-stat (standalone, per bar). |
| `src/factor_research/pool.py` | DEV | Correlation-gated пул (0.70), t-stat>=2 admission, HLZ>=3/DSR/PBO. |
| `src/factor_portfolio/combiner.py` | DEV | ML-слот: rolling IC-weighted linear -> LightGBM (DL вне scope). Только здесь. |
| `src/factor_portfolio/backtest.py` | DEV | Кросс-секционный long-short, косты, champion на TEST. |
| `src/factor_portfolio/report.py` | DEV | Портфельные метрики (переиспользуют `foundation.scoring`). |
| `configs/` | DEV | Hydra-конфиги экспериментов. |
| `scripts/` | DEV | `build_panel.py`, `build_experiment.py` и операционные скрипты. |
| `experiments/` | OUTPUT | Артефакты прогонов. Заполняется `build_experiment.py`, руками не правим. |
| `data/raw/` | DATA (вход) | Сырьё: 5-мин бары per-name + IMOEX/MCFTRR/USDRUB/RUONIA/upsides. |
| `data/panel/` | DATA (сборка) | Панель, собранная `build_panel.py`. Кода нет. |
| `docs/` | DOCS | `ARCHITECTURE.md` и проектная документация. |

## Поток: три стадии

1. **Эволюция.** `alpha_factors` + `gigaevo_core` + `foundation` + `factor_research/ic_metrics`.
   Фитнес кандидата: standalone RankIC. Без портфеля, без бустинга.
2. **Пул.** `factor_research/pool`: ортогональная библиотека, corr-gate 0.70.
3. **Бэктест.** `factor_portfolio`: комбайнер (rolling-linear -> LightGBM) -> long-short ->
   champion на TEST.

## Статус

Каркас компилируется (`py_compile` чистый, YAML парсится). Движок и harness-примитивы
перенесены. Доменные модули и `panel_loader` стоят стабами с контрактами и
`NotImplementedError`. Порядок реализации: Фаза 0 (`build_panel` + `panel_loader` +
`ic_metrics` + сиды), Фаза 1 (майнинг + IC-ранжирование), Фаза 2 (комбайнер + long-short
бэктест + champion на TEST).

## Связь с evolve_strategies

Движок и принципы харнесса общие. Парные эксперименты (`../evolve_strategies`, exp30-32)
продолжают идти. Новый доменный слой ставится рядом, не вместо.
