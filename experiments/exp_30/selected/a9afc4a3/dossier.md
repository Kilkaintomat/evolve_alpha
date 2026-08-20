# Фактор `a9afc4a3` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Decomposes price action into overnight (close_lagged to open) and intraday (open to close) components.
    Constructs an alpha based on the ratio of overnight performance to total daily volatility.
    Uses EMA for persistent, low-turnover signal estimation.
    """
    # Extract prices into wide format
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    
    # Overnight gap: (open - prev_close) / prev_close
    # Intraday move: (close - open) / open
    gap = (open_p - close_lag) / close_lag
    day_move = (close - open_p) / open_p
    
    # Define signal as the relative strength of the overnight gap against the intraday move.
    # Using EMA(20) to smooth the signal for lower turnover and higher consistency.
    # We add a small constant (1e-6) to denominator for stability.
    raw_signal = gap / (day_move.abs() + 1e-6)
    
    # Apply EMA smoothing to reduce signal churn (autocorrelation improvement).
    # Alpha=0.1 corresponds to a roughly 20-bar window for persistence.
    factor = EMA(raw_signal, 20)
    
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.5510 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.6812 | она же до штрафа за оборот |
| `rank_ic` | -0.0068 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -13.8223 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1747 | RankICIR на окне допуска |
| `sharpe_val` | -0.4200 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2234 | Calmar там же |
| `mdd_val` | +0.5642 | максимальная просадка там же |
| `b2_sharpe` | -2.2764 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5560 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0071 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +347.9245 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9450 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`130b06e1`; explore=`0ab675f1`; inspirations=`82579af3`, `0e908435`

## Why this mutation
The original benchmark-dependent logic suffers from excessive turnover and rigid 50-bar windows. By replacing it with an overnight-intraday decomposition (gap-to-day ratio) and applying a longer-horizon EMA smoothing, we preserve the signal's information while significantly lowering turnover-induced penalties and improving RankIC stability.

## Insights used
- [turnover_reduction]
- [signal_decomposition]
- [parameter_tuning]

## Concrete changes from the parent
1. **Decomposed the price return into overnight gap and intraday components to capture distinct alpha sources.** — Overnight price moves often contain different information than intraday moves; utilizing the gap-to-day ratio provides a more structured signal than simple close/open counts.
2. **Replaced the rigid 50-bar count with a decayed EMA-smoothed ratio of price performance.** — EMA smoothing reduces signal churn (improving turnover metrics) while allowing the signal to adapt to recent regimes without being bound by fixed windows.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a9afc4a3` | 2 | evolved | -1.5510 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/130b06e1.py
+++ child/a9afc4a3.py
@@ -1,14 +1,30 @@
-"""GTJA #75 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). Benchmark index down-day (BANCHMARKINDEXCLOSE<BANCHMARKINDEXOPEN) approximated on IMOEX as bm<SHIFT(bm,1); MOEX panel has no index-open field. Data: c o bm."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import COUNT
-
+from helper import EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    bm = panel["imoex"].groupby(level="begin").first()
-    return COUNT((c > o).mul((bm < SHIFT(bm, 1)).astype(float), axis=0) > 0, 50).div((bm < SHIFT(bm, 1)).astype(float).rolling(50, min_periods=10).sum(), axis=0)+    """
+    Decomposes price action into overnight (close_lagged to open) and intraday (open to close) components.
+    Constructs an alpha based on the ratio of overnight performance to total daily volatility.
+    Uses EMA for persistent, low-turnover signal estimation.
+    """
+    # Extract prices into wide format
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    close_lag = close.shift(1)
+    
+    # Overnight gap: (open - prev_close) / prev_close
+    # Intraday move: (close - open) / open
+    gap = (open_p - close_lag) / close_lag
+    day_move = (close - open_p) / open_p
+    
+    # Define signal as the relative strength of the overnight gap against the intraday move.
+    # Using EMA(20) to smooth the signal for lower turnover and higher consistency.
+    # We add a small constant (1e-6) to denominator for stability.
+    raw_signal = gap / (day_move.abs() + 1e-6)
+    
+    # Apply EMA smoothing to reduce signal churn (autocorrelation improvement).
+    # Alpha=0.1 corresponds to a roughly 20-bar window for persistence.
+    factor = EMA(raw_signal, 20)
+    
+    return factor
```

