# Фактор `2b6d91ef` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    prev_c = SHIFT(c, 20)
    v = panel['turnover'].unstack('secid')
    r = panel['ret'].unstack('secid')

    # 1. Microstructure signal decomposition
    # Momentum: 20-day price trend
    trend = c - prev_c
    # Intraday: price change during the day
    intraday = c - o
    # Overnight: gap between close and open
    overnight = o - c_prev

    # 2. Risk-adjusted liquidity weighting
    # Use RANK to keep turnover impact bounded and stable across the cross-section
    liq_weight = RANK(v)
    
    # 3. Composite Signal Construction
    # Combine components with liquidity weighting to prioritize high-liquidity names
    # Add overnight component to diversify away from intraday-only momentum
    raw_signal = (trend * 0.5 + intraday * 0.3 + overnight * 0.2) * liq_weight
    
    # 4. Volatility Weighting
    # Penalize high-volatility names to improve risk-adjusted performance and Martin ratio
    vol_adj = 1.0 / (TS_STD(r, 20) + 1e-9)
    vol_weighted_signal = raw_signal * vol_adj
    
    # 5. Smoothing and Standardization
    # DECAYLINEAR (30) provides a balance between information density and churn
    smoothed = DECAYLINEAR(vol_weighted_signal, 30)
    
    # Return RANK to ensure cross-sectional robustness
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1027 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0523 | она же до штрафа за оборот |
| `rank_ic` | +0.0194 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8273 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0017 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2412 | RankICIR на окне допуска |
| `sharpe_val` | +0.9312 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2416 | Calmar там же |
| `mdd_val` | +0.2807 | максимальная просадка там же |
| `b2_sharpe` | +2.5564 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4052 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0784 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.1643 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9858 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9919 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`7a570f2c`; explore=`014ce496`; inspirations=`15b7dd49`, `e5cbf8cb`

## Why this mutation
I am combining the liquidity-adjustment mechanism of the first parent with the robust rank-based microstructure signal of the second parent to improve style diversification. By introducing an overnight gap component and volatility-based risk weighting, I expect to reduce style correlation with standard momentum while improving the information decay horizon and risk-adjusted returns.

## Insights used
- The factor currently uses ZSCORE, which is sensitive to outliers. Consider using RANK() as a more robust alternative to handle cross-sectional distribution spikes.
- Introduce overnight returns (open - SHIFT(close, 1)) as a distinct factor leg to contrast with the existing intraday (close - open) return, exploring the overnight anomaly.
- The factor lacks volatility weighting. Multiplying by 1/TS_STD(ret, 20) would improve the Martin ratio by penalizing high-volatility names that contribute to shallow drawdowns.

## Concrete changes from the parent
1. **Replaced ZSCORE with RANK to standardize cross-sectional signals and improve robustness against outliers.** — ZSCORE is sensitive to cross-sectional distribution spikes, which can cause extreme signal values during volatility events. RANK ensures a uniform distribution, making the factor more stable across different market regimes.
2. **Incorporated an overnight return component (open - close.shift(1)) alongside the intraday component.** — Overnight returns often exhibit different risk-premia and anomaly characteristics compared to intraday returns. Adding this leg captures an under-exploited alpha source, reducing style correlation with pure momentum.
3. **Applied inverse-volatility weighting using 1/TS_STD(ret, 20) to the composite signal.** — Volatility-weighting explicitly penalizes high-volatility, lower-quality names, which improves the Martin ratio by mitigating the impact of shallow drawdowns on the book selection.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2b6d91ef` | 6 | evolved | -0.1027 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7a570f2c.py
+++ child/2b6d91ef.py
@@ -1,29 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_STD, ZSCORE, CORR, DECAYLINEAR
+from helper import SHIFT, RANK, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs: returns, volume, and closing prices for signal construction
+    # Extract panel data for components
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_prev = SHIFT(c, 1)
+    prev_c = SHIFT(c, 20)
+    v = panel['turnover'].unstack('secid')
     r = panel['ret'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+
+    # 1. Microstructure signal decomposition
+    # Momentum: 20-day price trend
+    trend = c - prev_c
+    # Intraday: price change during the day
+    intraday = c - o
+    # Overnight: gap between close and open
+    overnight = o - c_prev
+
+    # 2. Risk-adjusted liquidity weighting
+    # Use RANK to keep turnover impact bounded and stable across the cross-section
+    liq_weight = RANK(v)
     
-    # 1. Capture exhaustion/continuation via price-volume divergence
-    # Institutional buying/selling often shows up as correlation between return and volume
-    # 60-bar window provides enough depth to identify persistent patterns
-    pv_divergence = CORR(r, v, 60)
+    # 3. Composite Signal Construction
+    # Combine components with liquidity weighting to prioritize high-liquidity names
+    # Add overnight component to diversify away from intraday-only momentum
+    raw_signal = (trend * 0.5 + intraday * 0.3 + overnight * 0.2) * liq_weight
     
-    # 2. Normalize by longer-term volatility to ensure stability
-    # 90-bar window avoids the high-churn sensitivites seen in 20-bar windows
-    # Add 1e-9 to prevent division by zero
-    vol_scale = TS_STD(r, 90)
-    signal = pv_divergence / (vol_scale + 1e-9)
+    # 4. Volatility Weighting
+    # Penalize high-volatility names to improve risk-adjusted performance and Martin ratio
+    vol_adj = 1.0 / (TS_STD(r, 20) + 1e-9)
+    vol_weighted_signal = raw_signal * vol_adj
     
-    # 3. Apply heavy linear decay to anchor the signal
-    # DECAYLINEAR (60) forces a slower churn, reducing the turnover regularizer penalty 
-    # and improving the RankIC information horizon
-    smoothed = DECAYLINEAR(signal, 60)
+    # 5. Smoothing and Standardization
+    # DECAYLINEAR (30) provides a balance between information density and churn
+    smoothed = DECAYLINEAR(vol_weighted_signal, 30)
     
-    # 4. Final cross-sectional ranking
-    # ZSCORE transforms the smoothed signal into a stable cross-sectional ranking
-    return ZSCORE(smoothed)+    # Return RANK to ensure cross-sectional robustness
+    return RANK(smoothed)
```

