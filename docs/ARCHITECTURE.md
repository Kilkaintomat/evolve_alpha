# Архитектура evolve_alpha

Поиск альфа-факторов на акциях MOEX по 5-минутным барам. Перенос движка `gigaevo` с парного
трейдинга на одиночные кросс-секционные сигналы. Полная спека: `../alpha_factors.pdf`.

## Данные

5-минутные бары MOEX ISS (борд TQBR). Панель индексирована `(begin, secid)`: OHLC, volume,
value, vwap плюс контекст (IMOEX, USDRUB, div_yield, upside). Харнесс ресемплит к рабочему
горизонту (5min, 15min, 1h, 1d) по конфигу; IC и RankIC считаются кросс-секционно на каждом
баре и усредняются по барам.

## Три слоя

1. **Движок** (`src/gigaevo_core/`). Заморожен как `core-v1`, переносится без изменений.
2. **Харнесс** (`src/foundation/`). LLM его не видит. Перенесены `walkforward`, `ast_guard`,
   `splits`, `eval_mode`, `causality_preflight`, `scoring`, `metrics`, `pop_stats`,
   `data_loader` (база для `panel_loader`). Новое: `panel_loader`, `signal_from_factor`,
   `eval_protocol`.
3. **Домен** (`src/alpha_factors/`, `src/factor_research/`, `src/factor_portfolio/`). Новый.

## Три стадии

- **Стадия 1, эволюция.** Фитнес одного кандидата: standalone RankIC на резидуальных ретёрнах
  (`factor_research/ic_metrics`). Ни портфеля, ни бустинга.
- **Стадия 2, пул.** `factor_research/pool`: ортогональная библиотека, corr-gate 0.70,
  hard-gate t-stat >= 2, анти-оверфит HLZ >= 3.0 / DSR / PBO. Без LLM и без бустинга.
- **Стадия 3, бэктест.** `factor_portfolio/`: комбайнер (rolling IC-weighted linear, затем
  LightGBM; DL вне scope) -> кросс-секционный long-short -> champion на locked TEST. Метрики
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
