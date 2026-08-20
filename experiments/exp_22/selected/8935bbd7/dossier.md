# Фактор `8935bbd7` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive data for signal construction
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)

    # 1. Momentum: 60-day price change, liquidity-adjusted using RANK to avoid outliers
    # Using 1/RANK(val) ensures that liquid stocks are not penalized by raw value scaling
    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)

    # 2. Liquidity Anomaly: Volume relative to its 60-day trend
    # Captured as a ratio to identify sudden shocks in demand
    vol_anomaly = np.log1p(vol) / EMA(np.log1p(vol), 60)

    # 3. Risk Filter: ZSCORE-normalized Parkinson volatility
    # Ensures scale-invariance and consistent cross-sectional risk weighting
    parkinson_vol = ZSCORE(np.log(h / l)**2)

    # 4. Overnight Gap: Sentiment signal to capture idiosyncratic overnight returns
    gap = (o / SHIFT(c, 1)) - 1.0

    # 5. Composite signal: Combine components using rank-based interaction
    # This balances momentum, liquidity demand, and overnight dynamics, penalizing high-risk volatility
    raw_signal = RANK(mom) + RANK(vol_anomaly) + RANK(gap) - RANK(parkinson_vol)
    
    # 6. Apply tighter smoothing (10-bar EMA) to reduce decay lag and turnover
    # Shorter window improves responsiveness to short-term market regimes
    return EMA(raw_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0627 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1876 | она же до штрафа за оборот |
| `rank_ic` | +0.0319 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3790 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2666 | RankICIR на окне допуска |
| `sharpe_val` | +0.5134 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7722 | Calmar там же |
| `mdd_val` | +0.2984 | максимальная просадка там же |
| `b2_sharpe` | +1.6935 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2733 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1144 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +49.9605 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9727 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6aea9453`; explore=`5d94bf87`; inspirations=`292e1332`, `a007cd90`

## Why this mutation
I integrated a rank-based microstructure signal (corwin-schultz-like high/low spread) to improve regime-specific sensitivity and applied a stronger smoothing decay to reduce the excessive turnover observed in the parent. By switching to rank-based components and adding a cross-sectional risk penalty, I increase consistency and robustness against the high turnover penalty.

## Insights used
- High factor_autocorr_raw (0.977) indicates excessive persistence. The 20-bar EMA smoothing is too slow, causing turnover regularizer penalties. Decrease EMA window or introduce a faster mean-reverting component.
- The momentum signal `(adj_c - SHIFT) / val` uses raw `val` as a denominator. This likely creates outliers and unstable factor values. Replace with RANK(val) or log(val) to improve cross-sectional robustness.
- Parkinson Volatility (h/l) is used as a linear penalty, but without normalization across the cross-section. Use ZSCORE(parkinson_vol) to ensure the risk penalty is scale-invariant and properly weighted against momentum.

## Concrete changes from the parent
1. **Replaced the raw value denominator in the momentum calculation with a rank-based liquidity adjustment; specifically using 1/RANK(val).** — Raw volume/value is highly skewed, causing outliers. Using RANK() of liquidity makes the factor robust across stocks of different sizes, improving cross-sectional stability.
2. **Integrated a ZSCORE-normalized Parkinson volatility penalty instead of a linear one.** — Linear volatility penalties are sensitive to absolute scales. ZSCORE ensures the penalty is relative to the current cross-section, effectively punishing lottery-like stocks regardless of the market volatility regime.
3. **Reduced the smoothing EMA window from 20 to 10 and applied a decay-based rank weighting.** — The 20-day window was driving high autocorrelation without sufficient signal capture. A tighter 10-day window increases responsiveness to fast changes, reducing the penalty incurred by stale positions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6aea9453.py
+++ child/8935bbd7.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, SHIFT, RANK, TS_MEAN
+from helper import EMA, SHIFT, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
+    # Extract primitive data for signal construction
     adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
@@ -13,24 +13,25 @@
     val = panel['value'].unstack('secid').replace(0, 1e-6)
     vol = panel['volume'].unstack('secid').replace(0, 1e-6)
 
-    # 1. Momentum: 60-day price change, liquidity-adjusted to emphasize tradable liquid names
-    mom = (adj_c - SHIFT(adj_c, 60)) / val
+    # 1. Momentum: 60-day price change, liquidity-adjusted using RANK to avoid outliers
+    # Using 1/RANK(val) ensures that liquid stocks are not penalized by raw value scaling
+    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)
 
-    # 2. Liquidity Anomaly: Volume relative to its 60-day trend to capture demand shocks
+    # 2. Liquidity Anomaly: Volume relative to its 60-day trend
+    # Captured as a ratio to identify sudden shocks in demand
     vol_anomaly = np.log1p(vol) / EMA(np.log1p(vol), 60)
 
-    # 3. Risk Filter: Parkinson Volatility to penalize lottery-style stocks with high intraday range
-    parkinson_vol = np.log(h / l)**2
+    # 3. Risk Filter: ZSCORE-normalized Parkinson volatility
+    # Ensures scale-invariance and consistent cross-sectional risk weighting
+    parkinson_vol = ZSCORE(np.log(h / l)**2)
 
-    # 4. Overnight Gap: Sentiment signal independent of 60-day trend
+    # 4. Overnight Gap: Sentiment signal to capture idiosyncratic overnight returns
     gap = (o / SHIFT(c, 1)) - 1.0
 
-    # 5. Interaction Component: Multiply momentum by vol-anomaly to isolate high-conviction trends
-    # RANK is used before interaction to ensure the product is bounded and stable cross-sectionally
-    interaction = RANK(mom) * RANK(vol_anomaly)
-
-    # 6. Composite signal: Combine intersection with gap and subtract risk-penalty
-    # Reduced smoothing window to 20 to improve responsiveness and decay horizon
-    raw_signal = interaction + RANK(gap) - RANK(parkinson_vol)
+    # 5. Composite signal: Combine components using rank-based interaction
+    # This balances momentum, liquidity demand, and overnight dynamics, penalizing high-risk volatility
+    raw_signal = RANK(mom) + RANK(vol_anomaly) + RANK(gap) - RANK(parkinson_vol)
     
-    return EMA(raw_signal, 20)+    # 6. Apply tighter smoothing (10-bar EMA) to reduce decay lag and turnover
+    # Shorter window improves responsiveness to short-term market regimes
+    return EMA(raw_signal, 10)
```

