# Фактор `d05db085` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking essential price and volume metrics for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # Calculate intraday microstructure pressure: (Close - VWAP) relative to daily range
    # This captures whether buyers or sellers dominated the execution price
    # We use a 1e-9 epsilon to prevent division by zero in flat range days
    rng = (h - l).replace(0.0, np.nan).fillna(method='ffill')
    pressure = (c - vw) / (rng + 1e-9)
    
    # Normalize pressure by intraday volatility (High - Low) / Close
    # This serves as a filter: high-volatility, noisy days are penalized
    # This stabilizes the ranking and targets better risk-adjusted returns
    vol_norm = (h - l) / (c + 1e-9)
    signal = pressure / (vol_norm + 1e-9)
    
    # Smooth the signal with a 60-bar linear decay to improve autocorrelation
    # This addresses the high turnover penalty observed in the parent metrics
    smoothed = DECAYLINEAR(signal, 60)
    
    # Return the ranking of the smoothed, volatility-adjusted execution pressure
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7256 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8101 | она же до штрафа за оборот |
| `rank_ic` | +0.0140 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1156 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1866 | RankICIR на окне допуска |
| `sharpe_val` | +0.4079 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5599 | Calmar там же |
| `mdd_val` | +0.3805 | максимальная просадка там же |
| `b2_sharpe` | -0.2808 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0456 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0588 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.7976 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9842 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b33ba2bc`; explore=`af7c81a8`; inspirations=`c9852d22`, `62ab329f`

## Why this mutation
This mutation pivots from simple price momentum (which is style-crowded) to a volume-conditioned execution pressure mechanism. By comparing daily close prices to VWAP and normalizing by intraday range, we capture liquidity-driven reversals while filtering for volatility, addressing the high turnover and poor risk-adjusted returns observed in the parents.

## Insights used
- turnover_optimization
- strategy_mutation
- new_mechanism

## Concrete changes from the parent
1. **Implemented a VWAP-relative price pressure signal normalized by intraday range volatility.** — Comparing close-to-VWAP instead of price-to-price measures microstructure-induced price pressure. Using (High-Low)/Close as a divisor scales the signal by realized intraday volatility, which helps dampen signals during range-bound or high-risk regimes, directly addressing the negative Martin ratio.
2. **Applied a long-window decay (60 bars) to the cross-sectional signal.** — This smoothing reduces signal churn and increases the rank autocorrelation, directly reducing the turnover regularizer penalty which was a significant drag on the parents' fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d05db085` | 2 | evolved | +1.7256 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b33ba2bc` | 1 | seed | +0.3862 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b33ba2bc.py
+++ child/d05db085.py
@@ -1,13 +1,31 @@
-"""GTJA #37: Guotai-Junan Alpha191 factor. Data: o ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_SUM, SHIFT
-
+import numpy as np
+from helper import RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return -1 * RANK(TS_SUM(o, 5) * TS_SUM(ret, 5) - SHIFT(TS_SUM(o, 5) * TS_SUM(ret, 5), 10))+    # Unstacking essential price and volume metrics for vectorized cross-sectional operations
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    
+    # Calculate intraday microstructure pressure: (Close - VWAP) relative to daily range
+    # This captures whether buyers or sellers dominated the execution price
+    # We use a 1e-9 epsilon to prevent division by zero in flat range days
+    rng = (h - l).replace(0.0, np.nan).fillna(method='ffill')
+    pressure = (c - vw) / (rng + 1e-9)
+    
+    # Normalize pressure by intraday volatility (High - Low) / Close
+    # This serves as a filter: high-volatility, noisy days are penalized
+    # This stabilizes the ranking and targets better risk-adjusted returns
+    vol_norm = (h - l) / (c + 1e-9)
+    signal = pressure / (vol_norm + 1e-9)
+    
+    # Smooth the signal with a 60-bar linear decay to improve autocorrelation
+    # This addresses the high turnover penalty observed in the parent metrics
+    smoothed = DECAYLINEAR(signal, 60)
+    
+    # Return the ranking of the smoothed, volatility-adjusted execution pressure
+    return RANK(smoothed)
```

