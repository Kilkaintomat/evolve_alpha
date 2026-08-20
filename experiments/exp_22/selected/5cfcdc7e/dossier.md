# Фактор `5cfcdc7e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, EMA, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # Using high, low, close for Parkinson range volatility estimation
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # 1. Overnight Gap Signal: Captures idiosyncratic price discovery
    # Relative to the closing price, this provides an orthogonal alpha component
    gap = (o - c.shift(1)) / c.shift(1)

    # 2. Parkinson Volatility: Replacing TS_STD with a more responsive range-based estimate
    # Parkinson range uses H/L to better capture intraday volatility regimes
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaling = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5 + 1e-9)

    # 3. Microstructure Signal: VWAP/Close deviation
    # Captures liquidity-based pressure; rank-normalized for cross-sectional stability
    micro_signal = (vw / c) - 1.0

    # 4. Composite signal creation & smoothing
    # Combining trend-momentum (IMAX30), gap-discovery, and micro-pressure
    raw_signal = (RANK(IMAX(h, 30) / 30) + RANK(gap) - RANK(micro_signal)) * vol_scaling

    # 5. Decay-smoothing: Doubling the EMA window to 40 bars to reduce turnover.
    # This stabilizes the ranking and addresses the harmful rank autocorrelation observed.
    return EMA(raw_signal, 40)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0250 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0653 | она же до штрафа за оборот |
| `rank_ic` | +0.0307 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.7435 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3616 | RankICIR на окне допуска |
| `sharpe_val` | +0.9603 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2216 | Calmar там же |
| `mdd_val` | +0.2712 | максимальная просадка там же |
| `b2_sharpe` | +1.5579 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2833 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1240 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.1313 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9963 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d7b8784c`; explore=`c09ca2de`; inspirations=`d8871087`, `e80729ee`

## Why this mutation
The parent program suffers from high turnover and poor Martin ratio due to its sensitivity and linear persistence. By introducing a gap-based component and a non-linear volatility scaling (Parkinson range), we add orthogonal information while stabilizing the ranking against noise.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated an overnight-gap component (Open/Close leg) to capture price discovery patterns.** — Overnight information is often distinct from intraday momentum; incorporating this gap signal reduces style correlation with simple momentum factors.
2. **Replaced simple 20-bar volatility with the Parkinson range estimator for non-linear scale adjustment.** — The Parkinson range is more sensitive to intraday price extremes than simple close-to-close standard deviation, leading to better risk-adjusted signal weighting.
3. **Increased EMA decay-smoothing window from 20 to 40 bars.** — Expanding the decay window directly addresses the excessive factor autocorrelation and high signal turnover observed in the parent, improving the turnover regularizer performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5cfcdc7e` | 6 | evolved | +3.0250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d7b8784c.py
+++ child/5cfcdc7e.py
@@ -1,34 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import IMAX, TS_STD, EMA, RANK
+from helper import IMAX, EMA, RANK, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking relevant price and volume data for cross-sectional processing
-    # Using adj_close, high, and vwap for identifying trends and microstructure friction
+    # Unstacking primitives for cross-sectional processing
+    # Using high, low, close for Parkinson range volatility estimation
     h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     vw = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
 
-    # 1. Structural Momentum: IMAX/30 provides a recency-weighted trend signal
-    # Shortening the window to 30 from 60 to capture more reactive price behavior
-    trend = IMAX(h, 30) / 30
+    # 1. Overnight Gap Signal: Captures idiosyncratic price discovery
+    # Relative to the closing price, this provides an orthogonal alpha component
+    gap = (o - c.shift(1)) / c.shift(1)
 
-    # 2. Microstructure Signal: VWAP/Close ratio as a proxy for liquidity-driven deviations
-    # This captures short-term price pressure relative to the daily volume-weighted average
+    # 2. Parkinson Volatility: Replacing TS_STD with a more responsive range-based estimate
+    # Parkinson range uses H/L to better capture intraday volatility regimes
+    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    vol_scaling = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5 + 1e-9)
+
+    # 3. Microstructure Signal: VWAP/Close deviation
+    # Captures liquidity-based pressure; rank-normalized for cross-sectional stability
     micro_signal = (vw / c) - 1.0
 
-    # 3. Volatility Scaling: Inverse of 20-bar volatility normalization
-    # This dampens the signal intensity for high-risk assets, improving risk-adjusted returns
-    vol = TS_STD(ret, 20).replace(0.0, np.nan)
-    vol_scaling = 1.0 / (vol + 1e-9)
+    # 4. Composite signal creation & smoothing
+    # Combining trend-momentum (IMAX30), gap-discovery, and micro-pressure
+    raw_signal = (RANK(IMAX(h, 30) / 30) + RANK(gap) - RANK(micro_signal)) * vol_scaling
 
-    # 4. Composite signal creation
-    # Combining trend and microstructure signals then weighting by volatility
-    raw_signal = (RANK(trend) - RANK(micro_signal)) * vol_scaling
-
-    # 5. Decay-smoothing to reduce rank autocorrelation and turnover costs
-    # An EMA window of 20 helps keep the ranking persistent enough to avoid excessive trading
-    # but responsive enough to improve on the 0.944 autocorr of the parent factor
-    return EMA(raw_signal, 20)+    # 5. Decay-smoothing: Doubling the EMA window to 40 bars to reduce turnover.
+    # This stabilizes the ranking and addresses the harmful rank autocorrelation observed.
+    return EMA(raw_signal, 40)
```

