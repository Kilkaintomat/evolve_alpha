# Фактор `bdf2e5a5` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map pricing and ret inputs for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    r = panel['ret'].unstack('secid')
    # Use the previous close to calculate the overnight gap
    c_prev = SHIFT(c, 1)
    
    # Overnight gap captures sentiment that occurs outside standard trading hours
    # This is a different anomaly than intraday mean reversion
    gap = o - c_prev
    
    # Robust 20-day volatility scaling to normalize signal across different regimes
    # Epsilon prevents division by zero in periods of extremely low volatility
    vol = TS_STD(r, 20) + 1e-9
    
    # Normalize the gap by volatility to ensure a risk-adjusted signal
    raw_signal = gap / vol
    
    # Apply DECAYLINEAR smoothing to enhance signal persistence and reduce turnover
    # A 20-day window balances signal speed with the need to dampen noise
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # Return the cross-sectional rank of the signal to ensure stationarity
    # Ranking is robust to outliers and suitable for the long-only simulator
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4219 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5673 | она же до штрафа за оборот |
| `rank_ic` | +0.0056 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7407 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1673 | RankICIR на окне допуска |
| `sharpe_val` | +1.0784 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5492 | Calmar там же |
| `mdd_val` | +0.2560 | максимальная просадка там же |
| `b2_sharpe` | +2.6550 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3556 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0205 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +58.1427 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9003 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9961 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8a2b5977`; explore=`8d1469c7`; inspirations=`adc74e75`, `ea981f10`

## Why this mutation
I am introducing an overnight gap signal to capture microstructure-driven sentiment, which is less crowded than standard mean reversion, and applying a DECAYLINEAR smoothing to explicitly mitigate the turnover penalty. This hybrid approach combines the robust regime-adaptive volatility scaling of the parent with a new mechanism designed to improve the signal's information horizon.

## Insights used
- mechanism_refinement
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Introduced an overnight gap factor calculated as (open - shift(close, 1)) and normalized by volatility.** — Overnight price action often captures distinct liquidity and sentiment patterns compared to intraday movements, providing a less correlated alpha signal.
2. **Replaced simple TS_MEAN smoothing with DECAYLINEAR(20).** — DECAYLINEAR assigns higher weight to recent information, reducing lag compared to simple moving averages while better controlling for signal churn and turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bdf2e5a5` | 6 | evolved | +0.4219 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8a2b5977` | 3 | evolved | +1.4491 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `775da7c4` | 2 | evolved | +1.2522 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8a2b5977.py
+++ child/bdf2e5a5.py
@@ -1,33 +1,31 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_STD, DECAYLINEAR
+from helper import DECAYLINEAR, TS_STD, RANK, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking liquid data for cross-sectional operations
+    # Map pricing and ret inputs for signal construction
     c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    ret = c.pct_change(fill_method=None)
-
-    # Calculate liquidity-adjusted volatility regime
-    # Using rolling standard deviation of returns as a proxy for volatility
-    # min_periods=10 ensures we start generating signals only after sufficient data
-    vol_regime = TS_STD(ret, 20)
-
-    # Calculate relative volume ratio to identify abnormal liquidity activity
-    # Abnormal volume often precedes regime shifts or trend reversals
-    vol_ratio = v / v.rolling(20, min_periods=10).mean()
-
-    # Construct a liquidity-conditioned signal
-    # We bias the signal by volume to highlight high-conviction trends,
-    # and utilize the volatility regime to de-weight high-risk, unstable periods
-    # Adding 1e-6 epsilon to prevent division issues
-    signal = vol_ratio / (vol_regime + 1e-6)
-
+    o = panel['open'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+    # Use the previous close to calculate the overnight gap
+    c_prev = SHIFT(c, 1)
+    
+    # Overnight gap captures sentiment that occurs outside standard trading hours
+    # This is a different anomaly than intraday mean reversion
+    gap = o - c_prev
+    
+    # Robust 20-day volatility scaling to normalize signal across different regimes
+    # Epsilon prevents division by zero in periods of extremely low volatility
+    vol = TS_STD(r, 20) + 1e-9
+    
+    # Normalize the gap by volatility to ensure a risk-adjusted signal
+    raw_signal = gap / vol
+    
     # Apply DECAYLINEAR smoothing to enhance signal persistence and reduce turnover
-    # 60-day window chosen to balance information horizon with noise reduction
-    smoothed = DECAYLINEAR(signal, 60)
-
-    # Final ranking across the cross-section to ensure stationarity
-    # This creates a robust signal suitable for long-only book ranking
+    # A 20-day window balances signal speed with the need to dampen noise
+    smoothed = DECAYLINEAR(raw_signal, 20)
+    
+    # Return the cross-sectional rank of the signal to ensure stationarity
+    # Ranking is robust to outliers and suitable for the long-only simulator
     return RANK(smoothed)
```

