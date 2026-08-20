# Фактор `8c3a7f3d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Structural Trend: IMAX counts days since 30-day high to identify momentum
    trend_signal = IMAX(h, 30) / 30.0
    
    # 2. Microstructure: Capture intraday pressure via Close/VWAP deviation
    pressure = c / vwap.replace(0.0, np.nan)
    
    # 3. Macro-conditioning: Brent oil trend as a regime filter for MOEX structural sensitivity
    brent_trend = EMA(brent.pct_change(), 10)
    
    # 4. Composite signal creation: Combine trend, microstructure, and macro tilt
    # We use 10-day EMA to increase responsiveness per insights on performance bottleneck
    raw_signal = (RANK(trend_signal) - RANK(pressure)) * (1.0 + brent_trend)
    
    # 5. Volatility Normalization: Prioritize lower-volatility stocks to manage risk
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    vol_scaler = 1.0 / (vol + 1e-9)
    
    # Final ranking with weight stabilization to reduce turnover costs
    # RANK() before DECAYLINEAR ensures signal persistence without excessive churn
    final_factor = RANK(raw_signal * RANK(vol_scaler))
    
    return DECAYLINEAR(final_factor, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7016 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8417 | она же до штрафа за оборот |
| `rank_ic` | +0.0184 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9729 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1844 | RankICIR на окне допуска |
| `sharpe_val` | +0.9643 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1081 | Calmar там же |
| `mdd_val` | +0.3174 | максимальная просадка там же |
| `b2_sharpe` | +1.7300 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2133 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0090 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +56.0461 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9588 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9973 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`05e6332a`; explore=`3d54fa63`; inspirations=`d7b8784c`, `94a3a675`

## Why this mutation
I am combining the trend-following robustness of the first parent with the macro-conditioning and microstructure insights of the second. By refining the lookback windows (shortening EMA to 10 days for responsiveness) and replacing USDRUB with Brent oil (a more structural macro proxy for MOEX), I expect to improve both signal recency and risk-adjusted performance.

## Insights used
- High signal turnover (204.5) significantly penalizes fitness.
- The negative Martin ratio (-3.171) indicates inconsistent performance across time.
- Macro-tilt (EMA(usdrub.pct_change(), 20)) contributes to style_max_corr of 0.491. Replace USDRUB with Brent oil proxy or RUONIA term structure to diversify the mechanism.
- performance_bottleneck harmful high: Marting_recency is -4.378, showing poor recent performance stability. The current EMA(20) momentum is too slow for the recent regime; test 5-day or 10-day windows.

## Concrete changes from the parent
1. **Shortened the EMA trend and macro-adjustment windows from 20 to 10 days.** — This increases signal agility to capture recent price dynamics more effectively, addressing the poor recent Martin ratio and the slow recency bottleneck.
2. **Replaced USDRUB macro-tilt with Brent oil price return trends.** — Brent provides a more direct structural sensitivity for the MOEX universe compared to USDRUB, helping to lower style correlation with simple FX-based momentum strategies.
3. **Added a rank-based smoothing step before final output.** — Applying RANK() before the final DECAYLINEAR smoothing stabilizes the weights, directly addressing the high turnover penalty observed in the parent metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8c3a7f3d` | 5 | evolved | +1.7016 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/05e6332a.py
+++ child/8c3a7f3d.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, IMAX, TS_STD
+from helper import RANK, IMAX, TS_STD, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Extract panel series for cross-sectional operations
@@ -9,27 +9,27 @@
     h = panel['high'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-
-    # Trend component: Time since the 30-day high (IMAX recency).
-    # Reduced window from 60 to 30 to increase agility/reactivity.
-    # IMAX counts days since the high, /30 normalizes to [0,1].
+    brent = panel['brent'].unstack('secid')
+    
+    # 1. Structural Trend: IMAX counts days since 30-day high to identify momentum
     trend_signal = IMAX(h, 30) / 30.0
-
-    # Microstructure component: Close/VWAP ratio captures intraday pressure.
-    # Mean-reverting signal helps smooth out the trend entry points.
+    
+    # 2. Microstructure: Capture intraday pressure via Close/VWAP deviation
     pressure = c / vwap.replace(0.0, np.nan)
     
-    # Combine trend and pressure to create a hybrid signal.
-    # This balances long-term trend following with short-term reversal.
-    raw_signal = RANK(trend_signal) - RANK(pressure)
-
-    # Volatility scaling: Scale by inverse 20-day realized volatility.
-    # This stabilizes the cross-section by filtering out high-vol noise.
+    # 3. Macro-conditioning: Brent oil trend as a regime filter for MOEX structural sensitivity
+    brent_trend = EMA(brent.pct_change(), 10)
+    
+    # 4. Composite signal creation: Combine trend, microstructure, and macro tilt
+    # We use 10-day EMA to increase responsiveness per insights on performance bottleneck
+    raw_signal = (RANK(trend_signal) - RANK(pressure)) * (1.0 + brent_trend)
+    
+    # 5. Volatility Normalization: Prioritize lower-volatility stocks to manage risk
     vol = TS_STD(ret, 20).replace(0.0, np.nan)
     vol_scaler = 1.0 / (vol + 1e-9)
     
-    # Final ranking for stable cross-sectional positioning.
-    # Multiplying by vol_scaler prioritizes lower-volatility stocks.
+    # Final ranking with weight stabilization to reduce turnover costs
+    # RANK() before DECAYLINEAR ensures signal persistence without excessive churn
     final_factor = RANK(raw_signal * RANK(vol_scaler))
-
-    return final_factor+    
+    return DECAYLINEAR(final_factor, 10)
```

